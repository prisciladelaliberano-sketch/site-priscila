"""Teste completo com materiais de demonstração (EP00). Não publica nada.

Gera: narração sintética de teste (espeak-ng / 'say' no Mac / voz do Windows), uma imagem e um vídeo
abstratos próprios, e roda o pipeline inteiro: transcrição → montagem → legendas → Shorts → thumbnails
→ SEO → QA. A voz sintética serve APENAS para teste; o EP00 é bloqueado para publicação.
"""
from __future__ import annotations

import json
import platform
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import episodios, midias
from .config import AUTOMACOES, ffmpeg, log

EP00 = {"id": "EP00", "numero": 0, "slug": "demonstracao", "ato": "—", "titulo_provisorio": "Demonstração do sistema",
        "tema": "Teste do pipeline", "objetivo": "Validar o sistema de ponta a ponta", "pergunta_central": "O sistema funciona?",
        "duracao_estimada_min": 1, "relacao": "Episódio técnico, não publicável.", "demo": True, "nao_publicar": True,
        "titulos_opcoes": ["Demonstração do sistema", "Teste do pipeline", "Fluxo de produção", "Teste técnico", "Demo"],
        "thumbnail_conceitos": [{"conceito": "Palavra única", "descricao": "Teste", "texto": "DEMO"},
                                {"conceito": "Objeto + contraste", "descricao": "Teste", "texto": "TESTE"},
                                {"conceito": "Dado", "descricao": "Teste", "texto": "40 s"}],
        "tags": ["teste"], "pergunta_comentarios": "Para onde foi a sua atenção hoje?", "fontes_semente": [],
        "palavras_chave": ["teste"], "shorts": [], "data_publicacao": "", "dia_serie": None}


def _registrar_ep00():
    plano = json.loads(episodios.ARQ_EPISODIOS.read_text(encoding="utf-8"))
    if not any(d["id"] == "EP00" for d in plano["documentarios"]):
        plano["documentarios"].insert(0, EP00)
        episodios.ARQ_EPISODIOS.write_text(json.dumps(plano, ensure_ascii=False, indent=2), encoding="utf-8")
    episodios.criar_pastas(EP00)


def _texto_narracao(roteiro: Path) -> str:
    from .roteiro import ler
    return " ".join(c["narracao"] for c in ler(roteiro)["cenas"] if c["narracao"])


def sintetizar_voz(texto: str, saida: Path) -> bool:
    """Voz sintética de TESTE, usando apenas recursos gratuitos já existentes no sistema operacional."""
    tmp = saida.with_suffix(".tmp.wav")
    try:
        if shutil.which("espeak-ng"):
            subprocess.run(["espeak-ng", "-v", "pt-br", "-s", "150", "-g", "6", "-w", str(tmp), texto], check=True)
        elif platform.system() == "Darwin" and shutil.which("say"):
            aiff = saida.with_suffix(".aiff")
            subprocess.run(["say", "-v", "Luciana", "-o", str(aiff), texto], check=True)
            ffmpeg(["-i", str(aiff), str(tmp)])
            aiff.unlink(missing_ok=True)
        elif platform.system() == "Windows":
            ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                  f"$s.SetOutputToWaveFile('{tmp}'); $s.Speak([Console]::In.ReadToEnd()); $s.Dispose()")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], input=texto.encode("utf-8"), check=True)
        else:
            return False
        ffmpeg(["-i", str(tmp), "-af", "apad=pad_dur=0.6", "-ar", "48000", "-ac", "1", str(saida)])
        return True
    finally:
        tmp.unlink(missing_ok=True)


def _midias_demo(pasta: Path):
    img = pasta / "demo_paisagem.png"
    if not img.exists():
        rng = np.random.default_rng(4)
        h, w = 1600, 2600
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ceu = np.stack([180 + 40 * yy / h, 150 + 30 * yy / h, 130 + 10 * yy / h], -1)
        montanha = (yy > h * (0.55 + 0.08 * np.sin(xx / 260) + 0.04 * np.sin(xx / 90)))[..., None]
        arr = np.where(montanha, ceu * 0.35, ceu) + rng.normal(0, 4, (h, w, 1))
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)).save(img)
        midias.registrar(img, "EP00", "01", "Gerado pelo sistema (demonstração)", "Obra original do canal", "produtora/demo.py")
    vid = pasta / "demo_video.mp4"
    if not vid.exists():
        ffmpeg(["-f", "lavfi", "-i", "mandelbrot=size=1280x720:rate=30:start_scale=3:end_scale=0.3", "-t", "8",
                "-vf", "hue=s=0.4", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast", str(vid)])
        midias.registrar(vid, "EP00", "06", "Gerado pelo sistema (fractal FFmpeg, demonstração)", "Obra original do canal",
                         "produtora/demo.py")


def executar(rapido=False):
    from . import montagem, qa, seo, shorts, thumbnails, storyboard
    _registrar_ep00()
    ep = episodios.obter("EP00")
    rot = episodios.pasta(ep, "roteiros") / "roteiro.md"
    shutil.copy(AUTOMACOES / "dados" / "roteiro_demo.md", rot)
    _midias_demo(episodios.pasta(ep, "midias"))
    narr = episodios.pasta(ep, "narracoes") / "narracao_demo_VOZ_SINTETICA.wav"
    if not narr.exists():
        log("Gerando narração sintética de TESTE…")
        if not sintetizar_voz(_texto_narracao(rot), narr):
            raise SystemExit("Nenhum sintetizador de voz gratuito disponível. Grave qualquer áudio lendo o roteiro de "
                             f"{rot} e salve em {narr.parent}")
    estimar = False
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        log("faster-whisper não instalado: usando sincronização estimada.")
        estimar = True
    storyboard.gerar("EP00")
    video = montagem.montar("EP00", rascunho=rapido, estimar=estimar)
    shorts.sugerir("EP00")
    cands = json.loads((episodios.pasta(ep, "shorts") / "candidatos.json").read_text(encoding="utf-8"))
    if cands["candidatos"]:
        shorts.aprovar("EP00", str(cands["candidatos"][0]["n"]))
        shorts.renderizar("EP00")
    thumbnails.gerar("EP00")
    seo.gerar("EP00")
    ok = qa.executar("EP00", str(video))
    log(f"DEMO concluída. QA: {'APROVADO' if ok else 'COM PENDÊNCIAS (ver relatório)'}. Nada foi publicado.")
    return ok
