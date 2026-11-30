"""Storyboard visual (HTML) com quadros reais das animações + verificação editorial do roteiro."""
from __future__ import annotations

import html
from pathlib import Path

from PIL import Image, ImageDraw

from . import episodios, midias, referencias, roteiro
from .config import hoje, log
from .graficos import fonte, quebrar, texto
from .montagem import caminho_roteiro
from .render import quadro_preview

W, H = 640, 360


def _quadro(c, ep, idx):
    v = c["visual"]
    params = dict(c.get("params", {}))
    dur = max(6.0, c["duracao"] or 8)
    if v in ("vinheta", "encerramento"):
        return quadro_preview(v, W, H, params, dur * 0.7, dur, idx)
    if v == "capitulo":
        params.setdefault("titulo", c.get("capitulo") or "")
        return quadro_preview("capitulo", W, H, params, dur * 0.6, dur, idx)
    if v == "texto":
        return quadro_preview("texto", W, H, params, dur * 0.7, dur, idx, c.get("texto_tela", ""), c.get("fonte", ""))
    if v in ("ilustracao", "quadrinhos"):
        from . import render_ilustracao as RI
        from .montagem import CACHE_ILU
        CACHE_ILU.mkdir(parents=True, exist_ok=True)
        return RI.quadro_estatico(params, W, H, CACHE_ILU, quadrinhos=(v == "quadrinhos"))
    if v in ("broll", "imagem"):
        m = midias.resolver(c, episodios.pasta(ep, "midias"))
        if m is not None:
            if midias.eh_video(m):
                from .config import ffmpeg
                tmp = Path(episodios.pasta(ep, "roteiros")) / "storyboard" / f"_tmp_{c['id']}.png"
                ffmpeg(["-ss", "1", "-i", str(m), "-frames:v", "1", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(tmp)])
                im = Image.open(tmp).convert("RGB")
                tmp.unlink(missing_ok=True)
                return im
            im = Image.open(m).convert("RGB")
            r = max(W / im.width, H / im.height)
            im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1))
            return im.crop((0, 0, W, H))
        im = quadro_preview("atmosfera", W, H, {}, 3, 6, idx).convert("RGBA")
        d = ImageDraw.Draw(im)
        texto(d, (W / 2, H * 0.38), "B-ROLL A BUSCAR", fonte("texto_semi", 16), "bordo_claro", 255, "mm", 0.3)
        for k, ln in enumerate(quebrar(c.get("busca", "(sem termos)"), fonte("italico", 26), W * 0.8)):
            texto(d, (W / 2, H * 0.5 + k * 32), ln, fonte("italico", 26), "creme", 255, "mm")
        return im.convert("RGB")
    return quadro_preview(c.get("animacao", "atmosfera"), W, H, params, dur * 0.65, dur, idx, c.get("texto_tela", ""),
                          c.get("fonte", ""))


def gerar(ep_id: str):
    ep = episodios.obter(ep_id)
    rot = roteiro.ler(caminho_roteiro(ep))
    pasta = episodios.pasta(ep, "roteiros") / "storyboard"
    pasta.mkdir(exist_ok=True)
    ev = {e["id"]: e for e in referencias.carregar_evidencias(ep)}
    linhas = []
    t = 0.0
    for i, c in enumerate(rot["cenas"]):
        img = _quadro(c, ep, i * 7 + 1)
        nome = f"cena_{c['id']}.jpg"
        img.save(pasta / nome, quality=86)
        dur = max(c["n_palavras"] / roteiro.PALAVRAS_POR_MINUTO * 60, c["duracao"] if not c["narracao"] else 0)
        cap = f"<div class='cap'>CAPÍTULO · {html.escape(c['capitulo'])}</div>" if c.get("inicio_capitulo") else ""
        det = []
        for rot_k, k in (("Visual", "visual"), ("Animação", "animacao"), ("Cenário", "cenario"), ("Busca de b-roll", "busca"), ("Mídia", "midia"),
                         ("Movimento", "movimento"), ("Texto na tela", "texto_tela"), ("Fonte na tela", "fonte"),
                         ("Efeito sonoro", "som"), ("Trilha", "trilha"), ("Transição", "transicao")):
            if c.get(k):
                det.append(f"<b>{rot_k}:</b> {html.escape(str(c[k]))}")
        for k, v in c.get("params", {}).items():
            det.append(f"<b>{html.escape(k)}:</b> {html.escape(v)}")
        evs = "".join(f"<div class='ev'><b>{e}</b> · {html.escape(ev[e]['grau_seguranca'])} — {html.escape(ev[e]['afirmacao'])}</div>"
                      for e in c["evidencias"] if e in ev)
        linhas.append(f"""{cap}<section class='cena'><img src='storyboard/{nome}' alt='cena {c['id']}'>
<div class='info'><div class='tit'><span>CENA {c['id']}</span> {html.escape(c['nome'])} <em>{int(t // 60)}:{int(t % 60):02d} · ~{dur:.0f}s{' · SHORT' if c['short'] else ''}</em></div>
<p class='narr'>{html.escape(c['narracao']) or '<i>(sem narração)</i>'}</p><div class='det'>{' · '.join(det)}</div>{evs}</div></section>""")
        t += dur
    doc = f"""<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Storyboard {ep['id']}</title><style>
body{{margin:0;background:#1E1715;color:#F6F1E8;font-family:Inter,system-ui,sans-serif}}
header{{padding:40px 6vw 20px;border-bottom:1px solid #5B4A43}} h1{{font-family:'Playfair Display',Georgia,serif;font-size:42px;margin:6px 0}}
.k{{color:#9A4560;letter-spacing:.25em;font-size:12px;font-weight:600}} main{{padding:20px 6vw 80px}}
.cap{{margin:40px 0 10px;color:#B8925A;letter-spacing:.2em;font-size:13px;font-weight:600}}
.cena{{display:grid;grid-template-columns:minmax(220px,420px) 1fr;gap:24px;padding:18px 0;border-bottom:1px solid #352A26}}
.cena img{{width:100%;border-radius:4px;display:block}} .tit span{{color:#9A4560;font-weight:700;margin-right:6px}}
.tit em{{color:#A99C90;font-style:normal;font-size:13px;margin-left:8px}} .narr{{font-family:Georgia,serif;font-size:18px;line-height:1.55;color:#F6F1E8}}
.det{{font-size:13px;color:#C9BEB2;line-height:1.7}} .det b{{color:#E6DCCB}} .ev{{font-size:12px;color:#A99C90;margin-top:6px;border-left:2px solid #6F263D;padding-left:8px}}
@media(max-width:700px){{.cena{{grid-template-columns:1fr}}}}
</style></head><body><header><div class='k'>STORYBOARD · {ep['id']}</div><h1>{html.escape(rot['meta'].get('titulo', ep['titulo_provisorio']))}</h1>
<div style='color:#A99C90'>{len(rot['cenas'])} cenas · duração estimada {t / 60:.1f} min · gerado em {hoje()}</div></header><main>{''.join(linhas)}</main></body></html>"""
    exportar_leitura(ep, rot)
    saida = episodios.pasta(ep, "roteiros") / "storyboard.html"
    saida.write_text(doc, encoding="utf-8")
    log(f"✔ Storyboard: {saida} ({len(rot['cenas'])} cenas, ~{t / 60:.1f} min)")
    return saida


