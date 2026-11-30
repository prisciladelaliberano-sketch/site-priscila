"""Diagnóstico do computador: sistema, recursos, ferramentas e recomendações de configuração."""
from __future__ import annotations

import importlib
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import FONTES, FONTE_ARQ, PASTAS, RAIZ, cfg, hoje, log


def _ram_gb():
    try:
        if sys.platform.startswith("linux"):
            for l in open("/proc/meminfo"):
                if l.startswith("MemTotal"):
                    return int(l.split()[1]) / 1024 / 1024
        if sys.platform == "darwin":
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 1024 ** 3
        if sys.platform == "win32":
            import ctypes

            class M(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong), ("t", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong),
                            ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong),
                            ("av", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]
            m = M()
            m.l = ctypes.sizeof(M)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.t / 1024 ** 3
    except Exception:
        pass
    return None


def _cmd(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def executar():
    linhas, recs, falhas = [], [], 0

    def item(ok, nome, det):
        nonlocal falhas
        falhas += 0 if ok in (True, None) else 1
        icone = "✅" if ok else ("⚠️" if ok is None else "❌")
        linhas.append(f"| {icone} | {nome} | {det} |")
        log(f"{icone} {nome}: {det}")

    item(True, "Sistema operacional", f"{platform.system()} {platform.release()} ({platform.machine()})")
    cpus = os.cpu_count() or 1
    item(True, "Processadores (núcleos lógicos)", str(cpus))
    ram = _ram_gb()
    item(None if ram is None else ram >= 6, "Memória RAM", f"{ram:.1f} GB" if ram else "não detectada")
    livre = shutil.disk_usage(RAIZ).free / 1024 ** 3
    item(livre >= 20 if livre else None, "Espaço livre no disco do projeto", f"{livre:.0f} GB (recomendado ≥ 20 GB; cada episódio usa ~2–6 GB com intermediários)")
    item(sys.version_info >= (3, 9), "Python", sys.version.split()[0] + (" (mínimo 3.9)" if sys.version_info < (3, 9) else ""))
    ff = shutil.which("ffmpeg")
    if ff:
        v = _cmd([ff, "-version"]).splitlines()[0] if _cmd([ff, "-version"]) else "?"
        filtros = _cmd([ff, "-hide_banner", "-filters"])
        enc = _cmd([ff, "-hide_banner", "-encoders"])
        faltam = [f for f in ("xfade", "ass", "loudnorm", "sidechaincompress", "blackdetect", "freezedetect") if f" {f} " not in filtros]
        item(True, "FFmpeg", v)
        item(not faltam, "Filtros FFmpeg necessários", "todos presentes" if not faltam else "faltam: " + ", ".join(faltam))
        item("libx264" in enc, "Codificador H.264 (libx264)", "ok" if "libx264" in enc else "ausente — instale um FFmpeg completo")
    else:
        item(False, "FFmpeg", "NÃO encontrado — rode instalar.bat (Windows) ou instalar.sh (Mac/Linux)")
    for mod, nome, obrig in (("numpy", "numpy", True), ("PIL", "Pillow", True), ("faster_whisper", "faster-whisper (transcrição)", False),
                             ("googleapiclient", "google-api-python-client (publicação)", False),
                             ("google_auth_oauthlib", "google-auth-oauthlib (publicação)", False)):
        try:
            m = importlib.import_module(mod)
            item(True, nome, getattr(m, "__version__", "instalado"))
        except ImportError:
            item(False if obrig else None, nome, "não instalado" + ("" if obrig else " (opcional)"))
    falt = [a for a in set(FONTE_ARQ.values()) if not (FONTES / a).exists()]
    item(not falt, "Fontes da identidade", "ok" if not falt else "faltam: " + ", ".join(falt))
    gpu = _cmd(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]).strip() if shutil.which("nvidia-smi") else ""
    item(None, "GPU NVIDIA", gpu or "não detectada (tudo roda na CPU — normal)")
    cache = Path.home() / ".cache" / "huggingface" / "hub"
    modelos = [p.name for p in cache.glob("models--*whisper*")] if cache.exists() else []
    item(None, "Modelos Whisper em cache", ", ".join(modelos) or "nenhum (baixa ~0,5 GB na 1ª transcrição)")
    for k in ("PEXELS_API_KEY",):
        item(None, f"Variável {k}", "definida" if os.environ.get(k) else "não definida (opcional: b-roll automático)")
    # recomendações
    w = cfg()["whisper"]["modelo"]
    if ram:
        sugerido = "base" if ram < 8 else ("small" if ram < 16 else "medium")
        recs.append(f"Modelo Whisper: config atual '{w}'; sugerido para {ram:.0f} GB de RAM: '{sugerido}' "
                    "(medium é mais preciso e ~2× mais lento).")
    recs.append(f"Processos paralelos de renderização: {max(1, cpus - 1)} (config 'processos_paralelos': 0 = automático).")
    recs.append("Estimativa de tempo (CPU de 4 núcleos): documentário de 13 min ≈ 25–45 min de renderização final; "
                "rascunho (960×540) ≈ 8–15 min; cada Short ≈ 3–5 min. Máquinas mais novas são bem mais rápidas.")
    if livre and livre < 20:
        recs.append("Pouco espaço: apague pastas 07_PROJETOS_DE_EDICAO/EPxx/segmentos* de episódios já publicados.")
    rel = PASTAS["relatorios"] / f"diagnostico_{hoje()}.md"
    rel.write_text("\n".join([f"# Diagnóstico do computador — {hoje()}", "", "| | Item | Resultado |", "|---|---|---|"] + linhas +
                             ["", "## Recomendações", ""] + [f"- {r}" for r in recs]), encoding="utf-8")
    for r in recs:
        log("→ " + r)
    log(f"Relatório: {rel}")
    return falhas == 0
