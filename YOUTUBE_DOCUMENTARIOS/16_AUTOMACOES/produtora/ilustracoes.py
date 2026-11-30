"""Ilustrações em estilo cartum, desenhadas pelo próprio sistema (SVG → PNG). Sem IA, sem custo, sem licença de terceiros.

- Personagem recorrente do canal ("Lia"): boneco articulado com poses e expressões.
- Cenários: sala, escritório, quarto, parque, cozinha, mesa vista de cima, fundo liso.
- Extras: notificações, balão de pensamento, relógio, post-it, livro, xícara, interrogações, brilhos, "zzz".
- Camadas separadas (fundo / personagem / extras) para animar com profundidade (paralaxe).
"""
from __future__ import annotations

import math
from pathlib import Path

W, H = 1920, 1080

C = {  # paleta das ilustrações (mistura: cenas coloridas + acentos da marca)
    "contorno": "#2A1F1C", "pele": "#C98B62", "pele_s": "#A86E4B", "cabelo": "#2B1E1A", "cabelo_b": "#4A3128",
    "blusa": "#F2B84B", "blusa_s": "#D99A2B", "calca": "#3E6FA8", "calca_s": "#2F5687", "tenis": "#F6F1E8",
    "bordo": "#6F263D", "bordo_c": "#9A4560", "creme": "#F6F1E8", "rosa": "#E9788F", "laranja": "#F28C38",
    "mostarda": "#F2B84B", "azul": "#3E7CB1", "azul_c": "#A7D3EE", "verde": "#4C9A6A", "verde_c": "#9CCB86",
    "verde_mesa": "#1F6B45", "parede": "#F7E3C6", "parede2": "#E8D2C4", "chao": "#D9A86C", "chao_s": "#C08F55",
    "madeira": "#A8683B", "madeira_c": "#C9864F", "noite": "#26304F", "noite_c": "#3B4A73", "cinza": "#8E8A87",
    "branco": "#FFFFFF", "tela": "#BFE3F2",
}
K = 6  # espessura do contorno
SOMBRA = False  # sombreamento em dois tons (estilo editorial)
_SOMBRAS = {}


def estilo_editorial():
    """Estilo v2 (direção de arte aprovada): contorno marrom fino, cores mais sóbrias, sombreamento em dois tons."""
    global K, SOMBRA
    C.update({"contorno": "#3B2C26", "pele": "#C68E68", "pele_s": "#A6704E", "cabelo": "#2E211D", "cabelo_b": "#4C362C",
              "blusa": "#D9A440", "blusa_s": "#B5832C", "calca": "#5F7FA6", "calca_s": "#4A6588", "tenis": "#EFE6D8",
              "bordo": "#6F263D", "bordo_c": "#8E3A55"})
    _SOMBRAS.update({C["blusa"]: C["blusa_s"], C["calca"]: C["calca_s"], C["pele"]: C["pele_s"]})
    K = 4
    SOMBRA = True


def _p(x):
    return f"{x:.1f}"


