"""Baixa uma exportação do Canva (URL assinada) e registra a origem/licença da mídia.

Uso: python -m produtora.canva_baixar URL destino.png EP01 PLANO MEDIA_ID
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

from . import midias


def baixar(url: str, destino: Path, ep: str, plano: str, media_id: str):
    destino.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, open(destino, "wb") as f:
        f.write(r.read())
    midias.registrar(destino, ep, plano, f"Canva (gerador de imagens por IA, conta da usuária) — media {media_id}",
                     "Conteúdo gerado no Canva; uso conforme os Termos do Canva para conteúdo gerado por IA", "Canva AI",
                     f"https://www.canva.com/M/{media_id}", True, f"canva-{media_id}")
    return destino


if __name__ == "__main__":
    u, d, e, p, m = sys.argv[1:6]
    print(baixar(u, Path(d), e, p, m))
