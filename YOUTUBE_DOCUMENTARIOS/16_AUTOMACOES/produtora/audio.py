"""Áudio: tratamento da narração, trilha original procedural, efeitos sonoros, ducking e loudness.

A trilha e os efeitos são sintetizados aqui (numpy) — obras originais do próprio sistema,
sem licença de terceiros. Para usar músicas da Biblioteca de Áudio do YouTube (gratuita e
liberada para monetização), coloque o arquivo em 05_MIDIAS/_biblioteca/musica e indique no
roteiro `trilha: arquivo:nome.mp3` (registre a licença com `produtora midias registrar`).
"""
from __future__ import annotations

import json
import math
import re
import wave
from pathlib import Path

import numpy as np

from .config import BIBLIOTECA, cfg, ffmpeg, log, rodar, ffmpeg_bin

SR = 48000


def _nota(n):  # n = semitons a partir de A4
    return 440.0 * 2 ** (n / 12)


def _hz(nome):
    notas = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    m = re.match(r"([A-G]#?)(\d)", nome)
    return _nota(notas[m.group(1)] + (int(m.group(2)) - 4) * 12)


HUMORES = {
    "contemplativo": {"acordes": [["D3", "A3", "C4", "E4", "F4"], ["A#2", "F3", "A3", "D4"], ["F2", "C3", "A3", "E4"],
                                  ["C3", "G3", "D4", "E4"]], "dur": 8.0, "piano": 0.35},
    "tensao": {"acordes": [["D2", "A2", "D3", "F3", "G#3"], ["C#2", "G#2", "C#3", "E3"], ["D2", "A2", "D3", "F3"],
                           ["A#1", "F2", "A#2", "C#3"]], "dur": 9.0, "piano": 0.15},
    "pulsante": {"acordes": [["D3", "A3", "D4", "F4"], ["A#2", "F3", "A#3", "D4"], ["F2", "C3", "F3", "A3"],
                             ["C3", "G3", "C4", "E4"]], "dur": 8.0, "piano": 0.4, "ritmo": True},
    "resolucao": {"acordes": [["F2", "C3", "A3", "C4", "G4"], ["C3", "G3", "E4", "D4"], ["D3", "A3", "F4", "C4"],
                              ["A#2", "F3", "D4", "A4"]], "dur": 7.0, "piano": 0.5},
}


def _ir(segundos=2.2, sem=3):
    rng = np.random.default_rng(sem)
    n = int(SR * segundos)
    env = np.exp(-np.linspace(0, 7, n))
    return np.stack([rng.normal(0, 1, n) * env, rng.normal(0, 1, n) * env], 1).astype(np.float32) * 0.03


def _conv(sinal, ir):
    n = len(sinal) + len(ir) - 1
    N = 1 << (n - 1).bit_length()
    out = np.zeros((n, 2), np.float32)
    S = np.fft.rfft(sinal, N, axis=0)
    I = np.fft.rfft(ir, N, axis=0)
    out[:] = np.fft.irfft(S * I, N, axis=0)[:n]
    return out


def _passa_baixa(x, corte):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (f / corte) ** 4))[:, None] if x.ndim > 1 else 1 / (1 + (f / corte) ** 4)
    return np.fft.irfft(X, len(x), axis=0).astype(np.float32)


