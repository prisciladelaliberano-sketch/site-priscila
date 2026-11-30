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
    chave = hashlib.sha1(json.dumps(dict(spec, _res=2), sort_keys=True).encode()).hexdigest()[:12]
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


# ---------------------------------------------------------------- planos de câmera e palavras-chave
PLANOS = {"geral": 1.0, "medio": 0.62, "close": 0.40}
SEQ_PLANOS = ["geral", "close", "medio", "close", "geral", "medio"]


def alvos(spec):
    """Centros (relativos 0–1) para cada tipo de plano."""
    pp = I.pos_personagem(spec["cenario"], spec["pose"])
    if pp:
        x, yc, yb, _ = pp
        return {"geral": (0.5, 0.5), "medio": (x / I.W, yb / I.H), "close": (x / I.W, yc / I.H)}
    if spec["cenario"] == "mesa_de_cima" and any(e.startswith("celular_mesa") for e in spec["extras"]):
        return {"geral": (0.5, 0.5), "medio": (0.7, 0.4), "close": (0.79, 0.35)}
    return {"geral": (0.5, 0.5), "medio": (0.5, 0.5), "close": (0.5, 0.45)}


def _box_plano(iw, ih, w, h, frac, cxr, cyr, push):
    bh = ih * frac / push
    bw = bh * w / h
    if bw > iw:
        bw, bh = iw, iw * h / w
    cx = min(max(cxr * iw, bw / 2), iw - bw / 2)
    cy = min(max(cyr * ih, bh / 2), ih - bh / 2)
    return (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)


def plano_de_cortes(dur, semente, tem_personagem=True, duracao_plano=3.6):
    n = max(1, int(round(dur / duracao_plano)))
    seq = SEQ_PLANOS if tem_personagem else ["geral", "medio"]
    off = 0 if semente % 2 == 0 else 2
    planos = [seq[0]] + [seq[(off + k) % len(seq)] for k in range(1, n)]
    for k in range(1, n):  # nunca repetir o mesmo plano em sequência
        if planos[k] == planos[k - 1]:
            planos[k] = "medio" if planos[k] != "medio" else "geral"
    return [(k * dur / n, (k + 1) * dur / n, planos[k]) for k in range(n)]


_ROTULOS = {}


