"""Cenas ilustradas em movimento: paralaxe entre camadas, respiração da personagem, entrada dos elementos,
quadrinhos com painéis que surgem em sequência. Compatível com 16:9 e 9:16."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from . import ilustracoes as I
from .graficos import ease_in_out, ease_out, fade_io, finalizar, prog
from .render import Gravador, _card_texto, _rodape_fonte


def _lista_extras(v):
    return [x.strip() for x in str(v or "").split("|") if x.strip()]


def spec_da_cena(params: dict) -> dict:
    return {"cenario": params.get("cenario", "sala"), "pose": params.get("pose", "em_pe"),
            "expressao": params.get("expressao", "neutra"), "extras": _lista_extras(params.get("extras")),
            "espelhar": str(params.get("espelhar", "")).lower() in ("sim", "1", "true")}


def camadas(spec: dict, cache: Path, r=None):
    """Renderiza (com cache por conteúdo) as 3 camadas PNG de uma cena ilustrada."""
    chave = hashlib.sha1(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:12]
    nomes = [cache / f"ilu_{chave}_{s}.png" for s in ("fundo", "personagem", "extras")]
    if not nomes[0].exists():
        f, p, e = I.compor_cena(spec["cenario"], spec["pose"], spec["expressao"], spec["extras"], espelhar=spec["espelhar"])
        I.renderizar_camadas(cache, f"ilu_{chave}", (f, p, e), r)
    return [n if n.exists() else None for n in nomes]


def ancora_x(spec) -> float:
    """Posição horizontal da personagem (0–1) para enquadrar a versão vertical."""
    pose = spec["pose"] or ""
    if spec["cenario"] == "mesa_de_cima" or not pose or pose == "nenhuma":
        return 0.79 if any(e.startswith("celular_mesa") for e in spec["extras"]) else 0.5
    tab = I.POSICAO_SENTADA if pose.startswith("sentada") else I.POSICAO_PERSONAGEM
    x = (tab.get(spec["cenario"]) or (960, 0, 0))[0]
    return x / I.W


def _dentro(bx, iw, ih):
    """Desloca o recorte para dentro da imagem (sem alterar o tamanho)."""
    x0, y0, x1, y1 = bx
    dx = -x0 if x0 < 0 else (iw - x1 if x1 > iw else 0)
    dy = -y0 if y0 < 0 else (ih - y1 if y1 > ih else 0)
    return (max(0, x0 + dx), max(0, y0 + dy), min(iw, x1 + dx), min(ih, y1 + dy))


def _caixa(k, w, h, iw, ih, zoom0, zoom1, cx_rel=0.5, pan=0.0):
    ar = w / h
    bw, bh = (ih * ar, ih) if iw / ih > ar else (iw, iw / ar)
    z = zoom0 + (zoom1 - zoom0) * k
    cw, ch = bw / z, bh / z
    cx = min(max(iw * cx_rel + pan * (iw - cw) * (k - 0.5), cw / 2), iw - cw / 2)
    cy = ih / 2
    return (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)


def render_ilustracao(saida: Path, params: dict, dur: float, w: int, h: int, fps: int, semente: int, cache: Path,
                      texto_tela="", fonte_ref="", crf=15, preset="veryfast"):
    spec = spec_da_cena(params)
    cf, cp, ce = camadas(spec, cache)
    fundo = Image.open(cf).convert("RGB")
    pers = Image.open(cp).convert("RGBA") if cp else None
    extras = Image.open(ce).convert("RGBA") if ce else None
    vertical = h > w
    cx = ancora_x(spec) if vertical else 0.5
    mov = params.get("movimento") or ["zoom_in", "zoom_out", "pan"][semente % 3]
    z0, z1, pan = {"zoom_in": (1.0, 1.06, 0.0), "zoom_out": (1.06, 1.0, 0.0), "pan": (1.06, 1.06, 0.6)}.get(mov, (1.0, 1.05, 0))
    card = _card_texto(w, h, texto_tela, vertical=vertical) if texto_tela else None
    rod = _rodape_fonte(w, h, fonte_ref, vertical=vertical) if fonte_ref else None
    g = Gravador(saida, w, h, fps, crf, preset)
    n = max(1, int(round(dur * fps)))
    for i in range(n):
        t = i / fps
        k = ease_in_out(i / max(1, n - 1))
        cx_rel = cx
        quadro = fundo.resize((w, h), Image.BICUBIC, box=_dentro(_caixa(k, w, h, *fundo.size, z0, z1, cx_rel, pan), *fundo.size)).convert("RGBA")
        if pers is not None:  # paralaxe: personagem se move um pouco mais que o fundo + respiração
            dz = 0.025
            bx = _caixa(k, w, h, *pers.size, z0 + dz * (1 if z0 > z1 else 0), z1 + dz * (1 if z1 >= z0 else 0), cx_rel, pan * 1.3)
            resp = math.sin(t * 1.7 + semente) * 0.0025 * pers.size[1]
            bx = (bx[0], bx[1] + resp, bx[2], bx[3] + resp)
            quadro.alpha_composite(pers.resize((w, h), Image.BICUBIC, box=_dentro(bx, *pers.size)))
        if extras is not None:
            a = ease_out(prog(t, 0.45, 0.6))
            if a > 0:
                sobe = (1 - a) * 0.02 * extras.size[1]
                bx = _caixa(k, w, h, *extras.size, z0, z1, cx_rel, pan)
                bx = (bx[0], bx[1] - sobe, bx[2], bx[3] - sobe)
                ex = extras.resize((w, h), Image.BICUBIC, box=_dentro(bx, *extras.size))
                if a < 1:
                    ex.putalpha(ex.getchannel("A").point(lambda v, a=a: int(v * a)))
                quadro.alpha_composite(ex)
        if card is not None:
            a = fade_io(t, dur, 0.8, 0.6) * ease_out(prog(t, 0.4, 0.8))
            if a > 0:
                c = card.copy()
                c.putalpha(c.getchannel("A").point(lambda v, a=a: int(v * a)))
                quadro.alpha_composite(c)
        if rod is not None:
            quadro.alpha_composite(rod)
        g.escrever(finalizar(quadro, i, grao=False, vinheta=False))
    g.fechar()


def _painel(spec, cache, pw, ph):
    cf, cp, ce = camadas(spec, cache)
    img = Image.open(cf).convert("RGBA")
    for c in (cp, ce):
        if c:
            img.alpha_composite(Image.open(c).convert("RGBA"))
    iw, ih = img.size
    ar = pw / ph
    ch = ih
    cw = min(iw, ch * ar)
    if cw < ch * ar:
        ch = cw / ar
    cx = min(max(ancora_x(spec) * iw, cw / 2), iw - cw / 2)
    return img.resize((pw, ph), Image.LANCZOS, box=(cx - cw / 2, (ih - ch) / 2, cx + cw / 2, (ih + ch) / 2))


def _specs_paineis(params):
    specs = []
    for bloco in str(params.get("paineis", "")).split("||"):
        partes = [x.strip() for x in bloco.split("/")]
        if not partes or not partes[0]:
            continue
        specs.append(spec_da_cena({"cenario": partes[0], "pose": partes[1] if len(partes) > 1 else "em_pe",
                                   "expressao": partes[2] if len(partes) > 2 else "neutra",
                                   "extras": (partes[3] if len(partes) > 3 else "").replace("+", "|")}))
    return specs


def render_quadrinhos(saida: Path, params: dict, dur: float, w: int, h: int, fps: int, semente: int, cache: Path,
                      texto_tela="", fonte_ref="", crf=15, preset="veryfast"):
    """param.paineis: "cenario/pose/expressao/extra1+extra2 || ..." (2 a 4 painéis)."""
    specs = _specs_paineis(params)
    n = max(1, len(specs))
    vertical = h > w
    gut = int(min(w, h) * 0.03)
    if vertical:
        pw, ph = w - 2 * gut, (h - (n + 1) * gut) // n
        pos = [(gut, gut + i * (ph + gut)) for i in range(n)]
    else:
        pw, ph = (w - (n + 1) * gut) // n, h - 2 * gut
        pos = [(gut + i * (pw + gut), gut) for i in range(n)]
    paineis = [_painel(s, cache, pw, ph) for s in specs]
    base = Image.new("RGBA", (w, h), I.C["creme"])
    g = Gravador(saida, w, h, fps, crf, preset)
    passo = max(0.6, (dur - 1.0) / n)
    card = _card_texto(w, h, texto_tela, vertical=vertical) if texto_tela else None
    for i in range(max(1, int(round(dur * fps)))):
        t = i / fps
        q = base.copy()
        d = ImageDraw.Draw(q)
        for k, (pn, (x, y)) in enumerate(zip(paineis, pos)):
            a = ease_out(prog(t, 0.2 + k * passo, 0.5))
            if a <= 0:
                d.rounded_rectangle([x, y, x + pw, y + ph], radius=10, outline=I.C["cinza"], width=3)
                continue
            dy = int((1 - a) * 40)
            p = pn if a >= 1 else pn.copy()
            if a < 1:
                p.putalpha(int(255 * a))
            q.alpha_composite(p, (x, y + dy))
            d.rounded_rectangle([x, y + dy, x + pw, y + ph + dy], radius=10, outline=I.C["contorno"], width=6)
        if card is not None:
            a = fade_io(t, dur, 0.8, 0.6) * ease_out(prog(t, dur * 0.6, 0.8))
            if a > 0:
                c = card.copy()
                c.putalpha(c.getchannel("A").point(lambda v, a=a: int(v * a)))
                q.alpha_composite(c)
        g.escrever(finalizar(q, i, grao=False, vinheta=False))
    g.fechar()


def quadro_estatico(params: dict, w: int, h: int, cache: Path, quadrinhos=False) -> Image.Image:
    """Quadro para storyboard e thumbnails."""
    if quadrinhos:
        specs = _specs_paineis(params)
        n = max(1, len(specs))
        gut = int(min(w, h) * 0.03)
        pw, ph = (w - (n + 1) * gut) // n, h - 2 * gut
        q = Image.new("RGBA", (w, h), I.C["creme"])
        d = ImageDraw.Draw(q)
        for k, sp in enumerate(specs):
            x = gut + k * (pw + gut)
            q.alpha_composite(_painel(sp, cache, pw, ph), (x, gut))
            d.rounded_rectangle([x, gut, x + pw, gut + ph], radius=6, outline=I.C["contorno"], width=3)
        return q.convert("RGB")
    spec = spec_da_cena(params)
    cf, cp, ce = camadas(spec, cache)
    img = Image.open(cf).convert("RGBA")
    for c in (cp, ce):
        if c:
            img.alpha_composite(Image.open(c).convert("RGBA"))
    return img.convert("RGB").resize((w, h), Image.LANCZOS)
