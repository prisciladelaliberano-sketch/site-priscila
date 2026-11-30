"""Thumbnails: 3 conceitos por episódio (PNG 1280×720 + SVG editável) e prancha de legibilidade em tela pequena.

Regras da identidade: no máximo 3 palavras, contraste alto, um único ponto focal, sem promessas enganosas.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import episodios, midias
from .config import cfg, log, rgb
from .graficos import duotone, fonte, fundo, largura, texto
from .render import quadro_preview

W, H = 1280, 720


def _ajustar(txt, nome_fonte, larg_max, tam_max, tam_min=60):
    t = tam_max
    while t > tam_min and largura(txt, fonte(nome_fonte, t)) > larg_max:
        t -= 4
    return fonte(nome_fonte, t)


def _marca(d, ep):
    c = cfg()["canal"]
    fk = fonte("texto_semi", 22)
    rot = f"{ep['id'].replace('EP', 'EP ')}  ·  {c['serie'].upper()}" if ep.get("dia_serie") else c["nome"]
    texto(d, (54, 52), rot, fk, "creme_escuro", 230, "ls", tracking=0.22)


def _imagem_episodio(ep):
    pasta = episodios.pasta(ep, "midias")
    for p in sorted(pasta.glob("*")):
        if p.suffix.lower() in midias.EXT_IMG:
            return Image.open(p).convert("RGB"), p
    for p in sorted(pasta.glob("*")):
        if p.suffix.lower() in midias.EXT_VIDEO:
            from .config import ffmpeg
            tmp = pasta.parent / f"_thumb_{ep['id']}.png"
            ffmpeg(["-ss", "1.5", "-i", str(p), "-frames:v", "1", str(tmp)])
            im = Image.open(tmp).convert("RGB")
            tmp.unlink(missing_ok=True)
            return im, p
    return None, None


def _cover(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def conceito_palavra(ep, c):
    img = fundo("noite", W, H, ep["numero"]).convert("RGBA")
    d = ImageDraw.Draw(img)
    txt = c.get("texto", "").upper()
    f = _ajustar(txt, "titulo_black", W * 0.84, 210)
    bb = d.textbbox((W / 2, H / 2 + 10), txt, font=f, anchor="mm")
    d.rectangle([bb[0] - 10, bb[3] - 26, bb[0] + (bb[2] - bb[0]) * 0.38, bb[3] + 6], fill=rgb("bordo"))
    texto(d, (W / 2, H / 2 + 10), txt, f, "creme", 255, "mm")
    _marca(d, ep)
    return img


def conceito_objeto(ep, c):
    im, _ = _imagem_episodio(ep)
    if im is None:
        im = quadro_preview("foco", W, H, {}, 4.0, 8, ep["numero"] + 2)
    base = duotone(_cover(im, W, H), "marrom_noite", "creme", "bordo").convert("RGBA")
    grad = Image.new("L", (W, 1))
    for x in range(W):
        grad.putpixel((x, 0), int(230 * max(0, 1 - x / (W * 0.62)) ** 1.3))
    sombra = Image.new("RGBA", (W, H), rgb("marrom_noite") + (255,))
    sombra.putalpha(grad.resize((W, H)))
    base.alpha_composite(sombra)
    d = ImageDraw.Draw(base)
    txt = c.get("texto", "").upper()
    f = _ajustar(txt, "titulo_black", W * 0.5, 150)
    d.rectangle([60, H / 2 - f.size * 0.85, 68, H / 2 + f.size * 0.55], fill=rgb("bordo_claro"))
    texto(d, (92, H / 2), txt, f, "creme", 255, "lm")
    _marca(d, ep)
    return base


def conceito_dado(ep, c):
    txt = c.get("texto", "")
    numerico = any(ch.isdigit() for ch in txt)
    if numerico:
        partes = txt.split()
        valor, unid = partes[0], " ".join(partes[1:])
        img = fundo("noite", W, H, ep["numero"] + 1).convert("RGBA")
        d = ImageDraw.Draw(img)
        fn, fu = fonte("titulo_black", 400), fonte("titulo", 150)
        wn, wu = largura(valor, fn), largura(unid, fu)
        x = W / 2 - (wn + wu + 20) / 2
        d.ellipse([W / 2 - 300, H / 2 - 300, W / 2 + 300, H / 2 + 300], outline=rgb("bordo_claro"), width=6)
        d.rectangle([W / 2 - 320, H / 2 - 40, W / 2 - 280, H / 2 + 40], fill=rgb("marrom_noite"))
        texto(d, (x, H / 2), valor, fn, "creme", 255, "lm")
        texto(d, (x + wn + 20, H / 2 + 70), unid, fu, "bordo_claro", 255, "lm")
        _marca(d, ep)
        return img
    else:
        im = quadro_preview("rede_neural", W, H, {"densidade": 26}, 4.0, 8, ep["numero"] + 5)
    img = im.convert("RGBA")
    d = ImageDraw.Draw(img)
    if not numerico:
        f = _ajustar(txt.upper(), "titulo_black", W * 0.8, 170)
        sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sombra).text((W / 2, H / 2 + 6), txt.upper(), font=f, fill=(20, 12, 10, 200), anchor="mm")
        img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(14)))
        texto(d, (W / 2, H / 2), txt.upper(), f, "creme", 255, "mm")
    _marca(d, ep)
    return img


def conceito_ilustrado(ep, c):
    """Estilo ilustrado (mistura): personagem do canal à direita + título na tipografia/paleta da marca à esquerda."""
    from . import render_ilustracao as RI
    from .montagem import CACHE_ILU
    CACHE_ILU.mkdir(parents=True, exist_ok=True)
    spec = ep.get("thumbnail_ilustracao") or {"cenario": "sala", "pose": "segurando_celular", "expressao": "surpresa",
                                               "extras": "notificacoes:3"}
    cena = RI.quadro_estatico(spec, 1920, 1080, CACHE_ILU)
    cena = cena.crop((560, 0, 1920, 1080)).resize((int(1360 * H / 1080), H), Image.LANCZOS)
    img = Image.new("RGBA", (W, H), rgb("bordo"))
    img.paste(cena, (W - cena.width, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 0), (560, 0), (470, H), (0, H)], fill=rgb("bordo"))
    d.line([(560, 0), (470, H)], fill=rgb("creme"), width=8)
    palavras = (c.get("texto") or "ATENÇÃO?").upper().split()
    f = _ajustar(max(palavras, key=len), "titulo_black", 430, 150)
    y = H / 2 - (len(palavras) - 1) * f.size * 0.55
    for i, p_ in enumerate(palavras):
        texto(d, (50, y + i * f.size * 1.08), p_, f, "creme", 255, "lm")
    _marca(d, ep)
    return img


def _svg(png: Path, ep, c, saida: Path):
    """Template SVG editável (Inkscape/Figma, gratuitos): imagem de fundo + texto vivo nas fontes do canal."""
    b64 = base64.b64encode(png.read_bytes()).decode()
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <!-- Template editável — {ep['id']} / {c.get('conceito')}. Camada 'arte' = PNG renderizado; camada 'texto' = editável.
       Fontes: Playfair Display e Inter (00_IDENTIDADE_VISUAL/fontes). Cores: #6F263D #F6F1E8 #352A26 -->
  <g id="arte"><image width="{W}" height="{H}" xlink:href="data:image/png;base64,{b64}"/></g>
  <g id="texto_editavel" style="display:none">
    <text x="{W / 2}" y="{H / 2}" text-anchor="middle" dominant-baseline="middle" font-family="Playfair Display" font-weight="900" font-size="180" fill="#F6F1E8">{c.get('texto', '')}</text>
  </g>
</svg>"""
    saida.write_text(svg, encoding="utf-8")


