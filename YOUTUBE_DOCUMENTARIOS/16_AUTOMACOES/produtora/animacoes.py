"""Biblioteca de motion graphics programáticos da identidade.

Cada animação é uma classe com `quadro(t) -> PIL.Image (RGBA)` e funciona em 16:9 e 9:16.
Parâmetros vêm do roteiro (linhas `param.nome: valor`). Listas usam " | " como separador.
Nenhuma animação inventa dados: números/rótulos só aparecem se vierem do roteiro.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter

from .graficos import (Camada, Particulas, brilho_suave, compor, ease_in_out, ease_out, ease_out_back,
                       fade_io, fonte, fundo, largura, mix, prog, quebrar, texto)
from .config import rgb


CARTELAS_CLARAS = {"Texto", "Capitulo", "Numero", "Comparacao", "LinhaDoTempo", "Diagrama", "TrocaTarefas", "Barras"}


def _lista(v, padrao=None):
    if v is None or v == "":
        return padrao or []
    return [x.strip() for x in str(v).split("|") if x.strip()]


class Base:
    estilo_fundo = "noite"
    particulas = True

    def __init__(self, w, h, dur, params=None, ss=2, semente=0, texto_tela="", fonte_ref=""):
        self.w, self.h, self.dur, self.ss = w, h, max(0.5, dur), ss
        self.p = params or {}
        self.vertical = h > w
        self.u = min(w, h) / 1080.0
        self.sem = semente
        self.rnd = random.Random(semente)
        self.texto_tela = texto_tela
        self.fonte_ref = fonte_ref
        estilo = self.estilo_fundo
        if type(self).__name__ in CARTELAS_CLARAS:
            from .config import cfg
            if cfg().get("edicao", {}).get("cartelas") == "claro":
                estilo = "creme"
        self.estilo = self.p.get("fundo", estilo)
        self.bg = fundo(self.estilo, w, h, semente % 5)
        self.part = Particulas(w, h, n=int(45 * (w * h) / (1920 * 1080)) + 20, semente=semente,
                               cor="creme" if self.estilo != "creme" else "marrom") if self.particulas else None
        self.cor_txt = "marrom" if self.estilo == "creme" else "creme"
        self.cor_sec = "marrom_medio" if self.estilo == "creme" else "cinza_quente"
        self.preparar()

    def preparar(self):
        pass

    # ----------------------------------------------------------- utilidades
    def fade(self, t):
        return fade_io(t, self.dur, 0.6, 0.6)

    def nova_camada(self):
        return Camada(self.w, self.h, self.ss)

    def txt_layer(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        return img, ImageDraw.Draw(img)

    def rodape_fonte(self, d, t):
        """Crédito científico discreto (canto inferior esquerdo)."""
        if not self.fonte_ref:
            return
        a = 200 * prog(t, 0.8, 0.8) * self.fade(t)
        f = fonte("mono", 22 * self.u)
        x = 70 * self.u if not self.vertical else 60 * self.u
        y = self.h - (60 if not self.vertical else 330) * self.u
        texto(d, (x, y), "FONTE  " + self.fonte_ref.upper(), f, self.cor_sec, a, "ls", tracking=0.06)

    def legenda_tela(self, d, t, y_rel=0.82):
        if not self.texto_tela:
            return
        f = fonte("titulo_regular", (46 if not self.vertical else 58) * self.u)
        linhas = quebrar(self.texto_tela, f, self.w * 0.78)
        a = 255 * ease_out(prog(t, 0.5, 0.8)) * self.fade(t)
        y = self.h * y_rel - (len(linhas) - 1) * f.size * 0.6
        for i, ln in enumerate(linhas):
            texto(d, (self.w / 2, y + i * f.size * 1.25 - 12 * self.u * (1 - prog(t, 0.5, 0.8))), ln, f,
                  self.cor_txt, a, "mm")

    def montar(self, t, cam, txt=None, glow=True):
        camadas = []
        if self.part:
            pc = Camada(self.w, self.h, 1)
            self.part.desenhar(pc, t, self.fade(t))
            camadas.append(pc)
        if cam is not None:
            r = cam.reduzida()
            camadas.append(brilho_suave(r, 10 * self.u, 0.55) if glow else r)
        if txt is not None:
            camadas.append(txt)
        return compor(self.bg, *camadas)

    def quadro(self, t):
        raise NotImplementedError


# ======================================================================= textos
class Texto(Base):
    """Frase em tipografia cinética: palavras surgem em sequência. param.frase, param.destaque, param.kicker"""

    def preparar(self):
        self.frase = self.p.get("frase") or self.texto_tela or ""
        self.texto_tela = ""
        self.dest = [x.lower() for x in _lista(self.p.get("destaque"))]
        self.kicker = self.p.get("kicker", "")
        tam = float(self.p.get("tamanho", 84 if not self.vertical else 92))
        self.f = fonte("titulo", tam * self.u)
        self.fi = fonte("italico", tam * self.u)
        self.linhas = quebrar(self.frase, self.f, self.w * (0.74 if not self.vertical else 0.84))

    def quadro(self, t):
        img, d = self.txt_layer()
        fd = self.fade(t)
        lh = self.f.size * 1.22
        y0 = self.h / 2 - (len(self.linhas) - 1) * lh / 2
        if self.kicker:
            fk = fonte("texto_semi", 24 * self.u)
            texto(d, (self.w / 2, y0 - lh * 1.1), self.kicker.upper(), fk, "bordo_claro", 230 * fd * prog(t, 0.1, 0.6),
                  "mm", tracking=0.28)
        k = 0
        total = sum(len(l.split()) for l in self.linhas)
        passo = min(0.22, (self.dur * 0.45) / max(1, total))
        for i, ln in enumerate(self.linhas):
            palavras = ln.split()
            fx = [self.fi if p.strip(".,;:!?“”\"'").lower() in self.dest else self.f for p in palavras]
            larg_total = sum(largura(p, f) for p, f in zip(palavras, fx)) + largura(" ", self.f) * (len(palavras) - 1)
            x = self.w / 2 - larg_total / 2
            for p in palavras:
                pr = ease_out(prog(t, 0.3 + k * passo, 0.7))
                limpo = p.strip(".,;:!?“”\"'").lower()
                dest = limpo in self.dest
                f = self.fi if dest else self.f
                cor = "bordo_claro" if (dest and self.estilo != "bordo") else ("ouro" if dest else self.cor_txt)
                texto(d, (x, y0 + i * lh + 18 * self.u * (1 - pr)), p, f, cor, 255 * pr * fd, "lm")
                x += largura(p, f) + largura(" ", self.f)
                k += 1
        cam = self.nova_camada()
        lw = self.w * 0.08 * ease_out(prog(t, 0.2, 1.0))
        yl = y0 + (len(self.linhas) - 0.4) * lh + 30 * self.u
        cam.linha([(self.w / 2 - lw, yl), (self.w / 2 + lw, yl)], "bordo_claro", 200 * fd, 2 * self.u)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img, glow=False)


class Capitulo(Base):
    """Cartela de capítulo: número, título, linha que se desenha. param.numero, param.titulo"""
    estilo_fundo = "noite"

    def preparar(self):
        self.num = self.p.get("numero", "")
        self.tit = self.p.get("titulo", self.texto_tela or "")
        self.texto_tela = ""

    def quadro(self, t):
        img, d = self.txt_layer()
        fd = self.fade(t)
        cx, cy = self.w / 2, self.h / 2
        fn = fonte("mono", 30 * self.u)
        from .config import cfg
        rotulo = f"CAPÍTULO {self.num}" if self.num else cfg()["canal"]["serie"].upper()
        texto(d, (cx, cy - 120 * self.u), rotulo, fn, "bordo_claro",
              230 * fd * prog(t, 0.2, 0.6), "mm", tracking=0.4)
        ft = fonte("titulo", (96 if not self.vertical else 88) * self.u)
        linhas = quebrar(self.tit, ft, self.w * 0.8)
        pr = ease_out(prog(t, 0.45, 1.1))
        for i, ln in enumerate(linhas):
            texto(d, (cx, cy + i * ft.size * 1.15 - (len(linhas) - 1) * ft.size * 0.55 + 25 * self.u * (1 - pr)), ln,
                  ft, self.cor_txt, 255 * pr * fd, "mm")
        cam = self.nova_camada()
        lw = self.w * 0.32 * ease_in_out(prog(t, 0.1, 1.4))
        yl = cy + (len(linhas)) * ft.size * 0.6 + 40 * self.u
        cam.linha([(cx - lw, yl), (cx + lw, yl)], "bordo_claro", 220 * fd, 2 * self.u)
        cam.circulo(cx + lw, yl, 6 * self.u, "bordo" if self.estilo == "creme" else "creme", 255 * fd * prog(t, 0.1, 0.3))
        return self.montar(t, cam, img)


class Numero(Base):
    """Número em destaque com contagem. param.valor (ex.: 40), param.unidade, param.rotulo, param.prefixo"""

    def preparar(self):
        self.valor = self.p.get("valor", "0")
        self.unid = self.p.get("unidade", "")
        self.rot = self.p.get("rotulo", "")
        self.pref = self.p.get("prefixo", "")

    def quadro(self, t):
        img, d = self.txt_layer()
        fd = self.fade(t)
        pr = ease_out(prog(t, 0.3, 1.6))
        try:
            v = float(self.valor.replace(",", "."))
            casas = len(self.valor.split(",")[1]) if "," in self.valor else (
                len(self.valor.split(".")[1]) if "." in self.valor else 0)
            atual = f"{v * pr:.{casas}f}".replace(".", ",")
        except ValueError:
            atual = self.valor
        cx, cy = self.w / 2, self.h * (0.45 if not self.vertical else 0.42)
        fnum = fonte("titulo_black", (260 if not self.vertical else 300) * self.u)
        fun = fonte("titulo_regular", 90 * self.u)
        wn = largura(self.pref + atual, fnum)
        wu = largura(self.unid, fun) + (20 * self.u if self.unid else 0)
        x = cx - (wn + wu) / 2
        texto(d, (x, cy), self.pref + atual, fnum, self.cor_txt, 255 * fd, "lm")
        texto(d, (x + wn + 20 * self.u, cy + fnum.size * 0.18), self.unid, fun, "bordo_claro", 255 * fd * pr, "lm")
        fr = fonte("texto_leve", 38 * self.u)
        for i, ln in enumerate(quebrar(self.rot, fr, self.w * 0.7)):
            texto(d, (cx, cy + fnum.size * 0.95 + i * fr.size * 1.35), ln, fr, self.cor_txt,
                  230 * fd * prog(t, 1.0, 0.8), "mm")
        cam = self.nova_camada()
        r = fnum.size * 0.78
        cam.arco(cx, cy, r, -90, -90 + 360 * pr, "bordo_claro", 140 * fd, 3 * self.u)
        cam.circulo(cx, cy, r, None, 40 * fd, contorno="cinza_quente", esp=1 * self.u)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class Citacao(Base):
    """Citação/título de estudo. param.texto, param.autor"""
    estilo_fundo = "creme"
    particulas = False

    def quadro(self, t):
        img, d = self.txt_layer()
        fd = self.fade(t)
        f = fonte("italico", (70 if not self.vertical else 74) * self.u)
        linhas = quebrar("“" + self.p.get("texto", self.texto_tela) + "”", f, self.w * 0.72)
        lh = f.size * 1.3
        y0 = self.h / 2 - len(linhas) * lh / 2
        for i, ln in enumerate(linhas):
            pr = ease_out(prog(t, 0.3 + i * 0.25, 0.9))
            texto(d, (self.w / 2, y0 + i * lh + 14 * self.u * (1 - pr)), ln, f, "marrom", 255 * pr * fd, "mm")
        fa = fonte("texto_semi", 26 * self.u)
        texto(d, (self.w / 2, y0 + len(linhas) * lh + 40 * self.u), self.p.get("autor", "").upper(), fa, "bordo",
              230 * fd * prog(t, 1.2, 0.6), "mm", tracking=0.22)
        self.texto_tela = ""
        self.rodape_fonte(d, t)
        return self.montar(t, None, img)


class Pergunta(Base):
    """Pergunta final / convite à reflexão. param.pergunta, param.kicker"""
    estilo_fundo = "bordo"

    def quadro(self, t):
        img, d = self.txt_layer()
        fd = self.fade(t)
        fk = fonte("texto_semi", 26 * self.u)
        texto(d, (self.w / 2, self.h * 0.36), self.p.get("kicker", "PARA PENSAR").upper(), fk, "creme_escuro",
              220 * fd * prog(t, 0.1, 0.5), "mm", tracking=0.35)
        f = fonte("titulo", (78 if not self.vertical else 84) * self.u)
        linhas = quebrar(self.p.get("pergunta", self.texto_tela), f, self.w * 0.76)
        for i, ln in enumerate(linhas):
            pr = ease_out(prog(t, 0.35 + i * 0.2, 0.9))
            texto(d, (self.w / 2, self.h * 0.47 + i * f.size * 1.2 + 16 * self.u * (1 - pr)), ln, f, "creme",
                  255 * pr * fd, "mm")
        self.texto_tela = ""
        return self.montar(t, None, img)


# ======================================================================= ciência
class RedeNeural(Base):
    """Rede de neurônios com impulsos percorrendo as conexões. param.rotulo, param.densidade"""

    def preparar(self):
        n = int(float(self.p.get("densidade", 34)) * (1.0 if not self.vertical else 1.1))
        self.nos = []
        for _ in range(n):
            self.nos.append([self.rnd.uniform(0.06, 0.94) * self.w, self.rnd.uniform(0.1, 0.9) * self.h,
                             self.rnd.uniform(0, 6.28), self.rnd.uniform(0.6, 1.4)])
        lim = (self.w * self.h / n) ** 0.5 * 1.55
        self.arestas = []
        for i, a in enumerate(self.nos):
            for j in range(i + 1, n):
                b = self.nos[j]
                if math.hypot(a[0] - b[0], a[1] - b[1]) < lim:
                    self.arestas.append((i, j, self.rnd.uniform(0, 5), self.rnd.uniform(1.2, 2.6)))

    def pos(self, n, t):
        return (n[0] + math.sin(t * 0.25 * n[3] + n[2]) * 14 * self.u, n[1] + math.cos(t * 0.21 * n[3] + n[2]) * 12 * self.u)

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        rev = ease_out(prog(t, 0, 1.6))
        P = [self.pos(n, t) for n in self.nos]
        for i, j, fase, vel in self.arestas:
            cam.linha([P[i], P[j]], "cinza_quente", 55 * fd * rev, 1.2 * self.u)
            ciclo = ((t + fase) / vel) % 3.0
            if ciclo < 1:
                x = P[i][0] + (P[j][0] - P[i][0]) * ciclo
                y = P[i][1] + (P[j][1] - P[i][1]) * ciclo
                cam.circulo(x, y, 3.2 * self.u, "creme", 230 * fd * rev)
        for k, (x, y) in enumerate(P):
            pulso = 0.5 + 0.5 * math.sin(t * 2 + self.nos[k][2])
            cam.circulo(x, y, (5 + 3 * pulso) * self.u, "bordo_claro", 200 * fd * rev)
            cam.circulo(x, y, 2.4 * self.u, "creme", 240 * fd * rev)
        img, d = self.txt_layer()
        if self.p.get("rotulo"):
            fk = fonte("texto_semi", 28 * self.u)
            texto(d, (self.w / 2, self.h * 0.12), self.p["rotulo"].upper(), fk, self.cor_txt, 220 * fd, "mm",
                  tracking=0.3)
        self.legenda_tela(d, t)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class Foco(Base):
    """Atenção seletiva: campo de estímulos; um feixe de foco ilumina poucos. param.rotulo"""

    def preparar(self):
        n = 140 if not self.vertical else 120
        self.pts = [(self.rnd.uniform(0.04, 0.96) * self.w, self.rnd.uniform(0.08, 0.92) * self.h,
                     self.rnd.uniform(2.5, 6) * self.u, self.rnd.uniform(0, 6.28)) for _ in range(n)]

    def alvo(self, t):
        k = ease_in_out((math.sin(t * 0.35) + 1) / 2)
        return (self.w * (0.32 + 0.36 * k), self.h * (0.45 + 0.1 * math.sin(t * 0.5)))

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        ax, ay = self.alvo(t)
        R = 210 * self.u * ease_out(prog(t, 0.4, 1.2))
        cam.circulo(ax, ay, R * 1.05, "creme", 18 * fd)
        for x, y, r, f in self.pts:
            x2 = x + math.sin(t * 0.5 + f) * 6 * self.u
            dist = math.hypot(x2 - ax, y - ay)
            dentro = dist < R
            if dentro:
                cam.circulo(x2, y, r * 1.5, "creme", 245 * fd)
            else:
                cam.circulo(x2, y, r, "cinza_quente", 65 * fd)
        cam.circulo(ax, ay, R, None, 190 * fd, contorno="bordo_claro", esp=2.5 * self.u)
        img, d = self.txt_layer()
        if self.p.get("rotulo"):
            fk = fonte("texto_semi", 26 * self.u)
            texto(d, (ax, ay - R - 30 * self.u), self.p["rotulo"].upper(), fk, "creme", 220 * fd, "mm", tracking=0.3)
        self.legenda_tela(d, t)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class Notificacoes(Base):
    """Celular estilizado recebendo alertas genéricos (sem marcas). param.itens (lista), param.contador"""

    def preparar(self):
        self.itens = _lista(self.p.get("itens"), ["Nova mensagem", "Alguém curtiu sua foto", "Lembrete",
                                                  "Notícia urgente", "3 novos e-mails", "Oferta por tempo limitado"])

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        cx = self.w * (0.5 if self.vertical else 0.5)
        cy = self.h * (0.5 if not self.vertical else 0.46)
        ph, pw = (680 if not self.vertical else 980) * self.u, (340 if not self.vertical else 490) * self.u
        x0, y0 = cx - pw / 2, cy - ph / 2
        cam.retangulo(x0, y0, x0 + pw, y0 + ph, "marrom_noite", 235 * fd, raio=44 * self.u)
        cam.retangulo(x0, y0, x0 + pw, y0 + ph, None, 160 * fd, raio=44 * self.u, contorno="cinza_quente",
                      esp=2.5 * self.u)
        cam.retangulo(cx - 50 * self.u, y0 + 18 * self.u, cx + 50 * self.u, y0 + 30 * self.u, "marrom_medio", 200 * fd,
                      raio=6 * self.u)
        intervalo = max(0.55, (self.dur - 1.5) / (len(self.itens) + 0.5))
        fa = fonte("texto_semi", 21 * self.u * (1.25 if self.vertical else 1))
        fb = fonte("texto_leve", 17 * self.u * (1.25 if self.vertical else 1))
        ativos = [i for i in range(len(self.itens)) if t > 0.7 + i * intervalo]
        hcard, gap = 84 * self.u * (1.25 if self.vertical else 1), 14 * self.u
        for pos, i in enumerate(reversed(ativos[-6:])):
            ti = t - (0.7 + i * intervalo)
            pr = ease_out_back(min(1, ti / 0.45))
            yc = y0 + 70 * self.u + pos * (hcard + gap)
            if yc + hcard > y0 + ph - 20 * self.u:
                continue
            esc = 0.9 + 0.1 * pr
            xa, xb = cx - (pw * 0.43) * esc, cx + (pw * 0.43) * esc
            cam.retangulo(xa, yc, xb, yc + hcard, "creme", 235 * fd * min(1, ti / 0.3), raio=16 * self.u)
            cam.circulo(xa + 34 * self.u, yc + hcard / 2, 16 * self.u, "bordo", 255 * fd * min(1, ti / 0.3))
            texto(d, (xa + 62 * self.u, yc + hcard * 0.38), self.itens[i], fa, "marrom", 255 * fd * min(1, ti / 0.3), "lm")
            texto(d, (xa + 62 * self.u, yc + hcard * 0.7), "agora", fb, "marrom_medio", 220 * fd * min(1, ti / 0.3), "lm")
            if ti < 0.6:  # anel de impacto
                cam.circulo(xb - 10 * self.u, yc + 10 * self.u, (10 + ti * 60) * self.u, None,
                            220 * (1 - ti / 0.6) * fd, contorno="bordo_claro", esp=2 * self.u)
        if self.p.get("contador", "sim") == "sim" and ativos:
            fc = fonte("titulo_black", 54 * self.u)
            bx, by = x0 + pw - 6 * self.u, y0 + 4 * self.u
            cam.circulo(bx, by, 40 * self.u, "bordo", 255 * fd)
            texto(d, (bx, by + 2 * self.u), str(len(ativos)), fc, "creme", 255 * fd, "mm")
        self.legenda_tela(d, t, 0.9 if not self.vertical else 0.86)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class TrocaTarefas(Base):
    """Custo da troca de tarefa: blocos A/B, cursor saltando e 'resíduo' entre eles. param.tarefas (A | B | C)"""

    def preparar(self):
        self.tar = _lista(self.p.get("tarefas"), ["Relatório", "Mensagens", "E-mail"])

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        n = len(self.tar)
        larg = self.w * (0.8 if not self.vertical else 0.86)
        xs = [self.w / 2 - larg / 2 + larg * (i + 0.5) / n for i in range(n)]
        y = self.h * (0.42 if not self.vertical else 0.38)
        bw, bh = larg / n * 0.72, 150 * self.u
        ciclo = 1.6
        ativo = int(t / ciclo) % n
        fase = (t % ciclo) / ciclo
        ft = fonte("texto_semi", 30 * self.u)
        for i, x in enumerate(xs):
            on = i == ativo
            cam.retangulo(x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2, "bordo" if on else "marrom_medio",
                          (230 if on else 120) * fd, raio=14 * self.u)
            texto(d, (x, y), self.tar[i], ft, "creme", (255 if on else 150) * fd, "mm")
        # cursor saltando
        dest = (ativo + 1) % n
        if fase > 0.75:
            k = ease_in_out((fase - 0.75) / 0.25)
            px = xs[ativo] + (xs[dest] - xs[ativo]) * k
            py = y - bh / 2 - 40 * self.u - math.sin(k * math.pi) * 80 * self.u
        else:
            px, py = xs[ativo], y - bh / 2 - 40 * self.u
        cam.circulo(px, py, 12 * self.u, self.cor_txt, 255 * fd)
        # linha do tempo com lacunas de troca (esquema ilustrativo)
        yt = self.h * (0.68 if not self.vertical else 0.62)
        x0 = self.w / 2 - larg / 2
        cam.linha([(x0, yt), (x0 + larg, yt)], "cinza_quente", 90 * fd, 2 * self.u)
        pr = prog(t, 0.3, self.dur - 0.8)
        segs = 12
        for k in range(segs):
            a = k / segs
            if a > pr:
                break
            b = min(pr, a + 1 / segs * 0.7)
            cam.linha([(x0 + larg * a, yt), (x0 + larg * b, yt)], "bordo_claro", 230 * fd, 10 * self.u)
        fl = fonte("mono", 22 * self.u)
        texto(d, (x0, yt + 40 * self.u), "TRABALHO EFETIVO", fl, "bordo_claro", 200 * fd, "lm", tracking=0.15)
        texto(d, (x0 + larg, yt + 40 * self.u), "LACUNAS = CUSTO DA TROCA", fl, self.cor_sec, 200 * fd, "rm", tracking=0.15)
        texto(d, (self.w / 2, yt + 90 * self.u), "esquema ilustrativo", fonte("italico", 22 * self.u), self.cor_sec,
              150 * fd, "mm")
        self.legenda_tela(d, t, 0.88)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class LinhaDoTempo(Base):
    """Linha do tempo. param.eventos: 2017 — Texto | 2022 — Texto"""

    def preparar(self):
        self.ev = []
        for e in _lista(self.p.get("eventos")):
            a, _, b = e.partition("—") if "—" in e else e.partition("-")
            self.ev.append((a.strip(), b.strip()))

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        n = max(1, len(self.ev))
        fa = fonte("titulo", 58 * self.u)
        fb = fonte("texto", 28 * self.u)
        passo = (self.dur - 1.5) / n
        if not self.vertical:
            y = self.h * 0.5
            x0, x1 = self.w * 0.1, self.w * 0.9
            cam.linha([(x0, y), (x0 + (x1 - x0) * ease_in_out(prog(t, 0.2, 1.2)), y)], "cinza_quente", 140 * fd, 2 * self.u)
            for i, (ano, txt) in enumerate(self.ev):
                x = x0 + (x1 - x0) * (i + 0.5) / n
                pr = ease_out(prog(t, 0.8 + i * passo, 0.7))
                cam.circulo(x, y, 11 * self.u * pr, "bordo_claro", 255 * fd)
                cima = i % 2 == 0
                texto(d, (x, y + (-70 if cima else 80) * self.u), ano, fa, self.cor_txt, 255 * pr * fd, "mm")
                ls = quebrar(txt, fb, (x1 - x0) / n * 0.92)
                for k, ln in enumerate(ls):
                    if cima:
                        yy = y - 140 * self.u - (len(ls) - 1 - k) * 36 * self.u
                    else:
                        yy = y + 150 * self.u + k * 36 * self.u
                    texto(d, (x, yy), ln, fb, self.cor_txt, 230 * pr * fd, "mm")
        else:
            x = self.w * 0.16
            y0, y1 = self.h * 0.2, self.h * 0.78
            cam.linha([(x, y0), (x, y0 + (y1 - y0) * ease_in_out(prog(t, 0.2, 1.2)))], "cinza_quente", 140 * fd, 2 * self.u)
            for i, (ano, txt) in enumerate(self.ev):
                y = y0 + (y1 - y0) * (i + 0.5) / n
                pr = ease_out(prog(t, 0.8 + i * passo, 0.7))
                cam.circulo(x, y, 12 * self.u * pr, "bordo_claro", 255 * fd)
                texto(d, (x + 50 * self.u, y - 30 * self.u), ano, fa, self.cor_txt, 255 * pr * fd, "lm")
                for k, ln in enumerate(quebrar(txt, fb, self.w * 0.68)):
                    texto(d, (x + 50 * self.u, y + 25 * self.u + k * 36 * self.u), ln, fb, self.cor_txt, 230 * pr * fd, "lm")
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class Diagrama(Base):
    """Fluxo de etapas com setas; layout linear ou ciclo. param.etapas: A | B | C, param.layout: ciclo"""

    def preparar(self):
        self.et = _lista(self.p.get("etapas"), ["Gatilho", "Ação", "Recompensa"])
        self.ciclo = self.p.get("layout", "linear") == "ciclo"

    def posicoes(self):
        n = len(self.et)
        if self.ciclo:
            R = min(self.w, self.h) * 0.3
            cx, cy = self.w / 2, self.h * 0.5
            return [(cx + R * math.cos(-math.pi / 2 + 2 * math.pi * i / n), cy + R * math.sin(-math.pi / 2 + 2 * math.pi * i / n))
                    for i in range(n)]
        if self.vertical:
            return [(self.w / 2, self.h * (0.2 + 0.42 * i / max(1, n - 1))) for i in range(n)]
        return [(self.w * (0.14 + 0.72 * i / max(1, n - 1)), self.h * 0.48) for i in range(n)]

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        P = self.posicoes()
        n = len(P)
        passo = (self.dur - 1.6) / max(1, n)
        ft = fonte("texto_semi", (30 if n <= 4 else 26) * self.u)
        r = (110 if n <= 4 else 92) * self.u
        pares = list(zip(range(n), list(range(1, n)) + ([0] if self.ciclo else [])))
        for i, j in pares:
            if j >= n:
                continue
            pr = ease_in_out(prog(t, 0.6 + i * passo + 0.35, 0.6))
            (xa, ya), (xb, yb) = P[i], P[j]
            ang = math.atan2(yb - ya, xb - xa)
            sa = (xa + math.cos(ang) * (r + 8 * self.u), ya + math.sin(ang) * (r + 8 * self.u))
            sb = (xb - math.cos(ang) * (r + 18 * self.u), yb - math.sin(ang) * (r + 18 * self.u))
            fim = (sa[0] + (sb[0] - sa[0]) * pr, sa[1] + (sb[1] - sa[1]) * pr)
            cam.linha([sa, fim], "cinza_quente", 200 * fd, 2.4 * self.u)
            if pr > 0.95:
                a1, a2 = ang + 2.6, ang - 2.6
                cam.poligono([fim, (fim[0] + math.cos(a1) * 16 * self.u, fim[1] + math.sin(a1) * 16 * self.u),
                              (fim[0] + math.cos(a2) * 16 * self.u, fim[1] + math.sin(a2) * 16 * self.u)], "cinza_quente",
                             200 * fd)
        for i, (x, y) in enumerate(P):
            pr = ease_out_back(prog(t, 0.4 + i * passo, 0.6))
            cam.circulo(x, y, r * pr, "bordo" if i == n - 1 and not self.ciclo else "marrom_medio", 230 * fd)
            cam.circulo(x, y, r * pr, None, 200 * fd, contorno="bordo_claro", esp=2 * self.u)
            for k, ln in enumerate(quebrar(self.et[i], ft, r * 1.7)):
                ls = quebrar(self.et[i], ft, r * 1.7)
                texto(d, (x, y + (k - (len(ls) - 1) / 2) * ft.size * 1.2), ln, ft, "creme", 255 * fd * min(1, pr), "mm")
        if self.p.get("titulo"):
            fk = fonte("texto_semi", 28 * self.u)
            texto(d, (self.w / 2, self.h * 0.13), self.p["titulo"].upper(), fk, self.cor_txt, 220 * fd, "mm", tracking=0.3)
        self.legenda_tela(d, t, 0.86 if not self.vertical else 0.9)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


class Comparacao(Base):
    """Duas colunas: ex. 'Evidência consolidada' x 'Ainda em debate'.
    param.esquerda_titulo, param.esquerda (lista), param.direita_titulo, param.direita (lista)"""

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        cols = [(self.p.get("esquerda_titulo", ""), _lista(self.p.get("esquerda")), "bordo_claro"),
                (self.p.get("direita_titulo", ""), _lista(self.p.get("direita")), "marrom_medio" if self.estilo == "creme" else "cinza_quente")]
        fh = fonte("texto_semi", 30 * self.u)
        fi = fonte("titulo_regular", (46 if not self.vertical else 48) * self.u)
        k = 0
        for c, (tit, itens, cor) in enumerate(cols):
            if self.vertical:
                x, y0, larg = self.w * 0.1, self.h * (0.16 + 0.42 * c), self.w * 0.8
            else:
                x, y0, larg = self.w * (0.1 + 0.43 * c), self.h * 0.3, self.w * 0.36
            pr = ease_out(prog(t, 0.3 + c * 0.4, 0.7))
            texto(d, (x, y0), tit.upper(), fh, cor, 255 * pr * fd, "ls", tracking=0.22)
            cam.linha([(x, y0 + 22 * self.u), (x + larg * pr, y0 + 22 * self.u)], cor, 220 * fd, 2 * self.u)
            y = y0 + 90 * self.u
            for it in itens:
                pi = ease_out(prog(t, 1.0 + k * 0.45, 0.6))
                k += 1
                cam.circulo(x + 8 * self.u, y - 10 * self.u, 6 * self.u, cor, 255 * pi * fd)
                for j, ln in enumerate(quebrar(it, fi, larg - 40 * self.u)):
                    texto(d, (x + 36 * self.u + 14 * self.u * (1 - pi), y + j * fi.size * 1.2), ln, fi, self.cor_txt,
                          255 * pi * fd, "ls")
                y += (len(quebrar(it, fi, larg - 40 * self.u)) * 1.2 + 0.6) * fi.size
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img, glow=False)


class Barras(Base):
    """Gráfico de barras com dados FORNECIDOS no roteiro. param.rotulos, param.valores, param.unidade, param.titulo"""

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        rot = _lista(self.p.get("rotulos"))
        vals = [float(v.replace(",", ".")) for v in _lista(self.p.get("valores"))]
        un = self.p.get("unidade", "")
        if not vals:
            return self.montar(t, cam, img)
        vmax = max(vals) * 1.15
        x0, x1 = self.w * 0.14, self.w * 0.86
        y0, y1 = self.h * 0.25, self.h * 0.75
        n = len(vals)
        bw = (x1 - x0) / n * 0.5
        fv = fonte("titulo", 52 * self.u)
        fr = fonte("texto", 28 * self.u)
        cam.linha([(x0, y1), (x1, y1)], "cinza_quente", 160 * fd, 2 * self.u)
        for i, v in enumerate(vals):
            pr = ease_out(prog(t, 0.5 + i * 0.35, 1.1))
            xc = x0 + (x1 - x0) * (i + 0.5) / n
            hb = (y1 - y0) * v / vmax * pr
            cam.retangulo(xc - bw / 2, y1 - hb, xc + bw / 2, y1, "bordo" if i == n - 1 else "marrom_medio", 240 * fd, raio=4 * self.u)
            txt_v = f"{v * pr:.1f}".rstrip("0").rstrip(".").replace(".", ",") + un
            texto(d, (xc, y1 - hb - 36 * self.u), txt_v, fv, self.cor_txt, 255 * fd * pr, "mm")
            if i < len(rot):
                texto(d, (xc, y1 + 40 * self.u), rot[i], fr, self.cor_txt, 230 * fd, "mm")
        if self.p.get("titulo"):
            texto(d, (self.w / 2, self.h * 0.13), self.p["titulo"].upper(), fonte("texto_semi", 28 * self.u),
                  self.cor_txt, 220 * fd, "mm", tracking=0.3)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img, glow=False)


class Atmosfera(Base):
    """Plano contemplativo: luz difusa, partículas, palavra-chave opcional. Também é o substituto de mídia ausente."""

    def preparar(self):
        self.palavra = self.p.get("palavra", "")
        self.part = Particulas(self.w, self.h, n=110, semente=self.sem + 3)

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        for i in range(3):
            x = self.w * (0.3 + 0.4 * math.sin(t * 0.07 + i * 2.1) * 0.5 + 0.2 * i)
            y = self.h * (0.4 + 0.15 * math.cos(t * 0.05 + i))
            cam.circulo(x, y, (220 + 60 * i) * self.u, "bordo" if i != 1 else "ouro", 22 * fd)
        img, d = self.txt_layer()
        if self.palavra:
            f = fonte("italico", 120 * self.u)
            texto(d, (self.w / 2, self.h / 2), self.palavra, f, self.cor_txt, 230 * fd * prog(t, 0.6, 1.2), "mm")
        self.legenda_tela(d, t)
        self.rodape_fonte(d, t)
        borrao = cam.reduzida().filter(ImageFilter.GaussianBlur(60 * self.u))
        pc = Camada(self.w, self.h, 1)
        self.part.desenhar(pc, t, fd)
        return compor(self.bg, borrao, pc, img)


class Ondas(Base):
    """Ondas de atividade (sinal oscilando, ritmo/alerta). param.rotulo"""

    def quadro(self, t):
        fd = self.fade(t)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        for k in range(4):
            pts = []
            amp = (40 + 22 * k) * self.u
            for i in range(0, 121):
                x = self.w * i / 120
                env = math.sin(math.pi * i / 120)
                y = self.h * (0.5 + (k - 1.5) * 0.06) + math.sin(i * 0.17 + t * (1.2 + 0.3 * k) + k) * amp * env
                pts.append((x, y))
            cam.linha(pts, "bordo_claro" if k == 1 else "cinza_quente", (210 if k == 1 else 90) * fd, (3 if k == 1 else 1.5) * self.u)
        if self.p.get("rotulo"):
            texto(d, (self.w / 2, self.h * 0.15), self.p["rotulo"].upper(), fonte("texto_semi", 28 * self.u), self.cor_txt,
                  220 * fd, "mm", tracking=0.3)
        self.legenda_tela(d, t)
        self.rodape_fonte(d, t)
        return self.montar(t, cam, img)


# ======================================================================= marca
class Vinheta(Base):
    """Abertura do canal (~5 s): linha de luz, monograma, nome do canal e série."""
    estilo_fundo = "noite"

    def quadro(self, t):
        from .config import cfg
        c = cfg()["canal"]
        fd = fade_io(t, self.dur, 0.3, 0.7)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        cx, cy = self.w / 2, self.h / 2
        pr = ease_in_out(prog(t, 0.1, 1.5))
        lw = self.w * 0.36 * pr
        cam.linha([(cx - lw, cy + 70 * self.u), (cx + lw, cy + 70 * self.u)], "bordo_claro", 230 * fd, 2 * self.u)
        r = 64 * self.u
        cam.arco(cx, cy - 120 * self.u, r, -90, -90 + 360 * ease_in_out(prog(t, 0.3, 1.4)), "creme", 240 * fd, 3 * self.u)
        cam.circulo(cx, cy - 120 * self.u, 9 * self.u * ease_out_back(prog(t, 1.4, 0.5)), "bordo_claro", 255 * fd)
        fn = fonte("titulo", (88 if not self.vertical else 80) * self.u)
        texto(d, (cx, cy + 10 * self.u), c["nome"], fn, "creme", 255 * fd * ease_out(prog(t, 1.0, 1.0)), "mm",
              tracking=0.12 * ease_out(prog(t, 1.0, 1.6)) + 0.04)
        fs = fonte("texto_leve", 26 * self.u)
        texto(d, (cx, cy + 120 * self.u), c["slogan"].upper(), fs, "cinza_quente", 230 * fd * prog(t, 1.8, 0.8), "mm",
              tracking=0.35)
        return self.montar(t, cam, img)


class Encerramento(Base):
    """Encerramento (~12 s) com áreas livres para os elementos de tela final do YouTube (5–20 s)."""

    def quadro(self, t):
        from .config import cfg
        c = cfg()["canal"]
        fd = fade_io(t, self.dur, 0.6, 1.0)
        cam = self.nova_camada()
        img, d = self.txt_layer()
        # áreas reservadas p/ tela final (2 vídeos + inscrever-se) — apenas guias sutis
        if not self.vertical:
            for (x0, y0) in [(self.w * 0.08, self.h * 0.34), (self.w * 0.56, self.h * 0.34)]:
                cam.retangulo(x0, y0, x0 + self.w * 0.36, y0 + self.w * 0.36 * 9 / 16, None, 70 * fd, raio=6 * self.u,
                              contorno="cinza_quente", esp=1.5 * self.u)
        fk = fonte("texto_semi", 26 * self.u)
        texto(d, (self.w / 2, self.h * 0.14), c["serie"].upper(), fk, "bordo_claro", 230 * fd, "mm", tracking=0.3)
        ft = fonte("titulo", 64 * self.u)
        texto(d, (self.w / 2, self.h * 0.23), self.p.get("titulo", "Continue a investigação"), ft, "creme", 255 * fd, "mm")
        fs = fonte("texto_leve", 26 * self.u)
        texto(d, (self.w / 2, self.h * 0.9), f"{c['nome']}  ·  {c['slogan']}".upper(), fs, "cinza_quente", 200 * fd, "mm",
              tracking=0.25)
        return self.montar(t, cam, img)


CATALOGO = {
    "texto": Texto, "capitulo": Capitulo, "numero": Numero, "citacao": Citacao, "pergunta": Pergunta,
    "rede_neural": RedeNeural, "foco": Foco, "notificacoes": Notificacoes, "troca_tarefas": TrocaTarefas,
    "linha_do_tempo": LinhaDoTempo, "diagrama": Diagrama, "comparacao": Comparacao, "barras": Barras,
    "atmosfera": Atmosfera, "ondas": Ondas, "vinheta": Vinheta, "encerramento": Encerramento,
}


def criar(nome, w, h, dur, params=None, ss=2, semente=0, texto_tela="", fonte_ref=""):
    cls = CATALOGO.get(nome)
    if cls is None:
        raise ValueError(f"Animação desconhecida: {nome}. Disponíveis: {', '.join(CATALOGO)}")
    return cls(w, h, dur, params, ss, semente, texto_tela, fonte_ref)
