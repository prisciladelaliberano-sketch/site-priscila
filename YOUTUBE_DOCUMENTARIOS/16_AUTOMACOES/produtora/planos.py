"""Motor de planos ilustrados (direção de arte v2): câmera virtual + efeitos de luz sobre imagens-chave.

Somente imagem: nenhum texto, legenda, título, música ou marca é desenhado aqui.
Um plano = imagem-chave + movimento de câmera + efeitos animados + duração.
Especificação de sequência: JSON com lista de planos (ver 03_ROTEIROS/EP01_*/seq1_planos.json).
"""
from __future__ import annotations

import json
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .config import RAIZ, ffmpeg, log, x264_args
from .graficos import Camada, ease_in_out, ease_out, ease_out_back
from .render import Gravador

W, H, FPS = 1920, 1080, 30
ESCALA_FONTE = 1.5  # imagens-chave reamostradas para 2880×1620 (sub-pixel suave nos movimentos)


@lru_cache(maxsize=8)
def _fonte(caminho: str) -> np.ndarray:
    im = Image.open(caminho).convert("RGB")
    im = im.resize((int(W * ESCALA_FONTE), int(H * ESCALA_FONTE)), Image.LANCZOS)
    return np.asarray(im)


@lru_cache(maxsize=16)
def _sprite(raio: int) -> np.ndarray:
    """Brilho gaussiano (0–1) de raio dado."""
    r = max(2, int(raio))
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    return np.exp(-(x * x + y * y) / (2 * (r / 2.6) ** 2))