def _salvar(caminho: Path, x: np.ndarray):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def gerar_trilha(saida: Path, duracao_s: float, humor: str = "contemplativo", semente: int = 0):
    """Pad ambiente com acordes lentos, notas esparsas de 'piano' e ar filtrado — escrito em blocos."""
    h = HUMORES.get(humor, HUMORES["contemplativo"])
    rng = np.random.default_rng(semente)
    L = int(h["dur"] * SR)
    cauda = int(3.5 * SR)
    ir = _ir()
    Lc = L + cauda + len(ir)
    buf = np.zeros((Lc, 2), np.float32)
    n_blocos = int(math.ceil(duracao_s * SR / L)) + 1
    t = np.arange(L + cauda) / SR
    env = np.minimum(1, t / 2.8) * np.clip((L + cauda - t * SR) / cauda, 0, 1) ** 1.5
    escritos = 0
    alvo = int(duracao_s * SR)
    with wave.open(str(saida), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        for b in range(n_blocos):
            acorde = h["acordes"][b % len(h["acordes"])]
            s = np.zeros((L + cauda, 2), np.float32)
            for i, nome in enumerate(acorde):
                f = _hz(nome)
                lfo = 1 + 0.002 * np.sin(2 * np.pi * (0.1 + 0.03 * i) * t)
                v = (np.sin(2 * np.pi * f * t * lfo) + 0.6 * np.sin(2 * np.pi * f * 1.004 * t)
                     + 0.6 * np.sin(2 * np.pi * f * 0.996 * t) + 0.18 * np.sin(2 * np.pi * 2 * f * t))
                pan = 0.5 + (i - len(acorde) / 2) * 0.12
                s[:, 0] += v * env * (1 - pan) * 0.07
                s[:, 1] += v * env * pan * 0.07
            if rng.random() < 0.9:  # notas de piano esparsas
                for _ in range(int(rng.integers(1, 3))):
                    if rng.random() > h["piano"] * 2:
                        continue
                    ini = int(rng.uniform(0.5, h["dur"] - 1) * SR)
                    f = _hz(acorde[int(rng.integers(0, len(acorde)))]) * 2
                    tt = np.arange(int(4 * SR)) / SR
                    nota = sum(np.sin(2 * np.pi * f * k * tt) * np.exp(-tt * (2.2 + k)) / k ** 1.6 for k in (1, 2, 3, 4))
                    nota *= np.minimum(1, tt / 0.004) * 0.09
                    fim = min(len(s), ini + len(nota))
                    s[ini:fim, 0] += nota[:fim - ini] * 0.9
                    s[ini:fim, 1] += nota[:fim - ini]
            if h.get("ritmo"):  # batida suave: bumbo nos tempos 1 e 3, chimbal nos contratempos, arpejo em colcheias
                batida = h["dur"] / 12  # 12 tempos por bloco (90 bpm)
                for b in range(12):
                    i0 = int(b * batida * SR)
                    if b % 2 == 0:
                        nb = int(0.35 * SR)
                        tb = np.arange(nb) / SR
                        kick = np.sin(2 * np.pi * np.cumsum(55 + 70 * np.exp(-tb * 30)) / SR) * np.exp(-tb * 9) * 0.22
                        s[i0:i0 + nb] += kick[:len(s) - i0, None] if i0 + nb > len(s) else kick[:, None]
                    ih_ = int((b + 0.5) * batida * SR)
                    nh = int(0.06 * SR)
                    if ih_ + nh < len(s):
                        hat = rng.normal(0, 1, nh) * np.exp(-np.arange(nh) / SR * 70) * 0.035
                        hat = hat - np.convolve(hat, np.ones(8) / 8, "same")
                        s[ih_:ih_ + nh] += hat[:, None]
                    for meia in (0, 0.5):
                        ip = int((b + meia) * batida * SR)
                        npl = int(0.5 * SR)
                        if ip + npl < len(s):
                            fp = _hz(acorde[(b * 2 + int(meia * 2)) % len(acorde)]) * 2
                            tp = np.arange(npl) / SR
                            pl = (np.sin(2 * np.pi * fp * tp) + 0.3 * np.sin(4 * np.pi * fp * tp)) * np.exp(-tp * 7) * 0.035
                            s[ip:ip + npl, 0] += pl * 0.8
                            s[ip:ip + npl, 1] += pl
            ar = _passa_baixa(rng.normal(0, 1, (L + cauda, 2)).astype(np.float32), 900) * 0.012 * env[:, None]
            s += ar
            s = _passa_baixa(s, 4200)
            molhado = _conv(s, ir)
            bloco = np.zeros((Lc, 2), np.float32)
            bloco[:len(s)] += s * 0.75
            bloco[:len(molhado)] += molhado[:Lc] * 0.9
            buf += bloco
            n_escr = min(L, alvo - escritos)
            if n_escr > 0:
                saida_bloco = buf[:n_escr].copy()
                if escritos < int(3 * SR):  # fade-in inicial
                    idx = np.arange(escritos, escritos + n_escr)
                    saida_bloco *= np.clip(idx / (3 * SR), 0, 1)[:, None]
                rest = alvo - escritos - n_escr
                if rest < 4 * SR:  # fade-out final
                    idx = np.arange(n_escr)
                    k = np.clip((alvo - escritos - idx) / (4 * SR), 0, 1)
                    saida_bloco *= k[:, None]
                wf.writeframes((np.clip(saida_bloco, -1, 1) * 32767).astype("<i2").tobytes())
                escritos += n_escr
            buf = np.concatenate([buf[L:], np.zeros((L, 2), np.float32)])
            if escritos >= alvo:
                break


# ---------------------------------------------------------------- efeitos
def _env(n, ataque, decaimento):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(1e-4, ataque)) * np.exp(-t * decaimento)


