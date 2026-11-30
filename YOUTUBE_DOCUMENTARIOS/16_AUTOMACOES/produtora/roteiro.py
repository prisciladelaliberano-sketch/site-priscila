"""Leitura do roteiro em Markdown estruturado e verificação editorial.

Formato (ver 15_TEMPLATES/roteiro_modelo.md):

    ---
    episodio: EP01
    titulo: ...
    trilha: contemplativo
    ---
    # CAPÍTULO: Nome do capítulo
    ## CENA 01 | Nome da cena
    visual: animacao            (broll | imagem | animacao | vinheta | encerramento)
    animacao: notificacoes
    param.titulo: ...
    texto_tela: ...
    fonte: Autor et al., 2017
    evidencia: E01, E02
    som: notificacao
    trilha: normal              (normal | silencio)
    transicao: fade             (fade | corte | preto | dissolver | deslizar)
    duracao: 8                  (estimativa; a real vem da narração)
    short: sim
    NARRAÇÃO:
    Texto lido pela narradora...
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

PALAVRAS_POR_MINUTO = 145  # narração documental em pt-BR, ritmo calmo

PROIBIDAS = [
    "segredo", "milagre", "milagroso", "garantido", "100%", "nunca mais", "vai mudar sua vida",
    "cientistas descobriram que", "comprovado cientificamente", "chocante", "inacreditável",
    "ninguém te conta", "truque", "hack", "dopamina barata", "vício em dopamina", "detox de dopamina",
]


def normalizar(txt: str) -> str:
    txt = unicodedata.normalize("NFD", txt.lower())
    txt = "".join(c for c in txt if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9%]+", " ", txt).strip()


def tokens(txt: str) -> list:
    return [t for t in normalizar(txt).split() if t]


def ler(caminho: Path) -> dict:
    linhas = Path(caminho).read_text(encoding="utf-8").splitlines()
    meta, cenas, capitulo = {}, [], None
    i = 0
    if linhas and linhas[0].strip() == "---":
        i = 1
        while i < len(linhas) and linhas[i].strip() != "---":
            if ":" in linhas[i]:
                k, v = linhas[i].split(":", 1)
                meta[k.strip()] = v.strip()
            i += 1
        i += 1
    atual, modo_narr = None, False
    for ln in linhas[i:]:
        s = ln.strip()
        if s.startswith("<!--"):
            continue
        m_cap = re.match(r"^#\s+CAP[IÍ]TULO\s*:\s*(.+)$", s, re.I)
        m_cena = re.match(r"^##\s+CENA\s+(\w+)\s*(?:\|\s*(.*))?$", s, re.I)
        if m_cap:
            capitulo = m_cap.group(1).strip()
            atual, modo_narr = None, False
            continue
        if m_cena:
            atual = {"id": m_cena.group(1), "nome": (m_cena.group(2) or "").strip(), "capitulo": capitulo,
                     "narracao": "", "params": {}, "visual": "animacao"}
            if capitulo and not any(c.get("capitulo") == capitulo for c in cenas):
                atual["inicio_capitulo"] = True
            cenas.append(atual)
            modo_narr = False
            continue
        if atual is None:
            continue
        if re.match(r"^NARRA[ÇC][AÃ]O\s*:", s, re.I):
            modo_narr = True
            resto = s.split(":", 1)[1].strip()
            if resto:
                atual["narracao"] += resto + " "
            continue
        if modo_narr:
            if s:
                atual["narracao"] += s + " "
            continue
        m_kv = re.match(r"^-?\s*([\w\.]+)\s*:\s*(.*)$", s)
        if m_kv:
            k, v = m_kv.group(1).lower(), m_kv.group(2).strip()
            if k.startswith("param."):
                atual["params"][k[6:]] = v
            else:
                atual[k] = v
    for c in cenas:
        c["narracao"] = re.sub(r"\s+", " ", c["narracao"]).strip()
        c["visual"] = c.get("visual", "animacao").lower()
        c["transicao"] = c.get("transicao", "").lower() or None
        try:
            c["duracao"] = float(str(c.get("duracao", "0")).replace("s", "").replace(",", ".") or 0)
        except ValueError:
            c["duracao"] = 0.0
        c["n_palavras"] = len(tokens(c["narracao"]))
        c["evidencias"] = [e.strip() for e in c.get("evidencia", "").split(",") if e.strip()]
        c["short"] = c.get("short", "").lower() in ("sim", "s", "yes", "true", "1")
    return {"meta": meta, "cenas": cenas}


def duracao_estimada(rot: dict) -> float:
    total = 0.0
    for c in rot["cenas"]:
        fala = c["n_palavras"] / PALAVRAS_POR_MINUTO * 60
        total += max(fala, c["duracao"] if not c["narracao"] else 0)
    return total


def verificar(rot: dict, evidencias_ids: set | None = None) -> list:
    """Verificação editorial: sensacionalismo, repetições, evidências, estrutura."""
    avisos = []
    texto_total = " ".join(c["narracao"] for c in rot["cenas"])
    baixo = texto_total.lower()
    for p in PROIBIDAS:
        if p in baixo:
            avisos.append(("ALERTA", f"Expressão a evitar (sensacionalismo/promessa): “{p}”"))
    toks = tokens(texto_total)
    vistos = {}
    for i in range(len(toks) - 4):
        g = " ".join(toks[i:i + 5])
        vistos[g] = vistos.get(g, 0) + 1
    rep = [g for g, n in vistos.items() if n >= 3]
    if rep:
        avisos.append(("AVISO", f"Sequências repetidas 3+ vezes: {', '.join(rep[:5])}"))
    for c in rot["cenas"]:
        if c.get("fonte") and not c["evidencias"]:
            avisos.append(("AVISO", f"Cena {c['id']} cita fonte mas não aponta ID da tabela de evidências"))
        if evidencias_ids is not None:
            for e in c["evidencias"]:
                if e not in evidencias_ids:
                    avisos.append(("ERRO", f"Cena {c['id']} aponta evidência inexistente: {e}"))
        if c["visual"] == "broll" and not c.get("busca") and not c.get("midia"):
            avisos.append(("AVISO", f"Cena {c['id']} é b-roll sem termos de busca nem arquivo de mídia"))
        if c["n_palavras"] > 90:
            avisos.append(("AVISO", f"Cena {c['id']} longa ({c['n_palavras']} palavras) — considere dividir"))
    caps = [c for c in rot["cenas"] if c.get("inicio_capitulo")]
    if len(caps) < 3:
        avisos.append(("AVISO", "Menos de 3 capítulos: o YouTube exige ao menos 3 para exibir capítulos"))
    if not rot["cenas"] or "?" not in rot["cenas"][0]["narracao"] + " ".join(c["narracao"] for c in rot["cenas"][:3]):
        avisos.append(("AVISO", "A abertura não apresenta uma pergunta nas primeiras cenas"))
    return avisos