def _cor(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def _somar(img: np.ndarray, x: float, y: float, raio: float, cor, intens: float):
    """Soma luz (modo 'screen' aproximado) num ponto do quadro (coordenadas de saída)."""
    if intens <= 0.002:
        return
    sp = _sprite(int(raio))
    r = sp.shape[0] // 2
    x0, y0 = int(round(x)) - r, int(round(y)) - r
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(img.shape[1], x0 + sp.shape[1]), min(img.shape[0], y0 + sp.shape[0])
    if xa >= xb or ya >= yb:
        return
    s = sp[ya - y0:yb - y0, xa - x0:xb - x0, None] * intens
    reg = img[ya:yb, xa:xb]
    img[ya:yb, xa:xb] = 1 - (1 - reg) * (1 - s * _cor(cor))


def _curva(t, pontos):
    """Interpola uma curva [(t, v), ...] com suavização."""
    if t <= pontos[0][0]:
        return pontos[0][1]
    for (t0, v0), (t1, v1) in zip(pontos, pontos[1:]):
        if t <= t1:
            k = ease_in_out((t - t0) / max(1e-6, t1 - t0))
            return v0 + (v1 - v0) * k
    return pontos[-1][1]


class Plano:
    def __init__(self, spec: dict, base: Path):
        self.s = spec
        self.dur = spec["fim"] - spec["ini"]
        self.img = _fonte(str((base / spec["imagem"]).resolve())) if spec.get("imagem") else None
        self.rnd = random.Random(spec.get("semente", 7))
        self.particulas = []
        for ef in spec.get("efeitos", []):
            if ef["tipo"] in ("poeira", "vapor"):
                x0, y0, x1, y1 = ef["area"]
                for _ in range(ef.get("n", 40)):
                    self.particulas.append({"ef": ef, "x": self.rnd.uniform(x0, x1), "y": self.rnd.uniform(y0, y1),
                                            "vx": self.rnd.uniform(-6, 6), "vy": self.rnd.uniform(-14, -3) if ef["tipo"] == "poeira" else self.rnd.uniform(-40, -20),
                                            "r": self.rnd.uniform(*ef.get("raio", (2, 5))), "fase": self.rnd.uniform(0, 6.28)})

    # ---------------------------------------------------------- câmera
    def caixa(self, t):
        """Caixa de recorte na imagem-fonte (coordenadas 1920×1080 → escaladas)."""
        cam = self.s.get("camera", {})
        de, para = cam.get("de", [0.5, 0.5, 1.0]), cam.get("para", cam.get("de", [0.5, 0.5, 1.0]))
        k = t / max(1e-6, self.dur)
        mov = cam.get("curva", "suave")
        k = ease_in_out(k) if mov == "suave" else (ease_out(k) if mov == "desacelera" else k)
        cx = de[0] + (para[0] - de[0]) * k
        cy = de[1] + (para[1] - de[1]) * k
        z = de[2] * (para[2] / de[2]) ** k  # zoom exponencial = velocidade perceptual constante
        for ef in self.s.get("efeitos", []):  # tremor
            if ef["tipo"] == "tremor" and ef["ini"] <= t <= ef["ini"] + ef.get("dur", 0.5):
                a = ef.get("amp", 0.004) * (1 - (t - ef["ini"]) / ef.get("dur", 0.5))
                cx += math.sin(t * 61) * a
                cy += math.cos(t * 47) * a
        bw, bh = 1.0 / z, 1.0 / z
        cx = min(max(cx, bw / 2), 1 - bw / 2)
        cy = min(max(cy, bh / 2), 1 - bh / 2)
        return cx - bw / 2, cy - bh / 2, bw, bh

    def para_saida(self, x, y, cx):
        """Converte coordenada da imagem (1920×1080) para a tela, dada a caixa atual."""
        x0, y0, bw, bh = cx
        return (x / W - x0) / bw * W, (y / H - y0) / bh * H, 1 / bw

    # ---------------------------------------------------------- quadro
    def quadro(self, t) -> np.ndarray:
        if self.s.get("tipo") == "monograma":
            return monograma(t, self.dur)
        cx = self.caixa(t)
        fh, fw = self.img.shape[:2]
        x0, y0, bw, bh = cx
        im = Image.fromarray(self.img).resize((W, H), Image.BICUBIC,
                                              box=(x0 * fw, y0 * fh, (x0 + bw) * fw, (y0 + bh) * fh))
        a = np.asarray(im, np.float32) / 255.0
        a = a.copy()
        for ef in self.s.get("efeitos", []):
            tp = ef["tipo"]
            if tp == "brilho":  # luz pulsante (celular, lanterna, janela, pássaro de luz)
                inten = _curva(t, ef.get("curva", [(0, ef.get("intens", 0.6))]))
                if ef.get("pulso"):
                    inten *= 0.75 + 0.25 * math.sin(t * ef["pulso"] * 6.283)
                if ef.get("tremula"):
                    inten *= 0.85 + 0.15 * math.sin(t * 13.1) * math.sin(t * 7.3)
                px, py = ef["xy"]
                if ef.get("caminho"):  # brilho que se move (pássaro de luz)
                    k = min(1, max(0, (t - ef.get("ini", 0)) / max(0.01, ef.get("dur", self.dur))))
                    k = ease_in_out(k)
                    (ax, ay), (bx, by) = ef["xy"], ef["caminho"]
                    px, py = ax + (bx - ax) * k, ay + (by - ay) * k + math.sin(k * 9) * 12
                sx, sy, esc = self.para_saida(px, py, cx)
                _somar(a, sx, sy, ef.get("raio", 120) * esc, ef.get("cor", "#6FA8FF"), inten)
            elif tp in ("poeira", "vapor"):
                pass
        for p in self.particulas:
            ef = p["ef"]
            vida = ef.get("ciclo", 6.0)
            tt = (t + p["fase"]) % vida
            px = p["x"] + p["vx"] * tt + math.sin(tt * 0.9 + p["fase"]) * 10
            py = p["y"] + p["vy"] * tt
            alfa = math.sin(math.pi * tt / vida) * ef.get("intens", 0.35)
            sx, sy, esc = self.para_saida(px, py, cx)
            if ef["tipo"] == "vapor":
                _somar(a, sx, sy, (p["r"] + tt * 9) * esc, ef.get("cor", "#FFFFFF"), alfa * 0.5)
            else:
                _somar(a, sx, sy, p["r"] * 3 * esc, ef.get("cor", "#FFD9A0"), alfa)
        for ef in self.s.get("efeitos", []):
            if ef["tipo"] == "escurecer":  # a luz é "roubada": o quadro escurece, menos um ponto
                k = _curva(t, ef["curva"])
                if k > 0:
                    yy, xx = np.ogrid[0:H, 0:W]
                    fx, fy, _ = self.para_saida(*ef.get("foco", (W / 2, H / 2)), cx)
                    d = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2) / (ef.get("raio", 500))
                    mask = np.clip(d, 0, 1)[..., None] ** 1.5
                    a *= 1 - k * (0.35 + 0.6 * mask)
            elif ef["tipo"] == "luz_fria":  # banho de luz azul crescente
                k = _curva(t, ef["curva"])
                if k > 0:
                    a = a * (1 - 0.25 * k) + _cor("#4A78C8") * 0.25 * k
        return np.clip(a * 255, 0, 255).astype(np.uint8)


