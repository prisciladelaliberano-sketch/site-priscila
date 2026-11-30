"""Mídias de apoio: registro de origem/licença, busca gratuita no Pexels e resolução por cena.

Regra do projeto: nenhuma mídia entra em um vídeo sem origem e licença registradas
(05_MIDIAS/registro_midias.json). O QA bloqueia arquivos sem registro.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from .config import BIBLIOTECA, PASTAS, RAIZ, agora, cfg, log

REGISTRO = PASTAS["midias"] / "registro_midias.json"
EXT_VIDEO = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
EXT_IMG = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff")


def registro() -> list:
    if REGISTRO.exists():
        return json.loads(REGISTRO.read_text(encoding="utf-8"))
    return []


def salvar_registro(itens: list):
    REGISTRO.write_text(json.dumps(itens, ensure_ascii=False, indent=2), encoding="utf-8")


def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(RAIZ)).replace("\\", "/")


def registrar(arquivo: Path, episodio: str, cena: str, origem: str, licenca: str, autor: str = "", url: str = "",
              uso_comercial: bool = True, id_externo: str = "", obs: str = ""):
    itens = [i for i in registro() if i["arquivo"] != rel(arquivo)]
    itens.append({"arquivo": rel(arquivo), "episodio": episodio, "cena": cena, "origem": origem, "licenca": licenca,
                  "autor": autor, "url": url, "uso_comercial": uso_comercial, "id_externo": id_externo,
                  "registrado_em": agora(), "obs": obs})
    salvar_registro(itens)


def info(arquivo: Path) -> dict | None:
    r = rel(arquivo)
    for i in registro():
        if i["arquivo"] == r:
            return i
    return None


def resolver(cena: dict, pasta_ep: Path) -> Path | None:
    """Arquivo para a cena: campo `midia:` > arquivos 'cena_<id>*' na pasta do episódio."""
    nome = cena.get("midia", "").strip()
    if nome:
        for base in (pasta_ep, BIBLIOTECA / "videos", BIBLIOTECA / "imagens", BIBLIOTECA):
            if (base / nome).exists():
                return base / nome
    cands = sorted(p for p in pasta_ep.glob(f"cena_{cena['id']}*") if p.suffix.lower() in EXT_VIDEO + EXT_IMG)
    return cands[0] if cands else None


def eh_video(p: Path) -> bool:
    return p.suffix.lower() in EXT_VIDEO


# ---------------------------------------------------------------- Pexels (gratuito, requer chave gratuita)
def _pexels(url: str, chave: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": chave, "User-Agent": "produtora-documentarios/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _baixar(url: str, destino: Path):
    req = urllib.request.Request(url, headers={"User-Agent": "produtora-documentarios/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(destino, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)


def buscar_pexels(ep_id: str, cenas: list, pasta_ep: Path, orientacao="landscape", forcar=False) -> list:
    """Baixa 1 mídia por cena de b-roll que ainda não tem arquivo. Evita repetir mídias já usadas no canal."""
    chave = os.environ.get(cfg()["midias"]["pexels_env"], "").strip()
    if not chave:
        raise SystemExit("Defina a variável de ambiente PEXELS_API_KEY (chave gratuita em pexels.com/api). "
                         "Veja 16_AUTOMACOES/docs/MIDIAS.md")
    usados = {i.get("id_externo") for i in registro() if i.get("id_externo")}
    feitos = []
    for c in cenas:
        if c["visual"] not in ("broll", "imagem") or not c.get("busca"):
            continue
        if resolver(c, pasta_ep) and not forcar:
            continue
        q = urllib.parse.quote(c["busca"])
        n = cfg()["midias"]["max_por_busca"]
        escolhido = None
        if c["visual"] == "broll":
            dados = _pexels(f"https://api.pexels.com/videos/search?query={q}&orientation={orientacao}&per_page={n}", chave)
            for v in dados.get("videos", []):
                if f"pexels-video-{v['id']}" in usados:
                    continue
                arqs = sorted([f for f in v["video_files"] if f.get("width") and f["width"] >= 1280 and f.get("file_type") == "video/mp4"],
                              key=lambda f: abs(f["width"] - 1920))
                if arqs:
                    escolhido = ("video", v, arqs[0]["link"], f"pexels-video-{v['id']}", v["user"]["name"], v["url"])
                    break
        if escolhido is None:
            dados = _pexels(f"https://api.pexels.com/v1/search?query={q}&orientation={orientacao}&per_page={n}", chave)
            for ph in dados.get("photos", []):
                if f"pexels-foto-{ph['id']}" in usados:
                    continue
                escolhido = ("foto", ph, ph["src"]["original"], f"pexels-foto-{ph['id']}", ph["photographer"], ph["url"])
                break
        if escolhido is None:
            log(f"  cena {c['id']}: nada encontrado para “{c['busca']}” — será usada animação atmosférica")
            continue
        tipo, _, link, idx, autor, pagina = escolhido
        ext = ".mp4" if tipo == "video" else (Path(urllib.parse.urlparse(link).path).suffix or ".jpg")
        destino = pasta_ep / f"cena_{c['id']}_{idx}{ext}"
        log(f"  cena {c['id']}: baixando {tipo} de {autor} ({pagina})")
        _baixar(link, destino)
        registrar(destino, ep_id, c["id"], "Pexels", "Pexels License (uso comercial permitido, sem atribuição obrigatória)",
                  autor, pagina, True, idx, obs=f"busca: {c['busca']}")
        usados.add(idx)
        feitos.append(destino)
    return feitos
