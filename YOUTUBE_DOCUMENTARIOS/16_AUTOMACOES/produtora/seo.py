"""Títulos, descrição otimizada, capítulos, tags, comentário fixado — com validação dos limites do YouTube."""
from __future__ import annotations

import json

from . import episodios, roteiro
from .config import cfg, log
from .montagem import caminho_roteiro


def _tempo(t):
    t = int(round(t))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def capitulos(ep) -> tuple[list, bool]:
    """Capítulos reais (timeline do render final) ou estimados pelo roteiro."""
    tl = episodios.pasta(ep, "edicao") / "timeline.json"
    if tl.exists():
        return json.loads(tl.read_text(encoding="utf-8"))["capitulos"], True
    if not caminho_roteiro(ep).exists():
        return [], False
    rot = roteiro.ler(caminho_roteiro(ep))
    t, caps = 0.0, []
    for c in rot["cenas"]:
        if c.get("inicio_capitulo"):
            caps.append({"tempo": round(t, 1), "titulo": c["capitulo"]})
        t += max(c["n_palavras"] / roteiro.PALAVRAS_POR_MINUTO * 60, c["duracao"] if not c["narracao"] else 0)
    if caps:
        caps[0]["tempo"] = 0.0
    return caps, False


def referencias_formatadas(ep) -> list:
    arq = episodios.pasta(ep, "pesquisa") / "referencias.json"
    if not arq.exists():
        return []
    refs = json.loads(arq.read_text(encoding="utf-8"))
    out = []
    for r in refs:
        if not r.get("usar_na_descricao", True):
            continue
        aut = r.get("autores", [])
        a = aut[0] if aut else ""
        a = f"{a} et al." if len(aut) > 2 else (" & ".join(aut) if aut else "")
        link = f"https://doi.org/{r['doi']}" if r.get("doi") else r.get("url", "")
        out.append(f"• {a} ({r.get('ano', 's.d.')}). {r.get('titulo', '')}. {r.get('periodico', '')}. {link}".replace(" .", "."))
    return out


def gerar(ep_id: str):
    ep = episodios.obter(ep_id)
    c = cfg()["canal"]
    pasta = episodios.pasta(ep, "seo")
    caps, reais = capitulos(ep)
    refs = referencias_formatadas(ep)
    rot = roteiro.ler(caminho_roteiro(ep)) if caminho_roteiro(ep).exists() else {"meta": {}}
    gancho = rot["meta"].get("descricao") or ep.get("objetivo", "")
    titulo = ep["titulos_opcoes"][0] if ep.get("titulos_opcoes") else ep["titulo_provisorio"]
    linhas = [gancho, "",
              f"{ep['pergunta_central']} Neste documentário da série “{c['serie']}”, investigamos o que os estudos "
              "realmente mostram — e onde a ciência ainda tem dúvidas.", ""]
    if caps:
        linhas.append("CAPÍTULOS")
        linhas += [f"{_tempo(x['tempo'])} {x['titulo']}" for x in caps]
        linhas.append("")
    if refs:
        linhas.append("REFERÊNCIAS CIENTÍFICAS")
        linhas += refs
        linhas.append("")
    linhas += [f"SOBRE A SÉRIE — {c['serie']}: {c['subtitulo_serie']}.", "",
               "TRANSPARÊNCIA: narração humana; roteiro e pesquisa próprios; animações e trilha sonora originais do canal; "
               "imagens de apoio de bancos com licença de uso comercial (registro de origem mantido pelo canal).",
               "Conteúdo de divulgação científica com fins educativos. Não substitui orientação de profissionais de saúde.", "",
               " ".join("#" + t.replace(" ", "") for t in (ep.get("palavras_chave") or [])[:3])]
    descricao = "\n".join(linhas).strip()
    tags = []
    for t in (ep.get("tags") or []) + [c["serie"], c["nome"].title(), "divulgação científica", "ciência"]:
        if t.lower() not in [x.lower() for x in tags] and sum(len(x) + 1 for x in tags) + len(t) < 480:
            tags.append(t)
    fixado = (f"📌 {ep.get('pergunta_comentarios', '')}\n\nTodas as referências estão na descrição. Se encontrar algum erro "
              "ou tiver um estudo que contradiga o que mostramos, comente — atualizamos as fontes do canal.")
    avisos = []
    if len(titulo) > 100:
        avisos.append("Título acima de 100 caracteres (limite do YouTube)")
    for t in ep.get("titulos_opcoes", []):
        if len(t) > 70:
            avisos.append(f"Título longo para celular (>70): {t}")
    if len(descricao) > 5000:
        avisos.append("Descrição acima de 5000 caracteres")
    if caps and (len(caps) < 3 or caps[0]["tempo"] != 0):
        avisos.append("Capítulos precisam começar em 0:00 e ter no mínimo 3 itens")
    for a, b in zip(caps, caps[1:]):
        if b["tempo"] - a["tempo"] < 10:
            avisos.append(f"Capítulo '{a['titulo']}' com menos de 10 s (YouTube ignora capítulos)")
    if not refs:
        avisos.append("Sem referências: rode a pesquisa (02_PESQUISA_CIENTIFICA) antes de publicar")
    if not reais:
        avisos.append("Capítulos ESTIMADOS pelo roteiro — serão recalculados após a montagem final")
    meta = {"titulo": titulo, "descricao": descricao, "tags": tags, "categoria_id": cfg()["youtube"]["categoria_id"],
            "idioma": cfg()["youtube"]["idioma_padrao"], "capitulos": caps, "capitulos_reais": reais,
            "comentario_fixado": fixado, "pergunta_comentarios": ep.get("pergunta_comentarios", ""),
            "conteudo_sintetico_realista": False, "feito_para_criancas": False}
    (pasta / "youtube_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# SEO — {ep['id']}: {ep['titulo_provisorio']}", "", "## 5 opções de título", ""]
    md += [f"{i}. {t}  *({len(t)} caracteres)*" for i, t in enumerate(ep.get("titulos_opcoes", []), 1)]
    md += ["", "## 3 conceitos de thumbnail", ""]
    md += [f"- **{x['conceito']}** — {x['descricao']} Texto: “{x['texto']}”" for x in ep.get("thumbnail_conceitos", [])]
    md += ["", "Arquivos: `10_THUMBNAILS/" + episodios.pasta_nome(ep) + "/`", "", "## Descrição", "", "```", descricao, "```", "",
           "## Palavras-chave", "", ", ".join(ep.get("palavras_chave", [])), "", "## Tags", "", ", ".join(tags),
           f"\n*({sum(len(t) for t in tags) + len(tags)} de 500 caracteres)*", "", "## Comentário fixado", "", fixado, "",
           "## Pergunta para comentários", "", ep.get("pergunta_comentarios", ""), "",
           "## Divulgação de conteúdo sintético", "",
           "Não há conteúdo sintético realista neste episódio (narração humana; animações são gráficas/ilustrativas). "
           "Se for usada imagem ou voz gerada por IA que pareça real, marque 'conteúdo alterado ou sintético' no YouTube Studio.", ""]
    if avisos:
        md += ["## ⚠ Avisos", ""] + [f"- {a}" for a in avisos]
    (pasta / "seo.md").write_text("\n".join(md), encoding="utf-8")
    log(f"✔ SEO gerado em {pasta} ({len(avisos)} avisos)")
    for a in avisos:
        log(f"  ⚠ {a}")
    return meta