def monograma(t, dur) -> np.ndarray:
    """Assinatura sem texto: um arco de luz âmbar se desenha e um ponto acende (o símbolo do canal)."""
    base = np.zeros((H, W, 3), np.float32)
    base[:] = _cor("#1E1715")
    cam = Camada(W, H, 2)
    k = ease_in_out(min(1, t / (dur * 0.55)))
    cam.arco(W / 2, H / 2, 150, -90, -90 + 320 * k, "#F2C27A", 255, 7)
    pt = ease_out_back(min(1, max(0, (t - dur * 0.5) / 0.6)))
    if pt > 0:
        cam.circulo(W / 2, H / 2, 22 * pt, "#F2B24A", 255)
    camada = cam.reduzida()
    glow = camada.filter(ImageFilter.GaussianBlur(26))
    fade = min(1, (dur - t) / 0.8, t / 0.3)
    arr = np.asarray(camada, np.float32) / 255.0
    g = np.asarray(glow, np.float32) / 255.0
    luz = (arr[..., :3] * arr[..., 3:4] + g[..., :3] * g[..., 3:4] * 1.4) * fade
    base = 1 - (1 - base) * (1 - np.clip(luz, 0, 1))
    return np.clip(base * 255, 0, 255).astype(np.uint8)


def render_plano(spec: dict, base: Path, saida: Path, crf=14, preset="medium"):
    p = Plano(spec, base)
    g = Gravador(saida, W, H, FPS, crf, preset)
    n = max(1, int(round(p.dur * FPS)))
    for i in range(n):
        g.escrever(p.quadro(i / FPS).tobytes())
    g.fechar()
    return saida


XF = {"fusao": "fade", "dissolver": "dissolve", "preto": "fadeblack", "luz": "fadewhite", "wipe": "wipeleft",
      "wipe_dir": "wiperight"}


def montar_sequencia(arquivo_spec: Path, saida: Path, voz: Path | None = None, so_planos: list | None = None):
    """Renderiza os planos e junta com as transições. Sem áudio (ou com a voz de referência, só para conferência)."""
    spec = json.loads(Path(arquivo_spec).read_text(encoding="utf-8"))
    base = (RAIZ / spec["pasta_imagens"]).resolve()
    pasta = saida.parent / "planos"
    pasta.mkdir(parents=True, exist_ok=True)
    planos = spec["planos"]
    if so_planos:
        planos = [p for p in planos if p["id"] in so_planos]
    arqs = []
    for k, p in enumerate(planos):
        tr = p.get("transicao_saida", "corte")
        d_out = p.get("dur_transicao", 0.5) if tr != "corte" and k + 1 < len(planos) else 0
        p2 = dict(p, fim=p["fim"] + d_out)  # estende o plano para cobrir a transição
        arq = pasta / f"{p['id']}.mp4"
        log(f"  plano {p['id']} ({p2['fim'] - p2['ini']:.1f}s)…")
        render_plano(p2, base, arq)
        arqs.append((arq, p2["fim"] - p2["ini"], tr, d_out))
    entradas, filtros = [], []
    for k, (a, _, _, _) in enumerate(arqs):
        entradas += ["-i", str(a)]
        filtros.append(f"[{k}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1,settb=1/{FPS}[s{k}]")
    atual, T = "s0", arqs[0][1]
    for k in range(1, len(arqs)):
        tr, d = arqs[k - 1][2], arqs[k - 1][3]
        if tr == "corte" or d <= 0:
            filtros.append(f"[{atual}][s{k}]concat=n=2:v=1:a=0,fps={FPS},settb=1/{FPS}[x{k}]")
            T += arqs[k][1]
        else:
            filtros.append(f"[{atual}][s{k}]xfade=transition={XF.get(tr, 'fade')}:duration={d:.3f}:offset={T - d:.3f}[x{k}]")
            T += arqs[k][1] - d
        atual = f"x{k}"
    args = entradas
    if voz:
        args += ["-i", str(voz)]
    args += ["-filter_complex", ";".join(filtros), "-map", f"[{atual}]"]
    if voz:
        args += ["-map", f"{len(arqs)}:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        args += ["-an"]
    args += x264_args(16, "slow", FPS, "20M") + [str(saida)]
    ffmpeg(args)
    log(f"✔ Sequência: {saida} ({T:.1f}s)")
    return saida
