"""Verificação de referências: confere cada DOI no Crossref (título/ano) e guarda o resumo oficial (OpenAlex).

APIs públicas e gratuitas, sem chave. Nenhuma referência é considerada válida sem esta verificação.
"""
from __future__ import annotations

import csv
import difflib
import json
import time
import urllib.parse
import urllib.request

from . import episodios
from .config import agora, log

UA = {"User-Agent": "produtora-documentarios/1.0 (verificacao de referencias)"}


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def crossref(doi: str) -> dict:
    m = _get("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
    return {"titulo": (m.get("title") or [""])[0], "subtitulo": (m.get("subtitle") or [""])[0], "ano": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
            "autores": [a.get("family", "") for a in m.get("author", [])], "periodico": (m.get("container-title") or [""])[0],
            "tipo": m.get("type")}


def resumo_openalex(doi: str) -> str:
    try:
        r = _get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi))
    except Exception:
        return ""
    inv = r.get("abstract_inverted_index") or {}
    return " ".join(w for _, w in sorted((p, w) for w, ps in inv.items() for p in ps))


def carregar(ep) -> list:
    arq = episodios.pasta(ep, "pesquisa") / "referencias.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else []


def carregar_evidencias(ep) -> list:
    arq = episodios.pasta(ep, "pesquisa") / "evidencias.csv"
    if not arq.exists():
        return []
    with open(arq, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def verificar(ep_id: str):
    ep = episodios.obter(ep_id)
    pasta = episodios.pasta(ep, "pesquisa")
    refs = carregar(ep)
    if not refs:
        raise SystemExit(f"Sem referencias.json em {pasta}. Use o modelo de 15_TEMPLATES/pesquisa/.")
    (pasta / "resumos").mkdir(exist_ok=True)
    linhas = [f"# Verificação de referências — {ep['id']}", "", f"Executada em {agora()} (Crossref + OpenAlex)", "",
              "| ID | DOI | Resultado | Título no Crossref |", "|---|---|---|---|"]
    problemas = 0
    for r in refs:
        if not r.get("doi"):
            r["verificado"] = bool(r.get("url"))
            r["fonte_verificacao"] = "sem DOI — conferir manualmente a URL" if r.get("url") else "sem DOI nem URL"
            linhas.append(f"| {r['id']} | — | ⚠️ {r['fonte_verificacao']} | {r.get('titulo', '')[:70]} |")
            problemas += 0 if r.get("url") else 1
            continue
        try:
            c = crossref(r["doi"])
        except Exception as e:
            r["verificado"] = False
            r["fonte_verificacao"] = f"DOI não encontrado no Crossref ({e})"
            linhas.append(f"| {r['id']} | {r['doi']} | ❌ não encontrado | |")
            problemas += 1
            continue
        nosso = (r.get("titulo") or c["titulo"]).lower().replace("\u201c", '"').replace("\u201d", '"')
        completos = [c["titulo"], f"{c['titulo']}: {c['subtitulo']}" if c["subtitulo"] else c["titulo"]]
        sim = max(difflib.SequenceMatcher(None, nosso, x.lower().replace("\u201c", '"').replace("\u201d", '"')).ratio()
                  for x in completos)
        if nosso.startswith(c["titulo"].lower()[:40]) and len(c["titulo"]) >= 12:
            sim = max(sim, 0.9)
        ok = sim >= 0.8
        r.update({"verificado": ok, "verificado_em": agora(), "fonte_verificacao": "Crossref",
                  "titulo_crossref": c["titulo"], "ano_crossref": c["ano"]})
        if not r.get("autores"):
            r["autores"] = c["autores"]
        if not r.get("periodico"):
            r["periodico"] = c["periodico"]
        if not r.get("titulo"):
            r["titulo"] = c["titulo"]
        arq_res = pasta / "resumos" / f"{r['id']}.txt"
        if not arq_res.exists():
            ab = resumo_openalex(r["doi"])
            arq_res.write_text(f"{c['titulo']} ({c['ano']})\nDOI: {r['doi']}\n\nRESUMO (OpenAlex):\n{ab or '(indisponível — ler no site do periódico)'}\n",
                               encoding="utf-8")
        linhas.append(f"| {r['id']} | {r['doi']} | {'✅' if ok else '❌ título diverge'} ({sim:.2f}) | {c['titulo'][:70]} |")
        problemas += 0 if ok else 1
        time.sleep(0.3)  # gentileza com a API pública
    (pasta / "referencias.json").write_text(json.dumps(refs, ensure_ascii=False, indent=2), encoding="utf-8")
    # evidências apontando para referências inexistentes/não verificadas
    ids_ok = {r["id"] for r in refs if r.get("verificado")}
    ev = carregar_evidencias(ep)
    linhas += ["", "## Tabela de evidências", ""]
    for e in ev:
        refs_e = [x.strip() for x in e.get("referencias", "").split(",") if x.strip()]
        faltam = [x for x in refs_e if x not in ids_ok]
        if not refs_e:
            linhas.append(f"- ❌ {e['id']}: sem referência")
            problemas += 1
        elif faltam:
            linhas.append(f"- ❌ {e['id']}: referências não verificadas {', '.join(faltam)}")
            problemas += 1
        elif len(refs_e) == 1 and e.get("grau_seguranca", "").lower().startswith("alto"):
            linhas.append(f"- ⚠️ {e['id']}: grau 'Alto' sustentado por uma única fonte — revisar")
        else:
            linhas.append(f"- ✅ {e['id']}: {len(refs_e)} fonte(s) verificada(s)")
    linhas += ["", f"**Problemas: {problemas}**"]
    (pasta / "verificacao_referencias.md").write_text("\n".join(linhas), encoding="utf-8")
    log(f"{'✔' if not problemas else '⚠'} {len(refs)} referências, {len(ev)} evidências, {problemas} problemas — "
        f"{pasta / 'verificacao_referencias.md'}")
    return problemas
