"""Renderização de segmentos (uma cena = um arquivo intermediário).

Tipos: animação programática, imagem com movimento de câmera (Ken Burns com precisão subpixel e
partículas em paralaxe), vídeo de b-roll com correção de cor da identidade, e sobreposições de texto.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from . import animacoes
from .config import cfg, ffmpeg, ffmpeg_bin, x264_args
from .graficos import (Camada, Particulas, compor, ease_in_out, ease_out, fade_io, finalizar, fonte, grade_documental,
                       prog, quebrar, texto)


class Gravador:
    """Envia quadros RGB24 para o FFmpeg via stdin."""

    def __init__(self, saida: Path, w: int, h: int, fps: int, crf: int, preset: str):
        self.p = subprocess.Popen(
            [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an"] + x264_args(crf, preset, fps, "24M") + [str(saida)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def escrever(self, dados: bytes):
        self.p.stdin.write(dados)

    def fechar(self):
        self.p.stdin.close()
        err = self.p.stderr.read().decode("utf-8", "replace")
        if self.p.wait() != 0:
            raise RuntimeError("FFmpeg falhou ao codificar segmento: " + err[-2000:])


def _quadros(dur, fps):
    return max(1, int(round(dur * fps)))


# ---------------------------------------------------------------- animação
ZOOM_PLANO = {"geral": (1.0, 0.5, 0.5), "medio": (1.16, 0.5, 0.47), "close": (1.3, 0.5, 0.45)}


def render_animacao(saida: Path, nome: str, dur: float, w: int, h: int, fps: int, params: dict, semente: int,
                    texto_tela="", fonte_ref="", crf=15, preset="veryfast", ss=None, palavras=None, cortes=False):
    ss = ss or cfg()["exportacao"].get("supersampling_animacoes", 2)
    anim = animacoes.criar(nome, w, h, dur, params, ss=ss, semente=semente, texto_tela=texto_tela, fonte_ref=fonte_ref)
    from .render_ilustracao import desenhar_palavras, plano_de_cortes
    planos = plano_de_cortes(dur, semente, True, cfg().get("edicao", {}).get("duracao_plano_s", 3.6)) if cortes else None
    g = Gravador(saida, w, h, fps, crf, preset)
    for i in range(_quadros(dur, fps)):
        t = i / fps
        q = anim.quadro(t)
        if planos:  # "cortes de câmera" sobre a animação: enquadramentos alternados com aproximação lenta
            c0, c1, tipo = next((c for c in planos if c[0] <= t < c[1]), planos[-1])
            z, cx, cy = ZOOM_PLANO[tipo]
            z *= 1 + 0.04 * ease_in_out((t - c0) / max(0.01, c1 - c0))
            if z > 1.001:
                bw, bh = w / z, h / z
                x0 = min(max(cx * w - bw / 2, 0), w - bw)
                y0 = min(max(cy * h - bh / 2, 0), h - bh)
                q = q.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
        if palavras:
            q = q.convert("RGBA")
            desenhar_palavras(q, t, palavras, w, h)
        g.escrever(finalizar(q, i))
    g.fechar()


# ---------------------------------------------------------------- imagem
MOVIMENTOS = ["zoom_in", "pan_dir", "zoom_out", "pan_esq", "subir"]


def _caixa(mov, k, W, H, iw, ih):
    """Retângulo de recorte (float) para o progresso k∈[0,1]; mantém a proporção do quadro."""
    ar = W / H
    if iw / ih > ar:
        bw, bh = ih * ar, ih
    else:
        bw, bh = iw, iw / ar
    z0, z1 = 1.0, 1.0
    dx, dy = 0.0, 0.0
    if mov == "zoom_in":
        z0, z1 = 1.0, 1.12
    elif mov == "zoom_out":
        z0, z1 = 1.12, 1.0
    elif mov in ("pan_dir", "pan_esq"):
        z0 = z1 = 1.10
        dx = 1 if mov == "pan_dir" else -1
    elif mov == "subir":
        z0 = z1 = 1.10
        dy = -1
    z = z0 + (z1 - z0) * k
    cw, ch = bw / z, bh / z
    folga_x, folga_y = (iw - cw) / 2, (ih - ch) / 2
    cx = iw / 2 + dx * folga_x * 0.85 * (k - 0.5) * 2
    cy = ih / 2 + dy * folga_y * 0.85 * (k - 0.5) * 2
    return (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)


def _card_texto(w, h, txt, kicker="", vertical=False):
    """Texto na tela sobre imagem/vídeo: bloco editorial no terço inferior com fio bordô."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if not txt:
        return img
    d = ImageDraw.Draw(img)
    u = min(w, h) / 1080
    f = fonte("titulo", (54 if not vertical else 62) * u)
    linhas = quebrar(txt, f, w * (0.6 if not vertical else 0.82))
    x = 110 * u if not vertical else 70 * u
    y_base = h - 170 * u if not vertical else h * 0.58
    # degradê inferior para legibilidade
    grad = Image.new("L", (1, 256))
    for i in range(256):
        grad.putpixel((0, i), int(170 * (i / 255) ** 1.6))
    sombra = Image.new("RGBA", (w, int(h * 0.55)), (20, 14, 12, 255))
    sombra.putalpha(grad.resize((w, int(h * 0.55))))
    img.alpha_composite(sombra, (0, h - int(h * 0.55)))
    y = y_base - (len(linhas) - 1) * f.size * 1.18
    if kicker:
        texto(d, (x, y - f.size * 1.1), kicker.upper(), fonte("texto_semi", 24 * u), "creme_escuro", 230, "ls", 0.25)
    d.rectangle([x - 28 * u, y - f.size * 0.85, x - 24 * u, y_base + 10 * u], fill=(154, 69, 96, 255))
    for i, ln in enumerate(linhas):
        texto(d, (x, y + i * f.size * 1.18), ln, f, "creme", 255, "ls")
    return img


