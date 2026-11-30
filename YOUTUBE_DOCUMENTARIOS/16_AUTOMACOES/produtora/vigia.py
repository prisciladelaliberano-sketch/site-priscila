"""Vigia de narrações: detecta áudio novo em 04_NARRACOES/EPxx_*/ e inicia o processamento.

Por padrão: marca 'Narração recebida' e transcreve (tarefa moderada). A montagem completa (pesada)
só roda automaticamente se `painel.renderizar_automaticamente` = true em config.json ou com --renderizar.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time

from . import episodios
from .config import AUTOMACOES, cfg, log

ESTADO = AUTOMACOES / "estado" / "vigia.json"


def _carregar():
    if ESTADO.exists():
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    return {}


def _salvar(d):
    ESTADO.parent.mkdir(exist_ok=True)
    ESTADO.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _cli(*args):
    return subprocess.run([sys.executable, str(AUTOMACOES / "produtora.py"), *args], cwd=str(AUTOMACOES))


def verificar_uma_vez(renderizar=None, executar=True) -> list:
    renderizar = cfg()["painel"]["renderizar_automaticamente"] if renderizar is None else renderizar
    est = _carregar()
    eventos = []
    for ep in episodios.carregar():
        n = episodios.narracao(ep)
        if not n:
            continue
        assinatura = {"arquivo": n.name, "tamanho": n.stat().st_size, "mtime": round(n.stat().st_mtime, 1)}
        reg = est.get(ep["id"], {})
        if reg.get("processado") == assinatura:
            continue
        if reg.get("visto") != assinatura:  # espera o arquivo parar de crescer (cópia em andamento)
            est[ep["id"]] = dict(reg, visto=assinatura)
            continue
        log(f"🎙  Nova narração em {ep['id']}: {n.name}")
        episodios.avancar_status(ep["id"], "Narração recebida", n.name)
        eventos.append((ep["id"], n.name))
        if executar and cfg()["painel"]["transcrever_automaticamente"]:
            log(f"   Transcrevendo {ep['id']} (Whisper local)…")
            _cli("transcrever", ep["id"])
        if executar and renderizar:
            log(f"   Montando {ep['id']} (tarefa pesada)…")
            _cli("montar", ep["id"])
        est[ep["id"]] = {"visto": assinatura, "processado": assinatura}
    _salvar(est)
    return eventos


def vigiar(renderizar=False, uma_vez=False):
    intervalo = cfg()["painel"]["intervalo_vigia_s"]
    log(f"Vigiando 04_NARRACOES a cada {intervalo}s (Ctrl+C para parar). Montagem automática: "
        f"{'SIM' if renderizar or cfg()['painel']['renderizar_automaticamente'] else 'não (use o painel ou montar EP)'}")
    while True:
        verificar_uma_vez(renderizar or None)
        if uma_vez:
            verificar_uma_vez(renderizar or None)
            return
        time.sleep(intervalo)
