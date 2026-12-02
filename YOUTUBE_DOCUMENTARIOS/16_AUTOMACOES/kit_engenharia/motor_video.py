#!/usr/bin/env python3
"""motor_video.py — documentário ilustrado com câmera cinematográfica a partir de imagens + roteiro JSON.

Uso:
  python motor_video.py renderizar roteiro.json saida.mp4      # gera o vídeo (16:9, 1080p, 30 fps)
  python motor_video.py quadros roteiro.json pasta/             # 1 quadro de cada plano (conferência rápida)
  python motor_video.py palavras narracao.m4a > palavras.json   # tempos de cada palavra (faster-whisper, opcional)

Dependências: Python 3.10+, numpy, opencv-python-headless, pillow, FFmpeg no PATH.
Opcional (só para 'palavras'): faster-whisper.  Tudo gratuito e local; nenhuma API paga.
"""
from __future__ import annotations

import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 1920, 1080, 30
ESC = 1.5                      # a imagem-fonte é ampliada 1,5x para o zoom não perder nitidez
SW, SH = int(W * ESC), int(H * ESC)
XF = {"dissolver": "dissolve", "fusao": "fade", "preto": "fadeblack", "luz": "fadewhite", "wipe": "wipeleft"}


# ---------------------------------------------------------------- utilidades
def curva(t, v, padrao=0.0):
    """Valor constante ou keyframes [[t, valor], ...] com suavização (ease in-out)."""
    if v is None:
        return padrao
    if isinstance(v, (int, float)):
        return float(v)
    if t <= v[0][0]:
        return float(v[0][1])
    for (t0, a), (t1, b) in zip(v, v[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            k = k * k * (3 - 2 * k)
            return a + (b - a) * k
    return float(v[-1][1])


def cor(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def tela(img, luz):            # mistura "screen": clareia sem estourar
    return 1 - (1 - img) * (1 - np.clip(luz, 0, 1))


_U, _V = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


# ---------------------------------------------------------------- plano
class Plano:
    def __init__(self, p: dict, pasta: Path):
        self.p, self.dur = p, p["fim"] - p["ini"]
        img = cv2.imread(str(pasta / p["imagem"]), cv2.IMREAD_COLOR)
        if img is None:
            raise SystemExit(f"imagem não encontrada: {pasta / p['imagem']}")
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]                       # recorta para 16:9 (cover) e amplia
        alvo = W / H
        if w / h > alvo:
            nw = int(h * alvo); img = img[:, (w - nw) // 2:(w - nw) // 2 + nw]
        else:
            nh = int(w / alvo); img = img[(h - nh) // 2:(h - nh) // 2 + nh]
        self.src = cv2.resize(img, (SW, SH), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
        rnd = random.Random(p.get("semente", 7))
        self.part = []
        for ef in p.get("efeitos", []):
            if ef["tipo"] == "poeira":
                x0, y0, x1, y1 = ef.get("area", [0, 0, W, H])
                for _ in range(ef.get("n", 50)):
                    self.part.append((ef, rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, 1),
                                      rnd.uniform(*ef.get("raio", [1.2, 3.0])), rnd.uniform(-8, 8), rnd.uniform(-14, -3)))

    def camera(self, t):
        c = self.p.get("camera", {})
        z = max(1.0, curva(t, c.get("zoom"), 1.0))
        cx, cy = curva(t, c.get("cx"), 0.5), curva(t, c.get("cy"), 0.5)
        for ef in self.p.get("efeitos", []):
            if ef["tipo"] == "tremor" and ef["ini"] <= t <= ef["ini"] + ef.get("dur", 0.4):
                a = ef.get("amp", 0.003) * (1 - (t - ef["ini"]) / ef.get("dur", 0.4))
                cx += a * math.sin(t * 91); cy += a * math.cos(t * 77)
        vw, vh = SW / z, SH / z
        x0 = min(max(cx * SW - vw / 2, 0), SW - vw)
        y0 = min(max(cy * SH - vh / 2, 0), SH - vh)
        s = W / vw
        return s, x0, y0

    def ponto(self, xy, cam):  # coordenadas da imagem original (1920x1080) -> tela
        s, x0, y0 = cam
        return (xy[0] * ESC - x0) * s, (xy[1] * ESC - y0) * s, s / ESC

    def quadro(self, t):
        cam = self.camera(t)
        s, x0, y0 = cam
        M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
        img = cv2.warpAffine(self.src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        for ef in self.p.get("efeitos", []):
            tp = ef["tipo"]
            if tp == "luz":
                k = curva(t, ef.get("curva"), ef.get("intens", 0.3))
                if ef.get("pulso"):
                    k *= 0.75 + 0.25 * math.sin(t * 2 * math.pi / ef["pulso"])
                if ef.get("tremula"):
                    k *= 0.9 + 0.1 * math.sin(t * 13.1) * math.sin(t * 7.3)
                lx, ly, e = self.ponto(ef["xy"], cam)
                r = ef.get("raio", 300) * e
                g = np.exp(-((_U - lx) ** 2 + (_V - ly) ** 2) / (2 * (r / 2.2) ** 2))
                img = tela(img, g[..., None] * cor(ef.get("cor", "#FFC27A")) * k)
            elif tp == "raios":    # luz volumétrica: borra as áreas claras em direção à fonte
                k = curva(t, ef.get("curva"), ef.get("intens", 0.35))
                if ef.get("tremula"):
                    k *= 0.9 + 0.1 * math.sin(t * 11.7)
                lx, ly, _ = self.ponto(ef["xy"], cam)
                peq = cv2.resize(img, (W // 4, H // 4))
                lum = peq.mean(axis=2)
                mask = np.clip((lum - ef.get("limiar", 0.6)) / 0.4, 0, 1)
                acc = np.zeros_like(mask)
                cx4, cy4 = lx / 4, ly / 4
                for i in range(16):
                    f = 1 - ef.get("alcance", 0.4) * i / 16
                    Mi = np.float32([[f, 0, cx4 * (1 - f)], [0, f, cy4 * (1 - f)]])
                    acc += cv2.warpAffine(mask, Mi, (W // 4, H // 4))
                acc = cv2.resize(acc / 16, (W, H))
                img = tela(img, acc[..., None] * cor(ef.get("cor", "#FFD29A")) * k)
            elif tp == "escurecer":  # foca o olhar: escurece em volta de um ponto
                k = curva(t, ef.get("curva"), ef.get("intens", 0.5))
                fx, fy, e = self.ponto(ef["foco"], cam)
                d = np.sqrt((_U - fx) ** 2 + (_V - fy) ** 2) / (ef.get("raio", 500) * e)
                img = img * (1 - k * np.clip(d - 0.6, 0, 1))[..., None]
        for ef, x, y, fase, r, vx, vy in self.part:  # partículas de poeira na luz
            ciclo = ef.get("ciclo", 8.0)
            tt = (t / ciclo + fase) % 1
            px, py, e = self.ponto((x + vx * tt * ciclo, y + vy * tt * ciclo), cam)
            a = math.sin(math.pi * tt) * ef.get("intens", 0.45)
            rr = max(1.0, r * e * 2.5)
            x0_, x1_, y0_, y1_ = int(px - 3 * rr), int(px + 3 * rr) + 1, int(py - 3 * rr), int(py + 3 * rr) + 1
            if x1_ <= 0 or y1_ <= 0 or x0_ >= W or y0_ >= H:
                continue
            x0_, y0_, x1_, y1_ = max(x0_, 0), max(y0_, 0), min(x1_, W), min(y1_, H)
            g = np.exp(-((_U[y0_:y1_, x0_:x1_] - px) ** 2 + (_V[y0_:y1_, x0_:x1_] - py) ** 2) / (2 * (rr / 2) ** 2))
            img[y0_:y1_, x0_:x1_] = tela(img[y0_:y1_, x0_:x1_], g[..., None] * cor(ef.get("cor", "#FFE6BF")) * a)
        # acabamento: bloom, vinheta e grão grosso (grão fino infla o bitrate)
        b = self.p.get("bloom", 0.35)
        if b:
            br = np.clip(img - 0.7, 0, 1)
            img = tela(img, cv2.GaussianBlur(br, (0, 0), 18) * b * 2)
        r2 = ((_U - W / 2) / (W / 2)) ** 2 + ((_V - H / 2) / (H / 2)) ** 2
        img = img * (1 - self.p.get("vinheta", 0.18) * r2 * 0.5)[..., None]
        rng = np.random.default_rng(int(t * FPS) + 11)
        grao = cv2.resize(rng.normal(0, 0.012, (H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
        img = img + grao[..., None]
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- render
def x264(crf="18", maxrate="12M"):
    return ["-c:v", "libx264", "-preset", "slow", "-crf", crf, "-maxrate", maxrate, "-bufsize", "24M",
            "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _render_plano(args):
    p, pasta, saida = args
    pl = Plano(p, Path(pasta))
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", *x264("16", "24M"), saida], stdin=subprocess.PIPE)
    for i in range(max(1, round(p["fim_render"] * FPS - p["ini"] * FPS))):
        proc.stdin.write(pl.quadro(i / FPS).tobytes())
    proc.stdin.close(); proc.wait()
    return p["id"]


def renderizar(arq_spec, saida):
    spec = json.loads(Path(arq_spec).read_text(encoding="utf-8"))
    pasta = (Path(arq_spec).parent / spec.get("pasta_imagens", ".")).resolve()
    planos = spec["planos"]
    tmp = Path(tempfile.mkdtemp(prefix="planos_"))
    tarefas, info = [], []
    for k, p in enumerate(planos):
        tr = p.get("transicao_saida", "corte")
        d = p.get("dur_transicao", 0.5) if tr != "corte" and k + 1 < len(planos) else 0
        q = dict(p, fim_render=p["fim"] + d)        # sobra para a transição (a duração total não muda)
        arq = tmp / f"{k:03d}.mp4"
        tarefas.append((q, str(pasta), str(arq)))
        info.append((arq, q["fim_render"] - p["ini"], tr, d))
    with ProcessPoolExecutor() as ex:
        for r in ex.map(_render_plano, tarefas):
            print("plano pronto:", r, file=sys.stderr)
    ent, fil = [], []
    for k, (a, *_r) in enumerate(info):
        ent += ["-i", str(a)]
        fil.append(f"[{k}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1,settb=1/{FPS}[s{k}]")
    atual, T = "s0", info[0][1]
    for k in range(1, len(info)):
        tr, d = info[k - 1][2], info[k - 1][3]
        if tr == "corte" or d <= 0:   # depois de concat, refazer fps/settb evita erro de timebase no xfade
            fil.append(f"[{atual}][s{k}]concat=n=2:v=1:a=0,fps={FPS},settb=1/{FPS}[x{k}]"); T += info[k][1]
        else:
            fil.append(f"[{atual}][s{k}]xfade=transition={XF.get(tr, 'fade')}:duration={d:.3f}:offset={T - d:.3f}[x{k}]")
            T += info[k][1] - d
        atual = f"x{k}"
    fim = spec.get("fade_final", 1.2)
    fil.append(f"[{atual}]fade=t=in:st=0:d=0.4,fade=t=out:st={max(0, T - fim):.3f}:d={fim}[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", *ent]
    audio = spec.get("audio")
    if audio:
        cmd += ["-i", str((Path(arq_spec).parent / audio).resolve())]
        fil.append(f"[{len(info)}:a]adelay={int(spec.get('atraso_audio', 0) * 1000)}:all=1,apad,atrim=0:{T:.3f},"
                   f"afade=t=out:st={max(0, T - 1):.3f}:d=1[a]")
        cmd += ["-filter_complex", ";".join(fil), "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-filter_complex", ";".join(fil), "-map", "[v]", "-an"]
    subprocess.run(cmd + x264() + ["-movflags", "+faststart", saida], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"pronto: {saida} ({T:.1f} s)", file=sys.stderr)


def quadros(arq_spec, pasta_saida):
    spec = json.loads(Path(arq_spec).read_text(encoding="utf-8"))
    pasta = (Path(arq_spec).parent / spec.get("pasta_imagens", ".")).resolve()
    out = Path(pasta_saida); out.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    for p in spec["planos"]:
        d = p["fim"] - p["ini"]
        for nome, t in (("ini", 0.0), ("fim", d * 0.95)):
            Image.fromarray(Plano(p, pasta).quadro(t)).save(out / f"{p['id']}_{nome}.jpg", quality=88)
    print(f"quadros em {out}", file=sys.stderr)


def palavras(audio):
    """Tempos de cada palavra. Decodifica com FFmpeg (evita erros do PyAV) e NÃO usa initial_prompt
    (prompt inicial faz o Whisper 'alucinar' frases)."""
    from faster_whisper import WhisperModel
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = modelo.transcribe(x, language="pt", word_timestamps=True, vad_filter=True)
    res = [{"p": w.word.strip(), "ini": round(w.start, 2), "fim": round(w.end, 2)} for s in segs for w in s.words]
    print(json.dumps(res, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "renderizar":
        renderizar(sys.argv[2], sys.argv[3])
    elif cmd == "quadros":
        quadros(sys.argv[2], sys.argv[3])
    elif cmd == "palavras":
        palavras(sys.argv[2])
    else:
        print(__doc__); sys.exit(1)