def gerar_sfx(pasta: Path):
    pasta.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(11)
    ir = _ir(1.6, 5)
    sons = {}
    # whoosh: ruído com filtro varrendo
    n = int(1.2 * SR)
    ruido = rng.normal(0, 1, n).astype(np.float32)
    y = np.zeros(n, np.float32)
    acc = 0.0
    for i in range(n):
        k = i / n
        a = 0.02 + 0.25 * math.sin(math.pi * k) ** 2
        acc += a * (ruido[i] - acc)
        y[i] = acc
    y *= np.sin(np.pi * np.arange(n) / n) ** 2 * 1.4
    sons["whoosh"] = np.stack([y * 0.8, np.roll(y, 300)], 1)
    # notificação genérica (não imita nenhum app)
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    tom = (np.sin(2 * np.pi * 784 * t) * _env(n, 0.005, 6) + 0.7 * np.sin(2 * np.pi * 1175 * t) * np.roll(_env(n, 0.005, 6), int(0.11 * SR)))
    sons["notificacao"] = np.stack([tom, tom], 1) * 0.35
    # pulso grave
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    f = 70 * np.exp(-t * 2.5) + 38
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.01, 3.2)
    sons["pulso"] = np.stack([y, y], 1) * 0.7
    # tique
    n = int(0.25 * SR)
    y = _passa_baixa(rng.normal(0, 1, n).astype(np.float32), 3000) * _env(n, 0.0005, 60) * 2
    sons["tique"] = np.stack([y, y], 1)
    # impacto suave
    n = int(2.5 * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 48 * t) * _env(n, 0.005, 2.2) + _passa_baixa(rng.normal(0, 1, n).astype(np.float32), 600) * _env(n, 0.002, 9) * 0.6
    sons["impacto"] = np.stack([y, y], 1) * 0.6
    # subida (riser)
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * (200 + 500 * (t / 2.2) ** 2) * t) * 0.3 + _passa_baixa(rng.normal(0, 1, n).astype(np.float32), 2500) * 0.5)
    y *= (t / 2.2) ** 2
    sons["subida"] = np.stack([y, y], 1) * 0.5
    # pop (entrada de palavras-chave): bolha curta com queda de tom
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 380
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 28)
    sons["pop"] = np.stack([y, y], 1) * 0.8
    for nome, x in sons.items():
        x = x.astype(np.float32)
        molhado = _conv(x, ir)[:len(x) + int(0.8 * SR)]
        z = np.zeros_like(molhado)
        z[:len(x)] = x
        z = z * 0.8 + molhado * 0.5
        z /= max(1e-6, np.abs(z).max()) / 0.8
        _salvar(pasta / f"{nome}.wav", z)
    return sorted(sons)


def gerar_audio_vinheta(saida: Path, dur: float):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.zeros((n, 2), np.float32)
    for i, nome in enumerate(["D3", "A3", "F4", "C5", "E5"]):
        f = _hz(nome)
        env = np.minimum(1, t / 1.4) ** 2 * np.clip((dur - t) / 1.2, 0, 1)
        v = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t)
        s[:, i % 2] += v * env * 0.08
        s[:, (i + 1) % 2] += v * env * 0.05
    i0 = int(1.45 * SR)
    for f in (_hz("D5"), _hz("A5")):
        tt = np.arange(n - i0) / SR
        sino = sum(np.sin(2 * np.pi * f * k * tt) * np.exp(-tt * (1.5 + k * 0.8)) / k ** 2 for k in (1, 2.76, 5.4))
        s[i0:, 0] += sino * 0.12
        s[i0:, 1] += sino * 0.12
    tt = np.arange(n - i0) / SR
    s[i0:] += (np.sin(2 * np.pi * 45 * tt) * np.exp(-tt * 2.5) * 0.35)[:, None]
    s = s + _conv(s, _ir(2.5, 9))[:n] * 0.8
    s /= max(1e-6, np.abs(s).max()) / 0.85
    _salvar(saida, s)