def gerar(ep_id: str):
    ep = episodios.obter(ep_id)
    pasta = episodios.pasta(ep, "thumbnails")
    funcs = [conceito_palavra, conceito_objeto, conceito_dado, conceito_ilustrado]
    conceitos = list(ep.get("thumbnail_conceitos") or [{"conceito": "Palavra única", "texto": ep["titulo_provisorio"][:12]}] * 3)
    conceitos.append({"conceito": "Ilustrado", "texto": ep.get("thumbnail_texto_ilustrado") or "Atenção roubada?"})
    arquivos = []
    for i, (fn, c) in enumerate(zip(funcs, conceitos), 1):
        img = fn(ep, c).convert("RGB")
        p = pasta / f"{ep['id']}_thumb_{i}_{fn.__name__.split('_')[1]}.png"
        img.save(p, optimize=True)
        if p.stat().st_size > 2 * 1024 * 1024:  # limite do YouTube: 2 MB
            img.save(p.with_suffix(".jpg"), quality=90)
            p.unlink()
            p = p.with_suffix(".jpg")
        _svg(p, ep, c, p.with_suffix(".svg"))
        arquivos.append(p)
    # prancha de legibilidade: tamanho real, celular (320 px) e lista lateral (168 px)
    prancha = Image.new("RGB", (W + 360, (H // 2) * len(arquivos) + 40), rgb("marrom_noite"))
    d = ImageDraw.Draw(prancha)
    for i, p in enumerate(arquivos):
        im = Image.open(p).convert("RGB")
        y = 20 + i * (H // 2)
        prancha.paste(im.resize((W // 2, H // 2)), (20, y))
        prancha.paste(im.resize((320, 180)), (W // 2 + 60, y + 20))
        prancha.paste(im.resize((168, 94)), (W // 2 + 60, y + 220))
        texto(d, (W // 2 + 400, y + 30), f"Conceito {i + 1}", fonte("texto_semi", 22), "creme", 255)
        texto(d, (W // 2 + 400, y + 64), conceitos[i].get("conceito", ""), fonte("texto", 20), "cinza_quente", 255)
        texto(d, (W // 2 + 240, y + 330), "← 168 px (lista lateral)", fonte("texto", 16), "cinza_quente", 255)
    prancha.save(pasta / f"{ep['id']}_prancha_legibilidade.png")
    log(f"✔ {len(arquivos)} thumbnails + SVG editáveis + prancha de legibilidade em {pasta}")
    return arquivos
