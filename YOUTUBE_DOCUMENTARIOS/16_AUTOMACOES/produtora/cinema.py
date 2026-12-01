"""Motor cinematográfico 2,5D para imagens-chave ilustradas (direção de arte v2).

Recursos: profundidade por pixel (Depth Anything V2 Small, ONNX local), paralaxe real e dolly com perspectiva,
profundidade de campo com mudança de foco, luz volumétrica (raios), luz que ilumina superfícies próximas
(respeitando a profundidade), bloom, partículas com profundidade e oclusão, reflexos especulares em movimento,
cintilação de telas, grão e vinheta sutis. Somente imagem: nenhum texto, música ou legenda.
"""
from __future__ import annotations

import json
import math
import os
import random
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .config import RAIZ, ffmpeg, log, x264_args
from .graficos import ease_in_out
from .render import Gravador

W, H, FPS = 1920, 1080, 30
SW, SH = 2880, 1620  # fonte reamostrada (folga para movimento sub-pixel)
MODELO = Path(os.path.expanduser("~/.cache/produtora/depth_small.onnx"))
URL_MODELO = "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx"


# ---------------------------------------------------------------- profundidade
def _sessao():
    import onnxruntime as ort
    if not MODELO.exists():
        import urllib.request
        MODELO.parent.mkdir(parents=True, exist_ok=True)
        log("Baixando modelo de profundidade (Depth Anything V2 Small, Apache-2.0, ~100 MB)…")
        urllib.request.urlretrieve(URL_MODELO, MODELO)
    return ort.InferenceSession(str(MODELO))


def profundidade(img_path: Path, cache_dir: Path) -> np.ndarray:
    cache_dir.mkdir(parents=True, exist_ok=True)
    arq = cache_dir / (img_path.stem + "_prof.npy")
    if arq.exists() and arq.stat().st_mtime >= img_path.stat().st_mtime:
        return np.load(arq).astype(np.float32)
    s = _sessao()
    im = np.asarray(Image.open(img_path).convert("RGB")).astype(np.float32) / 255
    x = cv2.resize(im, (518, 518), interpolation=cv2.INTER_CUBIC)
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = s.run(None, {s.get_inputs()[0].name: x})[0][0]
    d = cv2.resize(d, (SW, SH), interpolation=cv2.INTER_CUBIC)
    d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    d = cv2.bilateralFilter(d.astype(np.float32), 9, 0.08, 9)  # suaviza sem borrar as bordas dos objetos
    np.save(arq, d.astype(np.float16))
    return d.astype(np.float32)