def rotulo(palavra: str, escala=1.0) -> Image.Image:
    """Palavra-chave em destaque: caixa bordô com contorno, tipografia pesada creme."""
    chave = (palavra, round(escala, 2))
    if chave in _ROTULOS:
        return _ROTULOS[chave]
    from .graficos import fonte
    f = fonte("titulo_black", int(92 * escala))
    txt = palavra.upper()
    larg = int(f.getlength(txt))
    pad_x, pad_y = int(34 * escala), int(20 * escala)
    img = Image.new("RGBA", (larg + 2 * pad_x + 20, f.size + 2 * pad_y + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    caixa = [8, 8, larg + 2 * pad_x + 8, f.size + 2 * pad_y + 14]
    d.rounded_rectangle([caixa[0] + 8, caixa[1] + 10, caixa[2] + 8, caixa[3] + 10], radius=int(18 * escala), fill=(30, 20, 18, 150))
    d.rounded_rectangle(caixa, radius=int(18 * escala), fill=I.C["bordo"], outline=I.C["contorno"], width=max(3, int(6 * escala)))
    d.text((caixa[0] + pad_x, caixa[1] + pad_y - int(6 * escala)), txt, font=f, fill=I.C["creme"])
    img = img.rotate(-2.5 if len(_ROTULOS) % 2 else 2.0, resample=Image.BICUBIC, expand=True)
    _ROTULOS[chave] = img
    return img


def desenhar_palavras(quadro: Image.Image, t: float, palavras: list, w: int, h: int):
    """palavras = [(t_rel, texto)]: cada uma entra com 'pop' (overshoot) no instante falado e some após ~1,8 s."""
    from .graficos import ease_out_back
    esc = min(w, h) / 1080
    for k, (t0, txt) in enumerate(palavras):
        dt = t - t0
        if dt < 0 or dt > 2.1:
            continue
        a = 1.0 if dt < 1.85 else max(0.0, 1 - (dt - 1.85) / 0.25)
        s = 0.55 + 0.45 * ease_out_back(min(1.0, dt / 0.28), 2.2)
        lab = rotulo(txt, esc * (1.15 if h > w else 1.0))
        lw, lh = int(lab.width * s), int(lab.height * s)
        if lw < 4 or lh < 4:
            continue
        l2 = lab.resize((lw, lh), Image.BICUBIC)
        if a < 1:
            l2.putalpha(l2.getchannel("A").point(lambda v, a=a: int(v * a)))
        y = int(h * (0.79 if h <= w else 0.56)) - lh // 2
        quadro.alpha_composite(l2, (max(0, w // 2 - lw // 2), max(0, y)))


def render_ilustracao(saida: Path, params: dict, dur: float, w: int, h: int, fps: int, semente: int, cache: Path,
                      texto_tela="", fonte_ref="", crf=15, preset="veryfast", palavras=None):
    spec = spec_da_cena(params)
    cf, cp, ce = camadas(spec, cache)
    fundo = Image.open(cf).convert("RGB")
    pers = Image.open(cp).convert("RGBA") if cp else None
    extras = Image.open(ce).convert("RGBA") if ce else None
    iw, ih = fundo.size
    vertical = h > w
    al = alvos(spec)
    cortes = plano_de_cortes(dur, semente, pers is not None)
    if params.get("plano"):  # plano fixo pedido no roteiro
        cortes = [(0, dur, params["plano"])]
    card = _card_texto(w, h, texto_tela, vertical=vertical) if texto_tela else None
    rod = _rodape_fonte(w, h, fonte_ref, vertical=vertical) if fonte_ref else None
    palavras = palavras or []
    g = Gravador(saida, w, h, fps, crf, preset)
    n = max(1, int(round(dur * fps)))
    for i in range(n):
        t = i / fps
        c0, c1, tipo = next((c for c in cortes if c[0] <= t < c[1]), cortes[-1])
        k = (t - c0) / max(0.01, c1 - c0)
        push = 1.0 + 0.05 * ease_in_out(k)
        frac = PLANOS[tipo] if not vertical else min(1.0, PLANOS[tipo] * 1.25)
        cxr, cyr = al[tipo] if (tipo != "geral" or vertical) else al["geral"]
        if vertical and tipo == "geral":
            cxr = al["medio"][0]
        bx = _box_plano(iw, ih, w, h, frac, cxr, cyr, push)
        quadro = fundo.resize((w, h), Image.BICUBIC, box=bx).convert("RGBA")
        if pers is not None:  # paralaxe leve + respiração
            resp = math.sin(t * 1.7 + semente) * 0.002 * ih
            bp = _box_plano(iw, ih, w, h, frac, cxr, cyr, push * 1.015)
            bp = _dentro((bp[0], bp[1] + resp, bp[2], bp[3] + resp), iw, ih)
            quadro.alpha_composite(pers.resize((w, h), Image.BICUBIC, box=bp))
        if extras is not None:
            from .graficos import ease_out_back
            a = min(1.0, max(0.0, (t - 0.3) / 0.2))
            if a > 0:
                pop = 0.92 + 0.08 * ease_out_back(min(1.0, (t - 0.3) / 0.35), 2.0)
                cx_, cy_ = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
                bw_, bh_ = (bx[2] - bx[0]) / pop, (bx[3] - bx[1]) / pop
                be = _dentro((cx_ - bw_ / 2, cy_ - bh_ / 2, cx_ + bw_ / 2, cy_ + bh_ / 2), iw, ih)
                ex = extras.resize((w, h), Image.BICUBIC, box=be)
                if a < 1:
                    ex.putalpha(ex.getchannel("A").point(lambda v, a=a: int(v * a)))
                quadro.alpha_composite(ex)
        if card is not None:
            a = fade_io(t, dur, 0.5, 0.4) * ease_out(prog(t, 0.3, 0.5))
            if a > 0:
                c = card.copy()
                c.putalpha(c.getchannel("A").point(lambda v, a=a: int(v * a)))
                quadro.alpha_composite(c)
        if rod is not None:
            quadro.alpha_composite(rod)
        desenhar_palavras(quadro, t, palavras, w, h)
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
                      texto_tela="", fonte_ref="", crf=15, preset="veryfast", palavras=None):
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
    passo = max(0.5, min(2.2, (dur - 1.0) / n))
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
        desenhar_palavras(q, t, palavras or [], w, h)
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
