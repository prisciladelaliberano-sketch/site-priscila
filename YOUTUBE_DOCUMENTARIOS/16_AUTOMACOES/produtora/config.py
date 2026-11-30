"""Configuração central: caminhos, identidade visual, padrões de exportação e utilitários FFmpeg."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

AUTOMACOES = Path(__file__).resolve().parents[1]
RAIZ = AUTOMACOES.parent  # YOUTUBE_DOCUMENTARIOS

PASTAS = {
    "identidade": RAIZ / "00_IDENTIDADE_VISUAL",
    "planejamento": RAIZ / "01_PLANEJAMENTO_EDITORIAL",
    "pesquisa": RAIZ / "02_PESQUISA_CIENTIFICA",
    "roteiros": RAIZ / "03_ROTEIROS",
    "narracoes": RAIZ / "04_NARRACOES",
    "midias": RAIZ / "05_MIDIAS",
    "animacoes": RAIZ / "06_ANIMACOES",
    "edicao": RAIZ / "07_PROJETOS_DE_EDICAO",
    "finalizados": RAIZ / "08_DOCUMENTARIOS_FINALIZADOS",
    "shorts": RAIZ / "09_SHORTS",
    "thumbnails": RAIZ / "10_THUMBNAILS",
    "legendas": RAIZ / "11_LEGENDAS",
    "seo": RAIZ / "12_DESCRICOES_E_SEO",
    "publicacoes": RAIZ / "13_PUBLICACOES",
    "relatorios": RAIZ / "14_RELATORIOS",
    "templates": RAIZ / "15_TEMPLATES",
    "automacoes": AUTOMACOES,
}
FONTES = PASTAS["identidade"] / "fontes"
BIBLIOTECA = PASTAS["midias"] / "_biblioteca"

# ---------------------------------------------------------------- identidade
CORES = {
    "bordo": "#6F263D",
    "creme": "#F6F1E8",
    "marrom": "#352A26",
    # derivados (manual de identidade, seção 2)
    "bordo_claro": "#9A4560",
    "bordo_escuro": "#4A1828",
    "creme_escuro": "#E6DCCB",
    "marrom_medio": "#5B4A43",
    "marrom_noite": "#1E1715",
    "cinza_quente": "#A99C90",
    "ouro": "#B8925A",
}


def rgb(nome_ou_hex: str, alpha: int | None = None):
    h = CORES.get(nome_ou_hex, nome_ou_hex).lstrip("#")
    c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return c + (alpha,) if alpha is not None else c


FONTE_ARQ = {
    "titulo": "PlayfairDisplay-Bold.ttf",
    "titulo_black": "PlayfairDisplay-Black.ttf",
    "titulo_regular": "PlayfairDisplay-Regular.ttf",
    "italico": "PlayfairDisplay-Italic.ttf",
    "texto": "Inter-Regular.ttf",
    "texto_leve": "Inter-Light.ttf",
    "texto_semi": "Inter-SemiBold.ttf",
    "texto_bold": "Inter-Bold.ttf",
    "mono": "IBMPlexMono-Regular.ttf",
}

# ---------------------------------------------------------------- config.json
_CFG = None


def cfg() -> dict:
    global _CFG
    if _CFG is None:
        _CFG = json.loads((AUTOMACOES / "config.json").read_text(encoding="utf-8"))
    return _CFG


def agora() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hoje() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def log(msg: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- FFmpeg
def ffmpeg_bin() -> str:
    b = shutil.which("ffmpeg")
    if not b:
        sys.exit("FFmpeg não encontrado. Rode o instalador (instalar.bat / instalar.sh) ou veja README.")
    return b


def ffprobe_bin() -> str:
    b = shutil.which("ffprobe")
    if not b:
        sys.exit("ffprobe não encontrado (vem junto com o FFmpeg).")
    return b


def rodar(cmd: list, silencioso: bool = True, entrada: bytes | None = None) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, capture_output=True, input=entrada)
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace")[-3000:]
        raise RuntimeError(f"Falha ao executar: {' '.join(cmd[:6])}...\n{err}")
    return r


def ffmpeg(args: list, **kw):
    return rodar([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y"] + list(args), **kw)


def probe(caminho) -> dict:
    r = rodar([ffprobe_bin(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(caminho)])
    return json.loads(r.stdout.decode("utf-8", "replace"))


def duracao(caminho) -> float:
    return float(probe(caminho)["format"]["duration"])


RENDER_VERSAO = 3  # muda quando o visual dos segmentos muda (invalida o cache)


def x264_args(crf: int, preset: str, fps: int, maxrate: str = "12M") -> list:
    """Parâmetros compatíveis com as recomendações de upload do YouTube (VBV limita o bitrate)."""
    bufsize = str(int(maxrate[:-1]) * 2) + maxrate[-1]
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-maxrate", maxrate, "-bufsize", bufsize,
            "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-r", str(fps), "-g", str(fps // 2), "-bf", "2",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-movflags", "+faststart"]


def n_processos() -> int:
    n = cfg()["exportacao"].get("processos_paralelos", 0) or 0
    if n <= 0:
        n = max(1, (os.cpu_count() or 2) - 1)
    return n