@lru_cache(maxsize=6)
def _fonte(caminho: str):
    im = Image.open(caminho).convert("RGB").resize((SW, SH), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def _cor(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def curva(t, pts, padrao=0.0):
    """pts = [[t, v], ...] com transição suave entre chaves."""
    if pts is None:
        return padrao
    if not isinstance(pts, list):
        return pts
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease_in_out((t - t0) / max(1e-6, t1 - t0))
    return pts[-1][1]


_U, _V = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def _suave(x, a, b):
    k = np.clip((x - a) / max(1e-6, b - a), 0, 1)
    return k * k * (3 - 2 * k)


class Plano:
    """Plano em camadas rígidas (2,5D): a profundidade só define as máscaras; nada é deformado por pixel."""

    def __init__(self, s: dict, base: Path, cache: Path):
        self.s, self.dur = s, s["fim"] - s["ini"]
        p = (base / s["imagem"]).resolve()
        self.I = _fonte(str(p))
        self.D = profundidade(p, cache)
        self.camadas = self._camadas(p, cache, s.get("camadas", [0.55]))
        rnd = random.Random(s.get("semente", 3))
        self.part = []
        for ef in s.get("efeitos", []):
            if ef["tipo"] in ("poeira", "nevoa"):
                x0, y0, x1, y1 = ef["area"]
                z0, z1 = ef.get("prof", [0.3, 0.9])
                for _ in range(ef.get("n", 60)):
                    self.part.append(dict(ef=ef, x=rnd.uniform(x0, x1), y=rnd.uniform(y0, y1), z=rnd.uniform(z0, z1),
                                          vx=rnd.uniform(-8, 8), vy=rnd.uniform(-10, 4), fase=rnd.uniform(0, 6.28),
                                          r=rnd.uniform(*ef.get("raio", [1.5, 4.0]))))
        self.grao = np.random.default_rng(5).normal(0, 1, (H // 2, W // 2)).astype(np.float32)

    def _camadas(self, p, cache, limiares):
        """Fundo reconstruído (inpaint) + camadas da frente com borda suave. Cache em disco."""
        chave = cache / f"{p.stem}_camadas_{'_'.join(f'{x:.2f}' for x in limiares)}.npz"
        if chave.exists() and chave.stat().st_mtime >= p.stat().st_mtime:
            z = np.load(chave)
            return [(z[f"rgb{k}"].astype(np.float32) / 255, z[f"a{k}"].astype(np.float32) / 255, float(z[f"d{k}"]))
                    for k in range(len(limiares) + 1)]
        D, I = self.D, self.I
        lims = [0.0] + list(limiares) + [1.01]
        f = 0.025
        out = []
        for k in range(len(lims) - 1):
            a0, a1 = lims[k], lims[k + 1]
            alfa = (_suave(D, a0 - f, a0 + f) if k > 0 else np.ones_like(D)) * (1 - _suave(D, a1 - f, a1 + f) if k < len(lims) - 2 else 1)
            alfa = cv2.GaussianBlur(alfa.astype(np.float32), (0, 0), 1.6)
            rgb = I.copy()
            buraco = (D >= a1 - f).astype(np.uint8) if k < len(lims) - 2 else None
            if buraco is not None and buraco.any():  # reconstrói o que está atrás das camadas da frente
                buraco = cv2.dilate(buraco, np.ones((25, 25), np.uint8))
                pq = cv2.resize((rgb * 255).astype(np.uint8), (SW // 3, SH // 3), interpolation=cv2.INTER_AREA)
                bq = cv2.resize(buraco, (SW // 3, SH // 3), interpolation=cv2.INTER_NEAREST)
                fill = cv2.inpaint(pq, bq, 9, cv2.INPAINT_TELEA)
                fill = cv2.GaussianBlur(cv2.resize(fill, (SW, SH), interpolation=cv2.INTER_CUBIC), (0, 0), 3).astype(np.float32) / 255
                m = cv2.GaussianBlur(buraco.astype(np.float32), (0, 0), 4)[..., None]
                rgb = rgb * (1 - m) + fill * m
                if k == 0:
                    alfa = np.ones_like(alfa)
            reg = (alfa > 0.5)
            dmed = float(np.median(D[reg])) if reg.any() else (a0 + a1) / 2
            out.append((rgb, alfa, dmed))
        np.savez_compressed(chave, **{f"rgb{k}": (c[0] * 255).astype(np.uint8) for k, c in enumerate(out)},
                            **{f"a{k}": (c[1] * 255).astype(np.uint8) for k, c in enumerate(out)},
                            **{f"d{k}": np.float32(c[2]) for k, c in enumerate(out)})
        return out

    # ------------------------------------------------------ câmera
    def cam(self, t):
        c = self.s["camera"]
        g = {k: curva(t, c.get(k), d) for k, d in (("cx", 0.5), ("cy", 0.5), ("zoom", 1.0), ("tx", 0.0), ("ty", 0.0),
                                                    ("dolly", 0.0), ("dref", 0.5))}
        for ef in self.s.get("efeitos", []):
            if ef["tipo"] == "tremor" and ef["ini"] <= t <= ef["ini"] + ef.get("dur", 0.4):
                a = ef.get("amp", 0.003) * (1 - (t - ef["ini"]) / ef.get("dur", 0.4))
                g["cx"] += math.sin(t * 71) * a
                g["cy"] += math.cos(t * 53) * a
        return g

    def _caixa(self, g):
        z = g["zoom"]
        bw, bh = 1 / z, 1 / z
        cx = min(max(g["cx"], bw / 2), 1 - bw / 2)
        cy = min(max(g["cy"], bh / 2), 1 - bh / 2)
        return cx - bw / 2, cy - bh / 2, bw, bh

    def _matriz(self, g, caixa, dl):
        """Afim fonte→tela para uma camada de profundidade dl (paralaxe + dolly)."""
        x0, y0, bw, bh = caixa
        s = W / (bw * SW)
        rel = dl - g["dref"]
        f = 1 + g["dolly"] * rel
        # tela = C + f*((src*s - x0*W) - C) + paralaxe
        ax = s * f
        bxx = W / 2 + f * (-x0 * W / bw - W / 2) + g["tx"] * rel
        byy = H / 2 + f * (-y0 * H / bh - H / 2) + g["ty"] * rel
        return np.float32([[ax, 0, bxx], [0, ax, byy]])

    def proj(self, x, y, z, g, caixa):
        M = self._matriz(g, caixa, z)
        sx, sy = x * SW / W, y * SH / H
        return M[0, 0] * sx + M[0, 2], M[1, 1] * sy + M[1, 2], M[0, 0] * SW / W

    # ------------------------------------------------------ quadro
    def quadro(self, t):
        g = self.cam(t)
        caixa = self._caixa(g)
        foco = self.s.get("foco") or {}
        fp, ab = curva(t, foco.get("plano"), 0.5), curva(t, foco.get("abertura"), 0.0)
        img = np.zeros((H, W, 3), np.float32)
        d = np.zeros((H, W), np.float32)
        for k, (rgb, alfa, dl) in enumerate(self.camadas):
            M = self._matriz(g, caixa, dl)
            c = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            a = cv2.warpAffine(alfa, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                               borderValue=1.0 if k == 0 else 0.0)
            dd = cv2.warpAffine(self.D, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            sig = ab * abs(dl - fp) * 7.0
            if sig > 0.4:  # profundidade de campo por camada
                pm = cv2.GaussianBlur(c * a[..., None], (0, 0), sig)
                a = cv2.GaussianBlur(a, (0, 0), sig)
                c = pm / np.maximum(a[..., None], 1e-4)
            a3 = a[..., None]
            img = img * (1 - a3) + c * a3
            d = d * (1 - a) + dd * a
        lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
        for ef in self.s.get("efeitos", []):
            tp = ef["tipo"]
            if tp == "luz":  # luz que ilumina superfícies próximas (respeita a profundidade)
                inten = curva(t, ef.get("curva"), ef.get("intens", 0.5))
                if ef.get("tremula"):
                    inten *= 0.88 + 0.12 * math.sin(t * 11.7) * math.sin(t * 5.3 + 1)
                if ef.get("pulso"):
                    inten *= 0.8 + 0.2 * math.sin(t * ef["pulso"] * 6.283)
                if inten <= 0.002:
                    continue
                px_, py_ = ef["xy"]
                if ef.get("caminho"):  # luz que se desloca (ex.: farol da rua passando)
                    kk = ((t - ef.get("ini", 0)) / max(0.01, ef.get("dur", self.dur))) % (1.0 if ef.get("repete") else 1e9)
                    kk = min(1.0, max(0.0, kk))
                    px_ = px_ + (ef["caminho"][0] - px_) * kk
                    py_ = py_ + (ef["caminho"][1] - py_) * kk
                lx, ly, esc = self.proj(px_, py_, ef.get("z", 0.6), g, caixa)
                R = ef.get("raio", 300) * esc
                r2 = ((_U - lx) ** 2 + (_V - ly) ** 2) / (R * R)
                fall = np.exp(-r2 * 2.2)
                if "z" in ef:
                    fall *= np.clip(1 - np.abs(d - ef["z"]) / ef.get("faixa_z", 0.3), 0, 1)
                img = img * (1 + (inten * 1.6) * fall[..., None] * _cor(ef["cor"])) + \
                      (inten * 0.18) * fall[..., None] * _cor(ef["cor"])
            elif tp == "raios":  # luz volumétrica: raios a partir da fonte
                inten = curva(t, ef.get("curva"), ef.get("intens", 0.35))
                if ef.get("tremula"):
                    inten *= 0.85 + 0.15 * math.sin(t * 9.1) * math.sin(t * 3.7)
                if inten <= 0.002:
                    continue
                lx, ly, esc = self.proj(*ef["xy"], ef.get("z", 0.5), g, caixa)
                hw, hh = W // 2, H // 2
                small = cv2.resize(img, (hw, hh), interpolation=cv2.INTER_AREA)
                ls = cv2.resize(lum, (hw, hh), interpolation=cv2.INTER_AREA)
                thr = ef.get("limiar", 0.72)
                m = np.clip((ls - thr) / (1 - thr), 0, 1)[..., None] * small
                R = ef.get("raio_fonte", 400) * esc / 2
                yy, xx = np.mgrid[0:hh, 0:hw].astype(np.float32)
                m *= np.exp(-(((xx - lx / 2) ** 2 + (yy - ly / 2) ** 2) / (R * R)))[..., None]
                acc = np.zeros_like(m)
                passos = 14
                for k in range(passos):
                    s = 1 - ef.get("alcance", 0.35) * k / passos
                    M = np.float32([[1 / s, 0, (lx / 2) * (1 - 1 / s)], [0, 1 / s, (ly / 2) * (1 - 1 / s)]])
                    acc += cv2.warpAffine(m, M, (hw, hh), flags=cv2.INTER_LINEAR)
                acc = cv2.resize(acc / passos, (W, H), interpolation=cv2.INTER_LINEAR) * _cor(ef.get("cor", "#FFD29A"))
                img = 1 - (1 - img) * (1 - np.clip(acc * inten * 3, 0, 1))
            elif tp == "reflexo":  # faixa especular atravessando uma lente/vidro
                k = curva(t, ef["curva"])
                if 0 < k < 1:
                    cx_, cy_, esc = self.proj(*ef["xy"], ef.get("z", 0.6), g, caixa)
                    R = ef["raio"] * esc
                    dentro = (((_U - cx_) ** 2 + (_V - cy_) ** 2) < R * R).astype(np.float32)
                    pos = cx_ - R + 2 * R * k
                    banda = np.exp(-((_U + (_V - cy_) * 0.6 - pos) / (R * 0.12)) ** 2) * dentro
                    img = 1 - (1 - img) * (1 - banda[..., None] * _cor(ef.get("cor", "#CFE3FF")) * ef.get("intens", 0.5))
            elif tp == "escurecer":  # a luz é "roubada": o quadro escurece, exceto em torno de um ponto
                k = curva(t, ef["curva"])
                if k > 0.002:
                    fx, fy, esc = self.proj(*ef.get("foco", (W / 2, H / 2)), ef.get("z", 0.5), g, caixa)
                    dist = np.sqrt((_U - fx) ** 2 + (_V - fy) ** 2) / (ef.get("raio", 500) * esc)
                    img = img * (1 - k * (0.3 + 0.65 * np.clip(dist, 0, 1) ** 1.5))[..., None]
            elif tp == "telas":  # cintilação de telas azuis (luz de celular nas janelas)
                azul = np.clip((img[..., 2] - img[..., 0] - 0.12) * 3, 0, 1)
                ruido = cv2.resize(np.random.default_rng(int(t * 3)).random((9, 16)).astype(np.float32), (W, H),
                                   interpolation=cv2.INTER_CUBIC)
                img = img * (1 + (ruido - 0.5)[..., None] * azul[..., None] * ef.get("intens", 0.35))
        # partículas com profundidade e oclusão
        for p in self.part:
            ef = p["ef"]
            vida = ef.get("ciclo", 7.0)
            tt = (t + p["fase"] * vida / 6.28) % vida
            px = p["x"] + p["vx"] * tt + math.sin(tt * 0.8 + p["fase"]) * 14
            py = p["y"] + p["vy"] * tt
            u, v, esc = self.proj(px, py, p["z"], g, caixa)
            if not (0 <= u < W and 0 <= v < H):
                continue
            if d[int(v), int(u)] > p["z"] + 0.04:  # algo na frente: oculta
                continue
            alfa = math.sin(math.pi * tt / vida) * ef.get("intens", 0.4)
            if ef["tipo"] == "poeira":
                alfa *= 0.4 + 1.2 * float(np.clip((lum[int(v), int(u)] - 0.35) * 2, 0, 1))  # brilha quando está na luz
            raio = p["r"] * esc * (0.6 + p["z"])
            _ponto(img, u, v, raio * (3 if ef["tipo"] == "poeira" else 14), _cor(ef.get("cor", "#FFE6BF")), alfa)
        # bloom, vinheta, grão
        lum2 = img @ np.array([0.299, 0.587, 0.114], np.float32)
        bl = cv2.GaussianBlur(np.clip((lum2 - 0.78) * 3, 0, 1)[..., None] * img, (0, 0), 18)
        img = 1 - (1 - img) * (1 - np.clip(bl * self.s.get("bloom", 0.35), 0, 1))
        r = np.sqrt(((_U - W / 2) / (W / 2)) ** 2 + ((_V - H / 2) / (H / 2)) ** 2) / 1.414
        img *= (1 - self.s.get("vinheta", 0.18) * r ** 2)[..., None]
        gr = cv2.resize(self.grao, (W, H), interpolation=cv2.INTER_NEAREST)
        gr = np.roll(gr, (int(t * 97) % 7, int(t * 61) % 5), (0, 1))
        img += (gr * 0.012)[..., None]
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def _ponto(img, x, y, raio, cor, alfa):
    r = max(2, int(raio))
    x0, y0 = int(x) - r, int(y) - r
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * r + 1), min(H, y0 + 2 * r + 1)
    if xa >= xb or ya >= yb:
        return
    yy, xx = np.mgrid[ya:yb, xa:xb].astype(np.float32)
    s = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * (r / 2.6) ** 2))[..., None] * alfa
    img[ya:yb, xa:xb] = 1 - (1 - img[ya:yb, xa:xb]) * (1 - s * cor)


def render_plano(s, base, cache, saida: Path, desfoque_mov=False):
    g = Gravador(saida, W, H, FPS, 14, "medium")
    if s.get("gerador") == "monograma":  # assinatura de luz feita pelo sistema (sem IA, sem texto)
        from .planos import monograma
        dur = s["fim"] - s["ini"]
        for i in range(max(1, int(round(dur * FPS)))):
            g.escrever(monograma(i / FPS, s.get("dur_monograma", dur)).tobytes())
        g.fechar()
        return
    p = Plano(s, base, cache)
    n = max(1, int(round(p.dur * FPS)))
    for i in range(n):
        t = i / FPS
        if desfoque_mov and s.get("desfoque_movimento"):
            q = sum(p.quadro(t + k / (FPS * 3)).astype(np.float32) for k in range(3)) / 3
            g.escrever(q.astype(np.uint8).tobytes())
        else:
            g.escrever(p.quadro(t).tobytes())
    g.fechar()


def _trabalho(args):
    s, base, cache, saida = args
    render_plano(s, Path(base), Path(cache), Path(saida), desfoque_mov=True)
    return s["id"]


XF = {"fusao": "fade", "dissolver": "dissolve", "preto": "fadeblack", "luz": "fadewhite", "wipe": "wipeleft"}


def montar(arquivo_spec: Path, saida: Path, so: list | None = None, refazer: list | None = None):
    """refazer: renderiza só esses planos e reaproveita os demais já renderizados em planos_cine/."""
    from concurrent.futures import ProcessPoolExecutor
    from .config import n_processos
    spec = json.loads(Path(arquivo_spec).read_text(encoding="utf-8"))
    base = (RAIZ / spec["pasta_imagens"]).resolve()
    cache = saida.parent / "profundidade"
    pasta = saida.parent / "planos_cine"
    pasta.mkdir(parents=True, exist_ok=True)
    planos = [p for p in spec["planos"] if not so or p["id"] in so]
    for p in planos:  # profundidade antes (um processo só)
        if p.get("imagem"):
                profundidade((base / p["imagem"]).resolve(), cache)
    tarefas, info = [], []
    for k, p in enumerate(planos):
        tr = p.get("transicao_saida", "corte")
        d_out = p.get("dur_transicao", 0.5) if tr != "corte" and k + 1 < len(planos) else 0
        p2 = dict(p, fim=p["fim"] + d_out)
        arq = pasta / f"{p['id']}.mp4"
        if not (refazer and p["id"] not in refazer and arq.exists()):
            tarefas.append((p2, str(base), str(cache), str(arq)))
        info.append((arq, p2["fim"] - p2["ini"], tr, d_out))
    with ProcessPoolExecutor(max_workers=n_processos()) as ex:
        for r in ex.map(_trabalho, tarefas):
            log(f"  plano {r} pronto")
    entradas, filtros = [], []
    for k, (a, _, _, _) in enumerate(info):
        entradas += ["-i", str(a)]
        filtros.append(f"[{k}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1,settb=1/{FPS}[s{k}]")
    atual, T = "s0", info[0][1]
    for k in range(1, len(info)):
        tr, d = info[k - 1][2], info[k - 1][3]
        if tr == "corte" or d <= 0:
            filtros.append(f"[{atual}][s{k}]concat=n=2:v=1:a=0,fps={FPS},settb=1/{FPS}[x{k}]")
            T += info[k][1]
        else:
            filtros.append(f"[{atual}][s{k}]xfade=transition={XF.get(tr, 'fade')}:duration={d:.3f}:offset={T - d:.3f}[x{k}]")
            T += info[k][1] - d
        atual = f"x{k}"
    ffmpeg(entradas + ["-filter_complex", ";".join(filtros), "-map", f"[{atual}]", "-an"]
           + x264_args(16, "slow", FPS, "20M") + [str(saida)])
    log(f"✔ {saida} ({T:.1f}s, sem áudio)")
    return saida