def membro(x, y, ang1, l1, ang2, l2, larg, cor, ponta=None):
    """Membro com duas partes (braço/perna). Ângulos em graus a partir da vertical para baixo (positivo = sentido horário)."""
    a1 = math.radians(ang1)
    x1, y1 = x - math.sin(a1) * l1, y + math.cos(a1) * l1
    a2 = math.radians(ang1 + ang2)
    x2, y2 = x1 - math.sin(a2) * l2, y1 + math.cos(a2) * l2
    d = f"M{_p(x)},{_p(y)} L{_p(x1)},{_p(y1)} L{_p(x2)},{_p(y2)}"
    s = (f'<path d="{d}" fill="none" stroke="{C["contorno"]}" stroke-width="{larg + 2 * K}" stroke-linecap="round" stroke-linejoin="round"/>'
         f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>')
    if SOMBRA and cor in _SOMBRAS:  # sombra do lado oposto à luz (luz vem da esquerda)
        s += (f'<path d="{d}" fill="none" stroke="{_SOMBRAS[cor]}" stroke-width="{larg * 0.38:.1f}" stroke-linecap="round" '
              f'stroke-linejoin="round" opacity="0.85" transform="translate({larg * 0.26:.1f},0)"/>')
    return s, (x2, y2), math.degrees(a2)


def mao(x, y, r=17):
    return f'<circle cx="{_p(x)}" cy="{_p(y)}" r="{r}" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>'


def celular(x, y, ang=0, s=1.0, aceso=True):
    return (f'<g transform="translate({_p(x)},{_p(y)}) rotate({ang}) scale({s})">'
            f'<rect x="-22" y="-40" width="44" height="80" rx="9" fill="{C["noite"]}" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>'
            f'<rect x="-15" y="-31" width="30" height="58" rx="4" fill="{C["tela"] if aceso else C["noite_c"]}"/></g>')


EXPRESSOES = ("neutra", "sorriso", "preocupada", "cansada", "surpresa", "concentrada", "pensativa")


def cabeca(x, y, expressao="neutra", olhar=(0, 0)):
    ox, oy = olhar
    pc, cb = C["pele"], C["cabelo"]
    s = []
    # coque e cabelo de trás
    s.append(f'<circle cx="{_p(x + 8)}" cy="{_p(y - 92)}" r="38" fill="{cb}" stroke="{C["contorno"]}" stroke-width="{K}"/>')
    s.append(f'<path d="M{_p(x - 74)},{_p(y + 10)} C{_p(x - 86)},{_p(y - 80)} {_p(x + 86)},{_p(y - 90)} {_p(x + 74)},{_p(y + 10)} '
             f'L{_p(x + 66)},{_p(y + 52)} L{_p(x - 66)},{_p(y + 52)} Z" fill="{cb}" stroke="{C["contorno"]}" stroke-width="{K}"/>')
    # orelhas + brincos
    for sx in (-1, 1):
        s.append(f'<ellipse cx="{_p(x + sx * 62)}" cy="{_p(y + 8)}" rx="13" ry="18" fill="{pc}" stroke="{C["contorno"]}" stroke-width="{K}"/>')
        s.append(f'<circle cx="{_p(x + sx * 63)}" cy="{_p(y + 33)}" r="6" fill="{C["bordo_c"]}" stroke="{C["contorno"]}" stroke-width="3"/>')
    # rosto
    s.append(f'<ellipse cx="{_p(x)}" cy="{_p(y + 5)}" rx="60" ry="68" fill="{pc}" stroke="{C["contorno"]}" stroke-width="{K}"/>')
    # franja ondulada
    s.append(f'<path d="M{_p(x - 62)},{_p(y - 5)} C{_p(x - 60)},{_p(y - 70)} {_p(x + 10)},{_p(y - 88)} {_p(x + 62)},{_p(y - 20)} '
             f'C{_p(x + 30)},{_p(y - 48)} {_p(x + 5)},{_p(y - 38)} {_p(x - 15)},{_p(y - 52)} C{_p(x - 30)},{_p(y - 30)} {_p(x - 48)},{_p(y - 22)} {_p(x - 62)},{_p(y - 5)} Z" '
             f'fill="{cb}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{_p(x - 20)},{_p(y - 70)} C{_p(x)},{_p(y - 80)} {_p(x + 25)},{_p(y - 72)} {_p(x + 40)},{_p(y - 55)}" fill="none" stroke="{C["cabelo_b"]}" stroke-width="5" stroke-linecap="round"/>')
    # bochechas
    for sx in (-1, 1):
        s.append(f'<ellipse cx="{_p(x + sx * 34)}" cy="{_p(y + 30)}" rx="12" ry="7" fill="{C["rosa"]}" opacity="0.55"/>')
    # olhos
    ey = y + 6
    for sx in (-1, 1):
        ex = x + sx * 24
        if expressao == "cansada":
            s.append(f'<path d="M{_p(ex - 11)},{_p(ey + 2)} Q{_p(ex)},{_p(ey + 8)} {_p(ex + 11)},{_p(ey + 2)}" fill="none" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>')
        elif expressao == "sorriso":
            s.append(f'<path d="M{_p(ex - 11)},{_p(ey + 4)} Q{_p(ex)},{_p(ey - 8)} {_p(ex + 11)},{_p(ey + 4)}" fill="none" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>')
        else:
            r = 10 if expressao == "surpresa" else 8
            dy = 4 if expressao == "concentrada" else 0
            s.append(f'<circle cx="{_p(ex + ox * 4)}" cy="{_p(ey + oy * 4 + dy)}" r="{r}" fill="{C["contorno"]}"/>')
            s.append(f'<circle cx="{_p(ex + ox * 4 + 3)}" cy="{_p(ey + oy * 4 + dy - 3)}" r="2.6" fill="{C["branco"]}"/>')
    # óculos redondos (marca da personagem)
    for sx in (-1, 1):
        s.append(f'<circle cx="{_p(x + sx * 24)}" cy="{_p(ey)}" r="20" fill="{C["branco"]}" fill-opacity="0.18" stroke="{C["bordo"]}" stroke-width="4.5"/>')
    s.append(f'<path d="M{_p(x - 5)},{_p(ey - 2)} Q{_p(x)},{_p(ey - 7)} {_p(x + 5)},{_p(ey - 2)}" fill="none" stroke="{C["bordo"]}" stroke-width="4"/>')
    # sobrancelhas
    by = y - 24
    incl = {"preocupada": 8, "pensativa": 4, "surpresa": -6, "concentrada": -4, "cansada": 2}.get(expressao, 0)
    lev = -8 if expressao == "surpresa" else 0
    for sx in (-1, 1):
        bx = x + sx * 25
        s.append(f'<path d="M{_p(bx - 13)},{_p(by + lev + (incl if sx < 0 else -incl) * 0.5 * -1)} L{_p(bx + 13)},{_p(by + lev + (incl if sx < 0 else -incl) * 0.5)}" '
                 f'stroke="{C["cabelo"]}" stroke-width="6" stroke-linecap="round"/>' if sx < 0 else
                 f'<path d="M{_p(bx - 13)},{_p(by + lev - incl * 0.5)} L{_p(bx + 13)},{_p(by + lev + incl * 0.5)}" stroke="{C["cabelo"]}" stroke-width="6" stroke-linecap="round"/>')
    # nariz
    s.append(f'<path d="M{_p(x + 2)},{_p(y + 16)} Q{_p(x + 8)},{_p(y + 28)} {_p(x - 2)},{_p(y + 30)}" fill="none" stroke="{C["pele_s"]}" stroke-width="4" stroke-linecap="round"/>')
    # boca
    my = y + 44
    bocas = {
        "neutra": f'<path d="M{_p(x - 13)},{_p(my)} Q{_p(x)},{_p(my + 8)} {_p(x + 13)},{_p(my)}" fill="none" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>',
        "sorriso": f'<path d="M{_p(x - 20)},{_p(my - 4)} Q{_p(x)},{_p(my + 24)} {_p(x + 20)},{_p(my - 4)} Z" fill="{C["bordo"]}" stroke="{C["contorno"]}" stroke-width="5" stroke-linejoin="round"/>',
        "preocupada": f'<path d="M{_p(x - 15)},{_p(my + 4)} Q{_p(x - 7)},{_p(my - 4)} {_p(x)},{_p(my + 3)} Q{_p(x + 7)},{_p(my + 9)} {_p(x + 15)},{_p(my + 1)}" fill="none" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>',
        "cansada": f'<path d="M{_p(x - 12)},{_p(my + 3)} L{_p(x + 12)},{_p(my + 3)}" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>',
        "surpresa": f'<ellipse cx="{_p(x)}" cy="{_p(my + 4)}" rx="9" ry="12" fill="{C["bordo"]}" stroke="{C["contorno"]}" stroke-width="5"/>',
        "concentrada": f'<path d="M{_p(x - 9)},{_p(my + 2)} L{_p(x + 9)},{_p(my + 2)}" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>',
        "pensativa": f'<path d="M{_p(x - 12)},{_p(my + 4)} Q{_p(x + 4)},{_p(my - 2)} {_p(x + 14)},{_p(my - 4)}" fill="none" stroke="{C["contorno"]}" stroke-width="5" stroke-linecap="round"/>',
    }
    s.append(bocas.get(expressao, bocas["neutra"]))
    return "".join(s)


# poses: ângulos (ombro, cotovelo) de cada braço; (quadril, joelho) de cada perna; flags
POSES = {
    "em_pe": dict(be=(12, -8), bd=(-12, 8), pe=(4, 0), pd=(-4, 0)),
    "bracos_cruzados": dict(be=(-40, -110), bd=(40, 110), pe=(5, 0), pd=(-5, 0), cruzados=True),
    "segurando_celular": dict(be=(15, -6), bd=(-20, 125), pe=(4, 0), pd=(-4, 0), celular="d"),
    "pensando": dict(be=(10, -5), bd=(-30, 150), pe=(4, 0), pd=(-4, 0), queixo=True),
    "comemorando": dict(be=(150, 15), bd=(-150, -15), pe=(8, 0), pd=(-8, 0)),
    "andando": dict(be=(-18, -12), bd=(-28, -18), pe=(16, -6), pd=(-12, 14)),
    "apontando": dict(be=(12, -8), bd=(-95, -5), pe=(4, 0), pd=(-4, 0)),
    "sentada": dict(be=(18, -40), bd=(-18, 40), pe=(80, -80), pd=(75, -75), sentada=True),
    "sentada_celular": dict(be=(10, -95), bd=(-10, 95), pe=(80, -80), pd=(75, -75), sentada=True, celular="c"),
    "sentada_livro": dict(be=(18, -100), bd=(-18, 100), pe=(80, -80), pd=(75, -75), sentada=True, celular="c", livro=True),
    "deitada_celular": dict(deitada=True),
}


def personagem(x, y, pose="em_pe", expressao="neutra", escala=1.0, olhar=(0, 0), espelhar=False, celular_aceso=True):
    """Lia, a personagem do canal. (x, y) = ponto entre os pés (ou do quadril, se sentada)."""
    pz = POSES.get(pose, POSES["em_pe"])
    tr = f'translate({_p(x)},{_p(y)}) scale({-escala if espelhar else escala},{escala})'
    if pz.get("deitada"):
        return (f'<g transform="{tr}"><g transform="rotate(-90)">{personagem(0, 0, "segurando_celular", expressao, 1.0, olhar, celular_aceso=celular_aceso)}</g></g>')
    sent = pz.get("sentada")
    s = []
    hip_y = -235 if not sent else -10
    sh_y = hip_y - 185
    # pernas (de trás para frente)
    pernas = []
    for lado, key in ((-1, "pe"), (1, "pd")):
        a1, a2 = pz[key]
        seg, fim, ang = membro(lado * 30, hip_y, a1 if not sent else (a1 if lado < 0 else a1 - 3), 125, a2, 115, 46,
                               C["calca"])
        tenis = (f'<g transform="translate({_p(fim[0])},{_p(fim[1])}) rotate({ang:.1f})">'
                 f'<path d="M-24,-6 Q-26,22 0,24 L{34 if lado > 0 or sent else 34},24 Q42,18 36,6 L18,-4 Z" fill="{C["tenis"]}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>'
                 f'<path d="M-22,14 L38,14" stroke="{C["bordo_c"]}" stroke-width="5"/></g>')
        pernas.append(seg + tenis)
    s += pernas
    # braço de trás
    a1, a2 = pz["be"]
    seg_e, mao_e, _ = membro(-72, sh_y + 18, a1, 105, a2, 98, 32, C["blusa"])
    # tronco
    tronco = (f'<path d="M{-74},{sh_y + 8} Q0,{sh_y - 12} 74,{sh_y + 8} L66,{hip_y + 10} Q0,{hip_y + 24} -66,{hip_y + 10} Z" '
              f'fill="{C["blusa"]}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>'
              f'<path d="M-62,{hip_y - 4} Q0,{hip_y + 10} 62,{hip_y - 4}" fill="none" stroke="{C["blusa_s"]}" stroke-width="6"/>'
              f'<path d="M-24,{sh_y - 2} Q0,{sh_y + 22} 24,{sh_y - 2}" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>')
    if SOMBRA:
        tronco += (f'<path d="M30,{sh_y + 4} Q60,{sh_y + 6} 72,{sh_y + 10} L65,{hip_y + 8} Q45,{hip_y + 16} 28,{hip_y + 16} '
                   f'Q40,{(sh_y + hip_y) / 2} 30,{sh_y + 4} Z" fill="{C["blusa_s"]}" opacity="0.8"/>')
    a1, a2 = pz["bd"]
    seg_d, mao_d, ang_d = membro(72, sh_y + 18, a1, 105, a2, 98, 32, C["blusa"])
    pescoco = f'<rect x="-18" y="{sh_y - 40}" width="36" height="46" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>'
    s += [seg_e, mao(*mao_e), pescoco, tronco]
    hy = sh_y - 100
    cab = f'<g transform="translate(0,{hy}) scale(1.32) translate(0,{-hy + 18})">{cabeca(0, hy, expressao, olhar)}</g>'
    if pz.get("cruzados"):
        s += [seg_d, mao(*mao_d), cab]
    else:
        s += [cab, seg_d, mao(*mao_d)]
    if pz.get("celular") == "d":
        s.append(celular(mao_d[0] - 6, mao_d[1] - 30, -15, 1.0, celular_aceso))
        s.append(mao(*mao_d))
    if pz.get("celular") == "c" and pz.get("livro"):
        lx, ly = (mao_d[0] + mao_e[0]) / 2, (mao_d[1] + mao_e[1]) / 2 - 18
        s.append(f'<g transform="translate({_p(lx)},{_p(ly)})">'
                 f'<path d="M-95,-50 Q-48,-62 0,-46 L0,40 Q-48,26 -95,38 Z" fill="#F4ECDD" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>'
                 f'<path d="M95,-50 Q48,-62 0,-46 L0,40 Q48,26 95,38 Z" fill="#FBF6EC" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>'
                 + "".join(f'<path d="M{sx * 15},{-30 + k * 12} L{sx * 80},{-34 + k * 12}" stroke="#CDBFA8" stroke-width="3"/>' for sx in (-1, 1) for k in range(5))
                 + '</g>')
        s += [mao(*mao_e), mao(*mao_d)]
    elif pz.get("celular") == "c":
        s.append(celular((mao_d[0] + mao_e[0]) / 2, (mao_d[1] + mao_e[1]) / 2 - 20, 0, 1.05, celular_aceso))
    return f'<g transform="{tr}">{"".join(s)}</g>'


# ---------------------------------------------------------------- cenários
def _ret(x, y, w, h, cor, rx=0, k=K):
    return f'<rect x="{_p(x)}" y="{_p(y)}" width="{_p(w)}" height="{_p(h)}" rx="{rx}" fill="{cor}" stroke="{C["contorno"]}" stroke-width="{k}"/>'


def planta(x, y, s=1.0):
    folhas = "".join(f'<path d="M0,0 Q{dx * 0.5},{-60 * s} {dx},{-110 * s} Q{dx * 0.2},{-70 * s} 0,0 Z" fill="{C["verde"] if i % 2 else C["verde_c"]}" '
                     f'stroke="{C["contorno"]}" stroke-width="{K - 1}"/>' for i, dx in enumerate((-70, -30, 10, 50, 80)))
    return (f'<g transform="translate({_p(x)},{_p(y)})">{folhas}'
            f'<path d="M-40,0 L40,0 L30,70 L-30,70 Z" fill="{C["laranja"]}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/></g>')


def quadro(x, y, w, h, cor):
    return (_ret(x, y, w, h, C["madeira_c"], 4) + _ret(x + 12, y + 12, w - 24, h - 24, C["creme"], 2, 3) +
            f'<circle cx="{_p(x + w / 2)}" cy="{_p(y + h / 2)}" r="{_p(min(w, h) * 0.22)}" fill="{cor}"/>')


def cenario(nome: str) -> str:
    s = []
    if nome == "sala":
        s += [f'<rect width="{W}" height="{H}" fill="{C["parede"]}"/>', f'<rect y="760" width="{W}" height="320" fill="{C["chao"]}"/>',
              f'<path d="M0,760 L{W},760" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              quadro(330, 220, 170, 210, C["bordo_c"]), quadro(540, 260, 150, 150, C["verde"]),
              f'<ellipse cx="900" cy="930" rx="420" ry="70" fill="{C["mostarda"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              # sofá
              _ret(250, 520, 760, 170, C["verde"], 40), _ret(220, 600, 820, 170, C["verde"], 30),
              _ret(290, 620, 330, 80, C["verde_c"], 20), _ret(640, 620, 330, 80, C["verde_c"], 20),
              _ret(240, 760, 30, 50, C["madeira"], 4), _ret(990, 760, 30, 50, C["madeira"], 4),
              _ret(820, 560, 110, 70, C["rosa"], 16),
              # luminária e planta
              f'<path d="M1500,760 L1500,330" stroke="{C["contorno"]}" stroke-width="8"/>',
              f'<path d="M1440,330 L1560,330 L1530,250 L1470,250 Z" fill="{C["mostarda"]}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>',
              _ret(1460, 752, 80, 14, C["contorno"], 6), planta(1680, 700, 1.2)]
    elif nome == "escritorio":
        s += [f'<rect width="{W}" height="{H}" fill="{C["azul_c"]}"/>', _ret(1180, 140, 520, 380, C["branco"], 6),
              f'<rect x="1196" y="156" width="488" height="348" fill="#CFE9F7"/>',
              f'<path d="M1440,140 L1440,520 M1180,330 L1700,330" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              f'<circle cx="1320" cy="250" r="40" fill="{C["mostarda"]}"/>', f'<rect y="820" width="{W}" height="260" fill="{C["madeira_c"]}"/>',
              _ret(120, 700, 1680, 60, C["madeira"], 8), _ret(200, 760, 40, 330, C["madeira"], 4), _ret(1680, 760, 40, 330, C["madeira"], 4),
              # laptop
              f'<path d="M820,700 L1220,700 L1180,690 L860,690 Z" fill="{C["cinza"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              _ret(870, 470, 300, 220, C["noite"], 14), f'<rect x="890" y="490" width="260" height="180" rx="6" fill="{C["tela"]}"/>',
              f'<path d="M915,525 L1060,525 M915,560 L1120,560 M915,595 L1010,595" stroke="{C["azul"]}" stroke-width="12" stroke-linecap="round"/>',
              # caneca e livros
              _ret(1330, 630, 70, 70, C["bordo_c"], 10), f'<path d="M1400,645 Q1430,665 1400,685" fill="none" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              _ret(330, 640, 200, 30, C["azul"], 4), _ret(345, 610, 180, 30, C["laranja"], 4), _ret(335, 580, 190, 30, C["verde"], 4),
              planta(1600, 630, 0.8)]
    elif nome == "quarto":
        s += [f'<rect width="{W}" height="{H}" fill="{C["noite_c"]}"/>', _ret(1250, 150, 420, 330, C["noite"], 6),
              f'<circle cx="1530" cy="250" r="45" fill="{C["creme"]}"/><circle cx="1510" cy="235" r="45" fill="{C["noite"]}"/>',
              "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{C["creme"]}"/>' for x, y in ((1320, 210), (1400, 330), (1600, 400), (1350, 420))),
              f'<rect y="800" width="{W}" height="280" fill="#2E2A45"/>',
              _ret(200, 520, 60, 360, C["madeira"], 8), _ret(200, 640, 1200, 160, C["azul"], 20), _ret(200, 600, 1200, 70, C["branco"], 30),
              _ret(260, 560, 220, 90, C["creme"], 40), _ret(1420, 640, 160, 160, C["madeira"], 8),
              f'<path d="M1460,640 L1540,640 L1520,560 L1480,560 Z" fill="{C["mostarda"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              f'<circle cx="1500" cy="600" r="160" fill="{C["mostarda"]}" opacity="0.12"/>']
    elif nome == "parque":
        s += [f'<rect width="{W}" height="{H}" fill="#8FCFEF"/>', f'<circle cx="1650" cy="170" r="70" fill="{C["mostarda"]}"/>',
              "".join(f'<g transform="translate({x},{y})"><ellipse rx="90" ry="40" fill="#fff"/><ellipse cx="60" cy="-20" rx="60" ry="40" fill="#fff"/>'
                      f'<ellipse cx="-50" cy="-15" rx="50" ry="35" fill="#fff"/></g>' for x, y in ((300, 160), (900, 120))),
              f'<path d="M0,620 Q480,540 960,600 T1920,580 L1920,1080 L0,1080 Z" fill="{C["verde_c"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>',
              f'<path d="M700,1080 Q900,800 1120,620 L1240,620 Q1080,820 1100,1080 Z" fill="#E7D3B5" stroke="{C["contorno"]}" stroke-width="{K}"/>']
        for x, y, r in ((220, 560, 130), (480, 520, 100), (1500, 540, 140), (1760, 580, 110)):
            s += [_ret(x - 18, y, 36, 160, C["madeira"], 6),
                  f'<circle cx="{x}" cy="{y - 40}" r="{r}" fill="{C["verde"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>']
    elif nome == "cozinha":
        s += [f'<rect width="{W}" height="{H}" fill="#F3EDE2"/>',
              "".join(f'<rect x="{x}" y="{y}" width="80" height="80" fill="none" stroke="#E2D6C3" stroke-width="3"/>'
                      for x in range(0, W, 80) for y in range(300, 700, 80)),
              _ret(0, 700, W, 380, C["azul"], 0), _ret(0, 680, W, 40, C["madeira_c"], 0),
              _ret(200, 120, 600, 170, C["azul"], 8), _ret(1300, 520, 120, 160, C["noite"], 14),
              _ret(1450, 600, 80, 80, C["creme"], 10), planta(1000, 680, 0.6)]
    elif nome == "mesa_de_cima":
        s += [f'<rect width="{W}" height="{H}" fill="{C["verde_mesa"]}"/>',
              "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>'
                      for x, y, r, c in ((360, 220, 34, C["laranja"]), (1520, 260, 30, C["creme"]), (300, 760, 30, C["azul"]), (1600, 820, 32, C["rosa"])))]
    else:  # liso
        cor = {"liso_creme": C["creme"], "liso_azul": C["azul_c"], "liso_mostarda": "#F7D58A", "liso_rosa": "#F6C4CF"}.get(nome, C["creme"])
        s += [f'<rect width="{W}" height="{H}" fill="{cor}"/>',
              f'<circle cx="{W * 0.5}" cy="{H * 0.55}" r="420" fill="#fff" opacity="0.35"/>']
    return "".join(s)


# ---------------------------------------------------------------- extras
def notificacoes(x, y, n=3, escala=1.0):
    itens = ["Nova mensagem", "Alguém comentou", "Lembrete", "Oferta relâmpago", "3 e-mails"]
    s = []
    for i in range(n):
        yy = y - i * 92
        s.append(f'<g transform="translate({_p(x)},{_p(yy)}) scale({escala})">' + _ret(0, 0, 330, 76, C["branco"], 18) +
                 f'<circle cx="40" cy="38" r="20" fill="{[C["bordo_c"], C["azul"], C["laranja"], C["verde"], C["rosa"]][i % 5]}"/>'
                 f'<rect x="74" y="22" width="{200 - i * 20}" height="13" rx="6" fill="{C["contorno"]}" opacity="0.8"/>'
                 f'<rect x="74" y="44" width="{150 - i * 10}" height="10" rx="5" fill="{C["cinza"]}"/>'
                 f'<text x="74" y="0" font-size="1" fill="none">{itens[i % 5]}</text></g>')
    return "".join(s)


def balao(x, y, w=380, h=220, conteudo=""):
    bolhas = "".join(f'<circle cx="{_p(x - 140 + i * 30)}" cy="{_p(y + h / 2 + 50 + i * 30)}" r="{18 - i * 5}" fill="#fff" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>' for i in range(3))
    nuvem = (f'<path d="M{_p(x - w / 2)},{_p(y)} C{_p(x - w / 2 - 30)},{_p(y - h / 2)} {_p(x - w / 4)},{_p(y - h / 2 - 40)} {_p(x)},{_p(y - h / 2)} '
             f'C{_p(x + w / 4)},{_p(y - h / 2 - 40)} {_p(x + w / 2 + 30)},{_p(y - h / 2)} {_p(x + w / 2)},{_p(y)} '
             f'C{_p(x + w / 2 + 30)},{_p(y + h / 2)} {_p(x + w / 4)},{_p(y + h / 2 + 30)} {_p(x)},{_p(y + h / 2)} '
             f'C{_p(x - w / 4)},{_p(y + h / 2 + 30)} {_p(x - w / 2 - 30)},{_p(y + h / 2)} {_p(x - w / 2)},{_p(y)} Z" fill="#fff" stroke="{C["contorno"]}" stroke-width="{K}"/>')
    return bolhas + nuvem + conteudo


def relogio(x, y, r=70, hora=10, minuto=10):
    a_h = math.radians((hora % 12 + minuto / 60) * 30)
    a_m = math.radians(minuto * 6)
    marcas = "".join(f'<path d="M{_p(x + math.sin(math.radians(i * 30)) * r * 0.78)},{_p(y - math.cos(math.radians(i * 30)) * r * 0.78)} '
                     f'L{_p(x + math.sin(math.radians(i * 30)) * r * 0.9)},{_p(y - math.cos(math.radians(i * 30)) * r * 0.9)}" stroke="{C["contorno"]}" stroke-width="4"/>' for i in range(12))
    return (f'<circle cx="{_p(x)}" cy="{_p(y - r - 10)}" r="12" fill="{C["cinza"]}" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>'
            f'<circle cx="{_p(x)}" cy="{_p(y)}" r="{r}" fill="#fff" stroke="{C["contorno"]}" stroke-width="{K + 2}"/>{marcas}'
            f'<path d="M{_p(x)},{_p(y)} L{_p(x + math.sin(a_h) * r * 0.45)},{_p(y - math.cos(a_h) * r * 0.45)}" stroke="{C["contorno"]}" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M{_p(x)},{_p(y)} L{_p(x + math.sin(a_m) * r * 0.7)},{_p(y - math.cos(a_m) * r * 0.7)}" stroke="{C["bordo"]}" stroke-width="5" stroke-linecap="round"/>')


def postit(x, y, ang=-4, texto=""):
    t = f'<text x="0" y="0" text-anchor="middle" font-family="Comic Neue, Comic Sans MS, sans-serif" font-size="44" font-weight="700" fill="{C["contorno"]}">{texto}</text>' if texto else ""
    return (f'<g transform="translate({_p(x)},{_p(y)}) rotate({ang})">'
            f'<rect x="-120" y="-110" width="240" height="230" fill="#000" opacity="0.18" transform="translate(10,12)"/>'
            f'<path d="M-120,-110 L120,-110 L120,90 L90,120 L-120,120 Z" fill="#F7D046" stroke="{C["contorno"]}" stroke-width="{K - 1}"/>'
            f'<path d="M90,120 L95,95 L120,90" fill="#E2B82E" stroke="{C["contorno"]}" stroke-width="{K - 2}"/>{t}</g>')


def livro(x, y, cor=None, ang=0):
    return (f'<g transform="translate({_p(x)},{_p(y)}) rotate({ang})">' + _ret(-110, -80, 220, 160, cor or C["bordo_c"], 8) +
            f'<path d="M-90,-80 L-90,80" stroke="{C["contorno"]}" stroke-width="{K - 1}"/><rect x="-60" y="-40" width="130" height="16" rx="8" fill="{C["creme"]}"/></g>')


def xicara(x, y):
    return (f'<circle cx="{_p(x)}" cy="{_p(y)}" r="70" fill="{C["creme"]}" stroke="{C["contorno"]}" stroke-width="{K}"/>'
            f'<circle cx="{_p(x)}" cy="{_p(y)}" r="50" fill="#6B3E26"/>'
            f'<path d="M{_p(x + 68)},{_p(y - 15)} Q{_p(x + 105)},{_p(y)} {_p(x + 68)},{_p(y + 15)}" fill="none" stroke="{C["contorno"]}" stroke-width="{K + 4}"/>')


def marcas(tipo, x, y, s=1.0):
    if tipo == "interrogacao":
        return "".join(f'<text x="{_p(x + dx)}" y="{_p(y + dy)}" font-family="Arial Black, sans-serif" font-weight="900" font-size="{int(90 * s * k)}" '
                       f'fill="{C["bordo_c"]}" stroke="{C["contorno"]}" stroke-width="4" transform="rotate({r} {_p(x + dx)} {_p(y + dy)})">?</text>'
                       for dx, dy, k, r in ((0, 0, 1, -10), (70, -50, 0.75, 12), (-50, -80, 0.6, -20)))
    if tipo == "brilho":
        return "".join(f'<path d="M{_p(x + dx)},{_p(y + dy - 26 * s)} L{_p(x + dx + 7 * s)},{_p(y + dy - 7 * s)} L{_p(x + dx + 26 * s)},{_p(y + dy)} '
                       f'L{_p(x + dx + 7 * s)},{_p(y + dy + 7 * s)} L{_p(x + dx)},{_p(y + dy + 26 * s)} L{_p(x + dx - 7 * s)},{_p(y + dy + 7 * s)} '
                       f'L{_p(x + dx - 26 * s)},{_p(y + dy)} L{_p(x + dx - 7 * s)},{_p(y + dy - 7 * s)} Z" fill="{C["mostarda"]}" stroke="{C["contorno"]}" stroke-width="3"/>'
                       for dx, dy in ((0, 0), (80, 50), (-60, 70)))
    if tipo == "zzz":
        return "".join(f'<text x="{_p(x + i * 40)}" y="{_p(y - i * 45)}" font-family="Arial Black, sans-serif" font-size="{60 + i * 15}" fill="{C["azul_c"]}" '
                       f'stroke="{C["contorno"]}" stroke-width="3">z</text>' for i in range(3))
    if tipo == "linhas_movimento":
        return "".join(f'<path d="M{_p(x - 40 - i * 10)},{_p(y + i * 40)} L{_p(x - 140 - i * 10)},{_p(y + i * 40)}" stroke="{C["contorno"]}" stroke-width="6" stroke-linecap="round"/>' for i in range(3))
    if tipo == "alerta":
        return (f'<path d="M{_p(x)},{_p(y - 60)} L{_p(x + 60)},{_p(y + 45)} L{_p(x - 60)},{_p(y + 45)} Z" fill="{C["mostarda"]}" stroke="{C["contorno"]}" stroke-width="{K}" stroke-linejoin="round"/>'
                f'<text x="{_p(x)}" y="{_p(y + 32)}" text-anchor="middle" font-family="Arial Black, sans-serif" font-size="70" fill="{C["contorno"]}">!</text>')
    return ""


# ---------------------------------------------------------------- composição
POSICAO_PERSONAGEM = {  # (x, y, escala) em pé
    "sala": (1230, 1050, 1.32), "escritorio": (600, 1070, 1.3), "quarto": (1250, 1050, 1.3), "parque": (1050, 1060, 1.3),
    "cozinha": (900, 1060, 1.32), "mesa_de_cima": None,
}
POSICAO_SENTADA = {"sala": (620, 650, 1.25), "escritorio": (600, 830, 1.2), "quarto": (700, 640, 1.2)}


def pos_personagem(cen, pose):
    """(x, y_cabeca, y_corpo, escala) da personagem em coordenadas 1920×1080, ou None se não houver personagem."""
    if not pose or pose == "nenhuma" or cen == "mesa_de_cima":
        return None
    if pose.startswith("sentada"):
        x, y, e = POSICAO_SENTADA.get(cen, (960, 800, 1.25))
        return x, y - 360 * e, y - 200 * e, e
    x, y, e = POSICAO_PERSONAGEM.get(cen) or (960, 1060, 1.32)
    return x, y - 560 * e, y - 380 * e, e


def svg(conteudo: str, w=W, h=H) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{conteudo}</svg>'


def compor_cena(cen="sala", pose="em_pe", expressao="neutra", extras=(), posicao=None, olhar=(0, 0), espelhar=False,
                texto=""):
    """Devolve as 3 camadas SVG (fundo, personagem, extras)."""
    fundo = cenario(cen)
    pers = ""
    hx, hy = 1250, 300  # âncora (perto da cabeça) para balões e marcas
    nx, ny = 1080, 520  # posição das notificações
    if pose and pose != "nenhuma" and cen != "mesa_de_cima":
        if posicao is None:
            if pose.startswith("sentada"):
                x, y, e = POSICAO_SENTADA.get(cen, (960, 800, 1.25))
            else:
                x, y, e = POSICAO_PERSONAGEM.get(cen) or (960, 1060, 1.32)
        else:
            x, y, e = posicao
        pers = personagem(x, y, pose, expressao, e, olhar, espelhar)
        topo = y - (470 if pose.startswith("sentada") else 690) * e
        hx, hy = x + (-1 if espelhar else 1) * 230 * e, topo
        if hx > W - 260:
            hx = x - 230 * e
        ny = topo + 330 * e
        nx = x - 330 - 200 * e if x > W * 0.55 else x + 190 * e
    ex = []
    for item in extras:
        nome, _, arg = item.partition(":")
        nome = nome.strip()
        if nome == "notificacoes":
            ex.append(notificacoes(nx, ny, int(arg or 3)))
        elif nome == "balao":
            bx, by = min(max(hx + 150, 260), W - 260), max(hy - 20, 170)
            ex.append(balao(bx, by, conteudo=_conteudo_balao(arg.strip() or "interrogacao", bx, by)))
        elif nome == "relogio":
            ex.append(relogio(1450, 300))
        elif nome == "postit":
            ex.append(f'<g transform="translate(960,540) scale(1.7) translate(-960,-540)">{postit(960, 540, -4, arg.strip())}</g>')
        elif nome == "livro":
            ex.append(f'<g transform="translate(520,800) scale(1.6) translate(-520,-800)">{livro(520, 800, ang=-8)}</g>')
        elif nome == "xicara":
            ex.append(f'<g transform="translate(1400,820) scale(1.5) translate(-1400,-820)">{xicara(1400, 820)}</g>')
        elif nome == "celular_mesa":
            ex.append(celular(1520, 380, 15, 3.4, bool(arg != "apagado")))
        elif nome in ("interrogacao", "brilho", "zzz", "alerta", "linhas_movimento"):
            ex.append(marcas(nome, hx, max(hy, 130)))
    if texto:
        ex.append(f'<text x="{W / 2}" y="110" text-anchor="middle" font-family="Arial Black, sans-serif" font-size="64" fill="{C["contorno"]}">{texto}</text>')
    return fundo, pers, "".join(ex)


def _conteudo_balao(tipo, x, y):
    if tipo == "celular":
        return celular(x, y, 0, 1.6)
    if tipo == "relogio":
        return relogio(x, y + 10, 55)
    if tipo == "notificacoes":
        return notificacoes(x - 160, y + 30, 2, 0.95)
    return marcas("interrogacao", x - 40, y + 40, 0.8)


# ---------------------------------------------------------------- renderização SVG → PNG (Chromium headless)
class Renderizador:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        try:
            self._b = self._pw.chromium.launch()
        except Exception:
            self._b = self._pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        self._pg = self._b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2.0)

    def png(self, conteudo_svg: str, saida: Path, transparente=False):
        fundo = "transparent" if transparente else "#fff"
        self._pg.set_content(f'<html><body style="margin:0;background:{fundo}">{conteudo_svg}</body></html>')
        self._pg.locator("svg").screenshot(path=str(saida), omit_background=transparente)
        return saida

    def fechar(self):
        self._b.close()
        self._pw.stop()


def renderizar_camadas(pasta: Path, nome: str, camadas: tuple, r: Renderizador | None = None) -> list:
    """Salva fundo.png (opaco), personagem.png e extras.png (transparentes) em 2400×1350."""
    proprio = r is None
    r = r or Renderizador()
    pasta.mkdir(parents=True, exist_ok=True)
    out = []
    for sufixo, conteudo, transp in zip(("fundo", "personagem", "extras"), camadas, (False, True, True)):
        p = pasta / f"{nome}_{sufixo}.png"
        if conteudo:
            r.png(svg(conteudo), p, transp)
            out.append(p)
        else:
            out.append(None)
    if proprio:
        r.fechar()
    return out
