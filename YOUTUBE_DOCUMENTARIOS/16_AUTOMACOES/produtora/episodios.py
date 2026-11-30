"""Registro de episódios, status e localização de arquivos por episódio/data."""
from __future__ import annotations

import json
from pathlib import Path

from .config import PASTAS, agora

ESTADOS = [
    "Não iniciado",
    "Em pesquisa",
    "Roteiro pronto",
    "Aguardando gravação",
    "Narração recebida",
    "Em edição",
    "Aguardando revisão",
    "Aprovado",
    "Publicado",
]

ARQ_EPISODIOS = PASTAS["planejamento"] / "episodios.json"
ARQ_STATUS = PASTAS["planejamento"] / "status.json"
EXT_AUDIO = (".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg", ".opus", ".wma")


def carregar() -> list:
    return json.loads(ARQ_EPISODIOS.read_text(encoding="utf-8"))["documentarios"]


def plano() -> dict:
    return json.loads(ARQ_EPISODIOS.read_text(encoding="utf-8"))


def obter(ep_id: str) -> dict:
    ep_id = ep_id.upper()
    for e in carregar():
        if e["id"] == ep_id:
            return e
    raise SystemExit(f"Episódio {ep_id} não existe em {ARQ_EPISODIOS}")


def pasta_nome(ep: dict) -> str:
    return f"{ep['id']}_{ep['slug']}"


def pasta(ep: dict | str, etapa: str, criar: bool = True) -> Path:
    if isinstance(ep, str):
        ep = obter(ep)
    p = PASTAS[etapa] / pasta_nome(ep)
    if criar:
        p.mkdir(parents=True, exist_ok=True)
    return p


def criar_pastas(ep: dict):
    for etapa in ("pesquisa", "roteiros", "narracoes", "midias", "animacoes", "edicao", "finalizados",
                  "shorts", "thumbnails", "legendas", "seo", "publicacoes", "relatorios"):
        pasta(ep, etapa)


# ---------------------------------------------------------------- status
def _status_todos() -> dict:
    if ARQ_STATUS.exists():
        return json.loads(ARQ_STATUS.read_text(encoding="utf-8"))
    return {}


def status(ep_id: str) -> dict:
    return _status_todos().get(ep_id.upper(), {"status": "Não iniciado", "historico": [], "aprovacoes": {}})


def definir_status(ep_id: str, novo: str, nota: str = ""):
    if novo not in ESTADOS:
        raise ValueError(f"Status inválido: {novo}. Use: {', '.join(ESTADOS)}")
    todos = _status_todos()
    s = todos.get(ep_id, {"status": "Não iniciado", "historico": [], "aprovacoes": {}})
    if s.get("status") != novo:
        s["historico"].append({"de": s.get("status"), "para": novo, "quando": agora(), "nota": nota})
    s["status"] = novo
    todos[ep_id] = s
    ARQ_STATUS.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")


def avancar_status(ep_id: str, minimo: str, nota: str = ""):
    """Só avança (nunca regride) o status."""
    atual = status(ep_id)["status"]
    if ESTADOS.index(minimo) > ESTADOS.index(atual):
        definir_status(ep_id, minimo, nota)


def registrar_aprovacao(ep_id: str, chave: str, valor):
    todos = _status_todos()
    s = todos.setdefault(ep_id, {"status": "Não iniciado", "historico": [], "aprovacoes": {}})
    s.setdefault("aprovacoes", {})[chave] = {"valor": valor, "quando": agora()}
    ARQ_STATUS.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- arquivos
def narracao(ep: dict) -> Path | None:
    p = pasta(ep, "narracoes")
    arqs = sorted([a for a in p.iterdir() if a.suffix.lower() in EXT_AUDIO and not a.name.startswith("_")],
                  key=lambda a: a.stat().st_mtime)
    return arqs[-1] if arqs else None


def proxima_versao(pasta_saida: Path, prefixo: str, ext: str = ".mp4") -> int:
    n = 0
    for a in pasta_saida.glob(f"{prefixo}_v*{ext}"):
        try:
            n = max(n, int(a.stem.split("_v")[-1][:3]))
        except ValueError:
            pass
    return n + 1


def ultimo(pasta_saida: Path, padrao: str) -> Path | None:
    arqs = sorted(pasta_saida.glob(padrao), key=lambda a: a.stat().st_mtime)
    return arqs[-1] if arqs else None


def resumo_arquivos(ep: dict) -> dict:
    """Situação de cada etapa (usado pelo painel)."""
    def existe(etapa, padrao):
        p = pasta(ep, etapa, criar=False)
        if not p.exists():
            return []
        return [str(a.relative_to(PASTAS["planejamento"].parent)) for a in sorted(p.glob(padrao))]

    return {
        "pesquisa": existe("pesquisa", "*"),
        "roteiro": existe("roteiros", "*"),
        "narracao": [str(n.relative_to(PASTAS["planejamento"].parent))] if (n := narracao(ep)) else [],
        "transcricao": existe("edicao", "transcricao.json"),
        "midias": existe("midias", "*.*"),
        "edicao": existe("edicao", "timeline.json"),
        "documentario": existe("finalizados", "*.mp4"),
        "shorts": existe("shorts", "*.mp4"),
        "shorts_candidatos": existe("shorts", "candidatos.json"),
        "thumbnails": existe("thumbnails", "*.png"),
        "legendas": existe("legendas", "*.*"),
        "seo": existe("seo", "*.*"),
        "qa": existe("relatorios", "qa_*.md"),
        "publicacao": existe("publicacoes", "*.json"),
    }
