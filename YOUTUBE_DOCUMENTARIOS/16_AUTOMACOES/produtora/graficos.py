"""Primitivas gráficas da identidade visual: fundos cinematográficos, granulação, vinheta,
tipografia com tracking, easing e camada vetorial com antisserrilhamento (supersampling)."""
from __future__ import annotations

import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import FONTES, FONTE_ARQ, rgb


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, inicio, dur):
    return clamp((t - inicio) / dur) if dur > 0 else (1.0 if t >= inicio else 0.0)


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return 0.5 - 0.5 * math.cos(math.pi * clamp(x))


def ease_out_back(x, s=1.4):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def fade_io(t, dur, entrada=0.5, saida=0.5):
    """Opacidade 0→1→0 ao longo da cena."""
    a = prog(t, 0, entrada) if entrada else 1
    b = 1 - prog(t, dur - saida, saida) if saida else 1
    return ease_in_out(min(a, b))


def mix(c1, c2, k):
    return tuple(int(round(a + (b - a) * k)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- tipografia
@lru_cache(maxsize=256)
def fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    arq = FONTE_ARQ.get(nome, nome)
    return ImageFont.truetype(str(FONTES / arq), max(6, int(tamanho)))


def largura(txt, f, tracking=0.0):
    if not txt:
        return 0
    return f.getlength(txt) + tracking * f.size * (len(txt) - 1)


def quebrar(txt: str, f, larg_max: float) -> list:
    linhas, atual = [], ""
    for p in txt.split():
        t = (atual + " " + p).strip()
        if largura(t, f) <= larg_max or not atual:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def texto(d: ImageDraw.ImageDraw, xy, txt, f, cor, alpha=255, anchor="la", tracking=0.0):
    """Desenha texto com tracking (espaçamento entre letras) opcional."""
    if alpha <= 0 or not txt:
        return
    c = rgb(cor) if isinstance(cor, str) else cor[:3]
    fill = c + (int(clamp(alpha / 255) * 255),)
    if not tracking:
        d.text(xy, txt, font=f, fill=fill, anchor=anchor)
        return
    w = largura(txt, f, tracking)
    x, y = xy
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    anc = "l" + anchor[1]
    for ch in txt:
        d.text((x, y), ch, font=f, fill=fill, anchor=anc)
        x += f.getlength(ch) + tracking * f.size


# ---------------------------------------------------------------- fundos
def _gradiente_radial(w, h, cx, cy, raio, c_centro, c_borda):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / raio) ** 2 + ((yy - cy) / raio) ** 2)
    k = np.clip(d, 0, 1)[..., None] ** 1.4
    a = np.array(c_centro, np.float32)
    b = np.array(c_borda, np.float32)
    return a * (1 - k) + b * k


@lru_cache(maxsize=24)
def fundo(estilo: str, w: int, h: int, semente: int = 0) -> Image.Image:
    """Fundos com profundidade: nunca uma cor chapada (evita 'cara de slide')."""
    rnd = random.Random(semente)
    if estilo == "creme":
        base = _gradiente_radial(w, h, w * 0.5, h * 0.42, max(w, h) * 0.85, rgb("creme"), rgb("creme_escuro"))
    elif estilo == "bordo":
        base = _gradiente_radial(w, h, w * (0.35 + rnd.random() * 0.3), h * 0.4, max(w, h) * 0.9,
                                 rgb("bordo"), rgb("bordo_escuro"))
    else:  # noite (padrão): marrom profundo com brilho bordô deslocado
        base = _gradiente_radial(w, h, w * 0.5, h * 0.5, max(w, h) * 0.8, rgb("marrom"), rgb("marrom_noite"))
        cx = w * (0.25 + rnd.random() * 0.5)
        brilho = _gradiente_radial(w, h, cx, h * 0.3, max(w, h) * 0.55, rgb("bordo"), (0, 0, 0))
        base = np.clip(base + brilho * 0.28, 0, 255)
    return Image.fromarray(base.astype(np.uint8), "RGB")


@lru_cache(maxsize=8)
def _vinheta(w, h, forca=0.38):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    return ((1 - forca * np.clip(d, 0, 1) ** 2.2) * 256).astype(np.uint16)[..., None]