def verificar_roteiro(ep_id: str):
    ep = episodios.obter(ep_id)
    rot = roteiro.ler(caminho_roteiro(ep))
    ev_ids = {e["id"] for e in referencias.carregar_evidencias(ep)} or None
    avisos = roteiro.verificar(rot, ev_ids)
    est = roteiro.duracao_estimada(rot)
    palavras = sum(c["n_palavras"] for c in rot["cenas"])
    md = [f"# Verificação editorial do roteiro — {ep['id']}", "", f"{hoje()} · {len(rot['cenas'])} cenas · {palavras} palavras · "
          f"duração estimada **{est / 60:.1f} min** (meta {ep.get('duracao_estimada_min', '?')} min)", ""]
    md += [f"- **{n}** {m}" for n, m in avisos] or ["- ✅ Nenhum problema encontrado"]
    cen_sem_ev = [c["id"] for c in rot["cenas"] if c.get("fonte") and not c["evidencias"]]
    if cen_sem_ev:
        md.append(f"- Cenas com fonte e sem evidência: {', '.join(cen_sem_ev)}")
    arq = episodios.pasta(ep, "relatorios") / "roteiro_verificacao.md"
    arq.write_text("\n".join(md), encoding="utf-8")
    for n, m in avisos:
        log(f"  {n}: {m}")
    log(f"{'✔' if not any(n == 'ERRO' for n, _ in avisos) else '✖'} Roteiro {ep['id']}: {len(rot['cenas'])} cenas, {palavras} palavras, "
        f"~{est / 60:.1f} min. Relatório: {arq}")
    if not any(n == "ERRO" for n, _ in avisos):
        episodios.avancar_status(ep["id"], "Roteiro pronto", "verificação editorial sem erros")
    return avisos


def exportar_leitura(ep, rot):
    """Texto limpo para gravação (teleprompter): só as narrações, numeradas por cena, em 04_NARRACOES/EPxx/."""
    linhas = [f"# {rot['meta'].get('titulo', ep['titulo_provisorio'])} — TEXTO PARA GRAVAÇÃO", "",
              "Leia em sequência, num único arquivo. Respire entre as cenas (1–2 s). Se errar, pause, repita a frase",
              "e depois corte o trecho errado no Audacity (ver 04_NARRACOES/COMO_GRAVAR.md).", ""]
    cap = None
    for c in rot["cenas"]:
        if not c["narracao"]:
            continue
        if c.get("capitulo") != cap:
            cap = c.get("capitulo")
            linhas += ["", f"## {cap}", ""]
        linhas += [f"[{c['id']}]  {c['narracao']}", ""]
    palavras = sum(x["n_palavras"] for x in rot["cenas"])
    linhas += ["", f"— {palavras} palavras · ~{palavras / roteiro.PALAVRAS_POR_MINUTO:.0f} min em ritmo calmo —"]
    (episodios.pasta(ep, "narracoes") / "TEXTO_PARA_GRAVACAO.md").write_text("\n".join(linhas), encoding="utf-8")