def garantir_biblioteca():
    sfx = BIBLIOTECA / "sfx"
    if not (sfx / "whoosh.wav").exists() or not (sfx / "pop.wav").exists():
        log("Gerando biblioteca de efeitos sonoros originais…")
        gerar_sfx(sfx)
    reg = sfx / "LICENCA.json"
    if not reg.exists():
        reg.write_text(json.dumps({"origem": "Sintetizados pelo sistema (audio.py)", "licenca": "Obra original do canal",
                                   "uso_comercial": True}, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- narração
def tratar_narracao(entrada: Path, saida: Path):
    """Limpeza leve e consistente da voz: passa-alta, redução de ruído suave, compressão, nível."""
    ffmpeg(["-i", str(entrada), "-af",
            "highpass=f=75,afftdn=nr=10:nf=-30,acompressor=threshold=-20dB:ratio=2.5:attack=15:release=250:makeup=2,"
            "loudnorm=I=-16:TP=-2:LRA=9", "-ar", str(SR), "-ac", "2", str(saida)])


def montar_linha_narracao(narr: Path, partes: list, total: float, saida: Path):
    """partes = [(ini_src, fim_src, ini_saida)] — insere silêncios onde há vinheta/pausas."""
    filtros, rot = [], []
    for k, (a, b, o) in enumerate(partes):
        ms = int(round(o * 1000))
        filtros.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,adelay={ms}|{ms}[p{k}]")
        rot.append(f"[p{k}]")
    filtros.append(f"anullsrc=r={SR}:cl=stereo,atrim=0:{total:.3f}[sil]")
    rot.append("[sil]")
    filtros.append(f"{''.join(rot)}amix=inputs={len(rot)}:normalize=0:duration=longest,atrim=0:{total:.3f}[out]")
    ffmpeg(["-i", str(narr), "-filter_complex", ";".join(filtros), "-map", "[out]", "-ar", str(SR), "-ac", "2", str(saida)])


def _medir_loudness(arq: Path) -> dict:
    a = cfg()["audio"]
    r = rodar([ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(arq), "-af",
               f"loudnorm=I={a['lufs_alvo']}:TP={a['true_peak']}:LRA=11:print_format=json", "-f", "null", "-"])
    txt = r.stderr.decode("utf-8", "replace")
    return json.loads(txt[txt.rfind("{"):txt.rfind("}") + 1])


def mixar(narracao: Path, trilha: Path | None, total: float, saida: Path, sfx: list, mudos: list, extras: list):
    """Mixagem final com ducking da trilha sob a voz e normalização em 2 passagens.

    sfx/extras = [(arquivo, inicio_s, ganho_db)]; mudos = [(ini, fim)] em que a trilha some (vinheta, pausas).
    """
    a = cfg()["audio"]
    entradas = ["-i", str(narracao)]
    filtros = ["[0:a]asplit=2[voz][sc]"]
    mix = ["[voz]"]
    idx = 1
    if trilha:
        entradas += ["-stream_loop", "-1", "-i", str(trilha)]
        expr = "*".join(f"min(1,max(0,max(({i:.2f}-t)/0.6,(t-{f:.2f})/0.6)))" for i, f in mudos) or "1"
        filtros.append(f"[{idx}:a]atrim=0:{total:.3f},volume={a['musica_db']}dB,volume='{expr}':eval=frame[mus]")
        filtros.append("[mus][sc]sidechaincompress=threshold=0.025:ratio=5:attack=60:release=700:makeup=1[duck]")
        mix.append("[duck]")
        idx += 1
    else:
        filtros.append("[sc]anullsink")
    for arq, ini, db in list(sfx) + list(extras):
        ms = int(round(ini * 1000))
        entradas += ["-i", str(arq)]
        filtros.append(f"[{idx}:a]aformat=sample_rates={SR}:channel_layouts=stereo,volume={db}dB,adelay={ms}|{ms}[e{idx}]")
        mix.append(f"[e{idx}]")
        idx += 1
    filtros.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,atrim=0:{total:.3f}[m]")
    bruto = saida.with_name(saida.stem + "_bruto.wav")
    ffmpeg(entradas + ["-filter_complex", ";".join(filtros), "-map", "[m]", "-ar", str(SR), "-ac", "2", str(bruto)])
    m = _medir_loudness(bruto)
    ffmpeg(["-i", str(bruto), "-af",
            f"loudnorm=I={a['lufs_alvo']}:TP={a['true_peak']}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
            "-ar", str(SR), "-ac", "2", str(saida)])
    bruto.unlink(missing_ok=True)