@lru_cache(maxsize=8)
def _graos(w, h, n=6, amp=2.6):
    """Grão em blocos 2×2 (textura de filme mais orgânica e muito mais compressível pelo H.264)."""
    rng = np.random.default_rng(7)
    out = []
    for _ in range(n):
        g = np.clip(rng.normal(0, amp, ((h + 1) // 2, (w + 1) // 2, 1)), -30, 30).astype(np.int16)
        out.append(np.repeat(np.repeat(g, 2, 0), 2, 1)[:h, :w])
    return out


def finalizar(img: Image.Image, quadro: int, grao=True, vinheta=True) -> bytes:
    """Aplica granulação de filme e vinheta (aritmética inteira); devolve bytes RGB24 para o FFmpeg."""
    w, h = img.size
    a = np.asarray(img.convert("RGB"), dtype=np.uint16)
    if vinheta:
        a = (a * _vinheta(w, h)) >> 8
    a = a.astype(np.int16)
    if grao:
        a = a + _graos(w, h)[quadro % 6]
    return np.clip(a, 0, 255).astype(np.uint8).tobytes()


# ---------------------------------------------------------------- camada vetorial
class Camada:
    """Camada RGBA desenhada em resolução ampliada (ss) e reduzida no final: linhas e círculos suaves."""

    def __init__(self, w, h, ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _c(self, cor, alpha):
        c = rgb(cor) if isinstance(cor, str) else tuple(cor[:3])
        return c + (int(clamp(alpha / 255) * 255),)

    def linha(self, pts, cor, alpha=255, esp=2):
        s = self.ss
        self.d.line([(x * s, y * s) for x, y in pts], fill=self._c(cor, alpha), width=max(1, int(esp * s)),
                    joint="curve")

    def circulo(self, x, y, r, cor, alpha=255, contorno=None, esp=2):
        s = self.ss
        caixa = [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s]
        if contorno:
            self.d.ellipse(caixa, outline=self._c(contorno, alpha), width=max(1, int(esp * s)))
        else:
            self.d.ellipse(caixa, fill=self._c(cor, alpha))

    def retangulo(self, x0, y0, x1, y1, cor, alpha=255, raio=0, contorno=None, esp=2):
        s = self.ss
        caixa = [x0 * s, y0 * s, x1 * s, y1 * s]
        if contorno:
            self.d.rounded_rectangle(caixa, radius=raio * s, outline=self._c(contorno, alpha), width=max(1, int(esp * s)))
        else:
            self.d.rounded_rectangle(caixa, radius=raio * s, fill=self._c(cor, alpha))

    def arco(self, x, y, r, ini, fim, cor, alpha=255, esp=2):
        s = self.ss
        self.d.arc([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], ini, fim, fill=self._c(cor, alpha),
                   width=max(1, int(esp * s)))

    def poligono(self, pts, cor, alpha=255):
        s = self.ss
        self.d.polygon([(x * s, y * s) for x, y in pts], fill=self._c(cor, alpha))

    def reduzida(self) -> Image.Image:
        return self.img.reduce(self.ss) if self.ss > 1 else self.img


def brilho_suave(img: Image.Image, raio=18, forca=0.6) -> Image.Image:
    """Glow: desfoca a camada e soma por baixo (efeito de luz difusa)."""
    w, h = img.size
    g = img.resize((w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(max(1, raio / 4)))
    g = g.resize((w, h), Image.BILINEAR)
    if forca < 1:
        a = g.getchannel("A").point(lambda v: int(v * forca))
        g.putalpha(a)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(img)
    return out


class Particulas:
    """Partículas de poeira/bokeh em camadas (paralaxe) — profundidade em cenas estáticas."""

    def __init__(self, w, h, n=60, semente=1, cor="creme"):
        rnd = random.Random(semente)
        self.w, self.h, self.cor = w, h, cor
        self.p = []
        for _ in range(n):
            prof = rnd.random()
            self.p.append({
                "x": rnd.random() * w, "y": rnd.random() * h, "prof": prof,
                "r": (1.2 + prof * 5.5) * (min(w, h) / 1080),
                "vx": (rnd.random() - 0.5) * 6 * (0.3 + prof), "vy": -(2 + rnd.random() * 8) * (0.3 + prof),
                "a": 25 + prof * 70, "fase": rnd.random() * 6.28,
            })

    def desenhar(self, cam: Camada, t: float, alpha=1.0):
        for q in self.p:
            x = (q["x"] + q["vx"] * t) % self.w
            y = (q["y"] + q["vy"] * t) % self.h
            a = q["a"] * (0.6 + 0.4 * math.sin(t * 0.8 + q["fase"])) * alpha
            cam.circulo(x, y, q["r"], self.cor, a)


def compor(base: Image.Image, *camadas) -> Image.Image:
    out = base.convert("RGBA")
    for c in camadas:
        if c is None:
            continue
        if isinstance(c, Camada):
            c = c.reduzida()
        out.alpha_composite(c)
    return out


def duotone(img: Image.Image, escuro="marrom_noite", claro="creme", meio="bordo", forca=1.0) -> Image.Image:
    """Mapeia luminância para a paleta do canal (uso em thumbnails e imagens de arquivo)."""
    g = np.asarray(img.convert("L"), np.float32) / 255.0
    e, m, c = (np.array(rgb(x), np.float32) for x in (escuro, meio, claro))
    g3 = g[..., None]
    lo = e * (1 - g3 * 2) + m * (g3 * 2)
    hi = m * (2 - g3 * 2) + c * (g3 * 2 - 1)
    out = np.where(g3 < 0.5, lo, hi)
    if forca < 1:
        out = out * forca + np.asarray(img.convert("RGB"), np.float32) * (1 - forca)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def grade_documental(img: Image.Image) -> Image.Image:
    """Correção de cor da identidade: menos saturação, preto levantado, tons quentes."""
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = lum + (a - lum) * 0.78                      # dessatura 22%
    a = 0.035 + a * 0.94                            # preto levantado / branco contido
    a = a * np.array([1.03, 1.0, 0.95], np.float32)  # aquece
    a = np.clip((a - 0.5) * 1.06 + 0.5, 0, 1)       # contraste leve
    return Image.fromarray((a * 255).astype(np.uint8), "RGB")