def _rodape_fonte(w, h, ref, vertical=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if ref:
        d = ImageDraw.Draw(img)
        u = min(w, h) / 1080
        texto(d, (w - 70 * u, h - (55 if not vertical else 330) * u), "FONTE  " + ref.upper(), fonte("mono", 21 * u),
              "creme_escuro", 200, "rs", 0.06)
    return img


def render_imagem(saida: Path, img_path: Path, dur: float, w: int, h: int, fps: int, mov: str, semente: int,
                  texto_tela="", fonte_ref="", crf=15, preset="veryfast", tratar_cor=True):
    src = Image.open(img_path).convert("RGB")
    lado = max(w, h) * 1.35
    esc = lado / max(src.size) if max(src.size) < lado else 1.0
    if esc > 1:
        src = src.resize((int(src.width * esc), int(src.height * esc)), Image.LANCZOS)
    if tratar_cor:
        src = grade_documental(src)
    card = _card_texto(w, h, texto_tela, vertical=h > w)
    rod = _rodape_fonte(w, h, fonte_ref, vertical=h > w)
    part = Particulas(w, h, n=35, semente=semente)
    g = Gravador(saida, w, h, fps, crf, preset)
    n = _quadros(dur, fps)
    for i in range(n):
        t = i / fps
        k = ease_in_out(i / max(1, n - 1)) * 0.85 + (i / max(1, n - 1)) * 0.15
        quadro = src.resize((w, h), Image.BICUBIC, box=_caixa(mov, k, w, h, *src.size))
        pc = Camada(w, h, 1)
        part.desenhar(pc, t, 0.6)
        out = compor(quadro, pc)
        if texto_tela:
            a = fade_io(t, dur, 0.8, 0.6) * ease_out(prog(t, 0.4, 0.8))
            if a > 0:
                c = card.copy()
                c.putalpha(c.getchannel("A").point(lambda v, a=a: int(v * a)))
                out.alpha_composite(c)
        if fonte_ref:
            out.alpha_composite(rod)
        g.escrever(finalizar(out, i))
    g.fechar()


# ---------------------------------------------------------------- vídeo
LOOK = ("eq=contrast=1.05:saturation=0.80:gamma=0.98,"
        "colorbalance=rs=0.03:gs=0.0:bs=-0.04:rm=0.02:bm=-0.03:rh=0.01:bh=-0.02,"
        "vignette=angle=PI/5,noise=alls=3:allf=t")


def render_video(saida: Path, video_path: Path, dur: float, w: int, h: int, fps: int, inicio: float = 0.0,
                 texto_tela="", fonte_ref="", crf=15, preset="veryfast", zoom=True, tratar_cor=True):
    """B-roll: preenche o quadro (corte central), aplica look da identidade, zoom lento opcional."""
    from .config import duracao as dur_arq
    try:
        d_src = dur_arq(video_path)
    except Exception:
        d_src = dur
    loop = d_src - inicio < dur
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps},setsar=1"
    if zoom:
        vf += (f",scale=w='trunc({w}*(1+0.06*t/{dur:.3f})/2)*2':h=-2:eval=frame:flags=bicubic,"
               f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2")
    if tratar_cor:
        vf += "," + LOOK
    entradas = (["-stream_loop", "-1"] if loop else []) + ["-ss", f"{inicio:.3f}", "-i", str(video_path)]
    overlays = []
    if texto_tela:
        p = saida.with_suffix(".card.png")
        _card_texto(w, h, texto_tela, vertical=h > w).save(p)
        overlays.append((p, True))
    if fonte_ref:
        p = saida.with_suffix(".fonte.png")
        _rodape_fonte(w, h, fonte_ref, vertical=h > w).save(p)
        overlays.append((p, False))
    filtro = f"[0:v]{vf}[b]"
    atual = "b"
    for k, (p, anim) in enumerate(overlays):
        entradas += ["-loop", "1", "-t", f"{dur:.3f}", "-i", str(p)]
        fx = f"format=rgba,fade=t=in:st=0.5:d=0.7:alpha=1,fade=t=out:st={max(0.1, dur - 0.9):.3f}:d=0.6:alpha=1" if anim \
            else "format=rgba"
        filtro += f";[{k + 1}:v]{fx}[o{k}];[{atual}][o{k}]overlay=0:0:format=auto[v{k}]"
        atual = f"v{k}"
    ffmpeg(entradas + ["-filter_complex", filtro, "-map", f"[{atual}]", "-t", f"{dur:.3f}", "-an"]
           + x264_args(crf, preset, fps, "24M") + [str(saida)])
    for p, _ in overlays:
        p.unlink(missing_ok=True)


def quadro_preview(nome: str, w: int, h: int, params: dict, t: float, dur: float, semente: int, texto_tela="",
                   fonte_ref="") -> Image.Image:
    a = animacoes.criar(nome, w, h, dur, params, ss=1, semente=semente, texto_tela=texto_tela, fonte_ref=fonte_ref)
    return a.quadro(t).convert("RGB")
