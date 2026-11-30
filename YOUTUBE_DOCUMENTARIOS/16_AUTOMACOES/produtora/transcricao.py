"""Transcrição local (faster-whisper), alinhamento roteiro↔narração e legendas SRT/VTT/ASS."""
from __future__ import annotations

import difflib
import json
from pathlib import Path

from .config import cfg, duracao, log
from .roteiro import normalizar, tokens


# ---------------------------------------------------------------- transcrição
def transcrever(audio: Path, saida: Path, dica: str = "") -> dict:
    """Gera transcricao.json com marcação de tempo por palavra. Roda 100% local (sem custo)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("faster-whisper não instalado. Rode: pip install -r requirements.txt")
    w = cfg()["whisper"]
    log(f"Carregando Whisper '{w['modelo']}' (primeira vez baixa o modelo gratuitamente do Hugging Face)…")
    modelo = WhisperModel(w["modelo"], device=w["dispositivo"], compute_type=w["compute_type"])
    log(f"Transcrevendo {audio.name}…")
    # decodifica com o FFmpeg (evita incompatibilidades de versão do PyAV)
    import numpy as np
    from .config import rodar, ffmpeg_bin
    pcm = rodar([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(audio), "-f", "s16le", "-ac", "1",
                 "-ar", "16000", "-"]).stdout
    amostras = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    # Sem initial_prompt: com o texto do roteiro como dica, o Whisper pode "inventar" frases no início (testado).
    # A grafia é corrigida depois pelo roteiro (palavras_corrigidas).
    segs, info = modelo.transcribe(amostras, language=w["idioma"], word_timestamps=True, vad_filter=True, beam_size=5)
    out = {"audio": audio.name, "idioma": info.language, "duracao": info.duration, "modelo": w["modelo"], "segmentos": []}
    for s in segs:
        out["segmentos"].append({"ini": round(s.start, 3), "fim": round(s.end, 3), "texto": s.text.strip(),
                                 "palavras": [{"p": x.word.strip(), "ini": round(x.start, 3), "fim": round(x.end, 3),
                                               "conf": round(x.probability, 3)} for x in (s.words or [])]})
        log(f"  {s.start:7.1f}s  {s.text.strip()[:80]}")
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def transcricao_estimada(audio: Path, rot: dict, saida: Path) -> dict:
    """Plano B sem Whisper: distribui o texto do roteiro proporcionalmente à duração do áudio."""
    total = duracao(audio)
    palavras = [p for c in rot["cenas"] for p in c["narracao"].split()]
    passo = total / max(1, len(palavras))
    segs, atual = [], []
    for i, p in enumerate(palavras):
        atual.append({"p": p, "ini": round(i * passo, 3), "fim": round((i + 1) * passo, 3), "conf": 0.0})
        if p.endswith((".", "?", "!")) or len(atual) > 14:
            segs.append({"ini": atual[0]["ini"], "fim": atual[-1]["fim"], "texto": " ".join(x["p"] for x in atual),
                         "palavras": atual})
            atual = []
    if atual:
        segs.append({"ini": atual[0]["ini"], "fim": atual[-1]["fim"], "texto": " ".join(x["p"] for x in atual), "palavras": atual})
    out = {"audio": audio.name, "duracao": total, "modelo": "estimativa", "segmentos": segs}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def palavras(trans: dict) -> list:
    return [w for s in trans["segmentos"] for w in s["palavras"] if w["p"]]


# ---------------------------------------------------------------- alinhamento
def alinhar(rot: dict, trans: dict) -> dict:
    """Encontra o instante em que cada cena começa na narração real.

    Usa alinhamento de sequência (difflib) entre as palavras do roteiro e as transcritas; cenas cujas
    palavras não foram reconhecidas recebem tempo interpolado. Retorna também a taxa de correspondência.
    """
    ws = palavras(trans)
    t_tokens, t_idx = [], []
    for i, w in enumerate(ws):
        for tk in tokens(w["p"]):
            t_tokens.append(tk)
            t_idx.append(i)
    r_tokens, r_cena = [], []
    for ci, c in enumerate(rot["cenas"]):
        for tk in tokens(c["narracao"]):
            r_tokens.append(tk)
            r_cena.append(ci)
    sm = difflib.SequenceMatcher(None, r_tokens, t_tokens, autojunk=False)
    mapa = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            mapa[a + k] = b + k
    taxa = len(mapa) / max(1, len(r_tokens))
    dur_audio = float(trans.get("duracao") or (ws[-1]["fim"] if ws else 0))

    # tempo de início/fim de cada cena com narração
    inicio = {}
    fim = {}
    pos = 0
    for ci, c in enumerate(rot["cenas"]):
        n = len(tokens(c["narracao"]))
        idxs = [mapa[k] for k in range(pos, pos + n) if k in mapa]
        if idxs:
            inicio[ci] = ws[t_idx[idxs[0]]]["ini"]
            fim[ci] = ws[t_idx[idxs[-1]]]["fim"]
        pos += n
    # interpolação de cenas sem correspondência (por contagem de palavras)
    falados = [ci for ci, c in enumerate(rot["cenas"]) if c["narracao"]]
    acum, total_p = {}, 0
    for ci in falados:
        acum[ci] = total_p
        total_p += rot["cenas"][ci]["n_palavras"]
    for ci in falados:
        if ci in inicio:
            continue
        ant = [k for k in falados if k < ci and k in inicio]
        dep = [k for k in falados if k > ci and k in inicio]
        if ant and dep:
            a, b = ant[-1], dep[0]
            ta, tb = inicio[a], inicio[b]
            frac = (acum[ci] - acum[a]) / max(1, acum[b] - acum[a])
            inicio[ci] = ta + (tb - ta) * frac
        elif ant:
            a = ant[-1]
            inicio[ci] = fim.get(a, inicio[a]) + 0.3
        else:
            inicio[ci] = dur_audio * acum[ci] / max(1, total_p)
    cenas = []
    ordem = falados
    for k, ci in enumerate(ordem):
        ini = 0.0 if k == 0 else max(0.0, inicio[ci] - 0.25)
        cenas.append([ci, ini])
    # garante monotonicidade
    for k in range(1, len(cenas)):
        if cenas[k][1] <= cenas[k - 1][1] + 0.8:
            cenas[k][1] = cenas[k - 1][1] + 0.8
    resultado = {"taxa_correspondencia": round(taxa, 3), "duracao_audio": dur_audio, "cenas": []}
    for k, (ci, ini) in enumerate(cenas):
        prox = cenas[k + 1][1] if k + 1 < len(cenas) else dur_audio + 0.8
        resultado["cenas"].append({"indice": ci, "id": rot["cenas"][ci]["id"], "ini_audio": round(ini, 3),
                                   "fim_audio": round(prox, 3)})
    return resultado


def palavras_corrigidas(rot: dict, trans: dict) -> list:
    """Palavras com tempo da fala real, mas com a grafia do roteiro onde a fala coincide (corrige erros do Whisper).

    Trechos iguais e substituições de mesmo tamanho recebem o texto do roteiro; falas fora do roteiro ficam como transcritas.
    """
    ws = palavras(trans)
    r_orig = [p for c in rot["cenas"] for p in c["narracao"].split()]
    r_tok = [tokens(p) for p in r_orig]
    r_flat, r_map = [], []
    for i, tk in enumerate(r_tok):
        for t in tk:
            r_flat.append(t)
            r_map.append(i)
    t_flat, t_map = [], []
    for i, w in enumerate(ws):
        for t in tokens(w["p"]):
            t_flat.append(t)
            t_map.append(i)
    sm = difflib.SequenceMatcher(None, r_flat, t_flat, autojunk=False)
    troca = {}
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "equal" or (op == "replace" and (a1 - a0) == (b1 - b0) and (a1 - a0) <= 3):
            for k in range(a1 - a0):
                troca[t_map[b0 + k]] = r_map[a0 + k]
    out, usados = [], set()
    for i, w in enumerate(ws):
        j = troca.get(i)
        if j is None:
            out.append(w)
        elif j not in usados:
            usados.add(j)
            out.append(dict(w, p=r_orig[j]))
        else:  # palavra do roteiro já usada (ex.: "e-mail" vira 2 tokens): estende o tempo da anterior
            if out:
                out[-1] = dict(out[-1], fim=w["fim"])
    return out


# ---------------------------------------------------------------- legendas
def _fmt(t, sep=","):
    t = max(0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    s = t - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)) % 1000:03d}"


def blocos_legenda(ws: list, desloc, max_chars=42, max_dur=5.5) -> list:
    """Agrupa palavras em legendas de até 2 linhas, quebrando em pontuação (padrão de legendas do manual)."""
    blocos, atual = [], []

    def fechar():
        if atual:
            txt = " ".join(w["p"] for w in atual)
            blocos.append({"ini": desloc(atual[0]["ini"]), "fim": desloc(atual[-1]["fim"]), "texto": txt})
            atual.clear()

    for w in ws:
        txt = " ".join(x["p"] for x in atual + [w])
        if atual and (len(txt) > max_chars * 2 or w["fim"] - atual[0]["ini"] > max_dur):
            fechar()
        atual.append(w)
        if w["p"].endswith((".", "?", "!")) or (w["p"].endswith((",", ";", ":")) and len(txt) > max_chars):
            fechar()
    fechar()
    for b in blocos:  # quebra em 2 linhas equilibradas
        if len(b["texto"]) > max_chars:
            ps = b["texto"].split()
            melhor = min(range(1, len(ps)), key=lambda k: abs(len(" ".join(ps[:k])) - len(" ".join(ps[k:]))))
            b["texto"] = " ".join(ps[:melhor]) + "\n" + " ".join(ps[melhor:])
    for i in range(len(blocos) - 1):  # sem sobreposição; mínimo 1 s de exibição quando possível
        blocos[i]["fim"] = min(max(blocos[i]["fim"], blocos[i]["ini"] + 1.0), blocos[i + 1]["ini"] - 0.04)
    return blocos


def salvar_srt(blocos, caminho: Path):
    linhas = []
    for i, b in enumerate(blocos, 1):
        linhas += [str(i), f"{_fmt(b['ini'])} --> {_fmt(b['fim'])}", b["texto"], ""]
    caminho.write_text("\n".join(linhas), encoding="utf-8")


def salvar_vtt(blocos, caminho: Path):
    linhas = ["WEBVTT", ""]
    for b in blocos:
        linhas += [f"{_fmt(b['ini'], '.')} --> {_fmt(b['fim'], '.')}", b["texto"], ""]
    caminho.write_text("\n".join(linhas), encoding="utf-8")


def validar_srt(caminho: Path, duracao_video: float) -> list:
    erros = []
    txt = caminho.read_text(encoding="utf-8").strip().split("\n\n")
    ant = -1
    for bloco in txt:
        ls = bloco.split("\n")
        if len(ls) < 3 or "-->" not in ls[1]:
            erros.append(f"Bloco malformado: {bloco[:40]}")
            continue

        def seg(s):
            h, m, r = s.strip().split(":")
            sec, ms = r.split(",")
            return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000

        a, b = (seg(x) for x in ls[1].split("-->"))
        if b <= a:
            erros.append(f"Legenda {ls[0]} com duração nula/negativa")
        if a < ant - 0.001:
            erros.append(f"Legenda {ls[0]} fora de ordem")
        if b > duracao_video + 0.5:
            erros.append(f"Legenda {ls[0]} termina após o fim do vídeo")
        ant = a
    return erros
