"""Verificação de qualidade antes de considerar um arquivo finalizado.

Checa: integridade (decodificação completa), especificação (codec, resolução, fps, áudio), duração,
sincronia A/V, loudness, tela preta, quadro congelado, silêncio, legendas, mídias sem licença,
mídias ausentes, taxa de correspondência roteiro↔narração e cortes curtos demais.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import episodios, midias, transcricao
from .config import cfg, ffmpeg_bin, hoje, log, probe, rodar


def _filtro_log(arq, filtro_v=None, filtro_a=None):
    cmd = [ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(arq)]
    if filtro_v:
        cmd += ["-vf", filtro_v]
    if filtro_a:
        cmd += ["-af", filtro_a]
    if not filtro_v:
        cmd += ["-vn"]
    if not filtro_a:
        cmd += ["-an"]
    cmd += ["-f", "null", "-"]
    import subprocess
    r = subprocess.run(cmd, capture_output=True)
    return r.stderr.decode("utf-8", "replace")


def executar(ep_id: str, arquivo: str | None = None) -> bool:
    ep = episodios.obter(ep_id)
    fin = episodios.pasta(ep, "finalizados")
    if arquivo:
        arq = Path(arquivo)
    else:
        cands = [a for a in sorted(fin.glob("*.mp4"), key=lambda a: a.stat().st_mtime) if "RASCUNHO" not in a.name and not a.name.startswith("PREVIA")]
        if not cands:
            cands = sorted(fin.glob("*.mp4"), key=lambda a: a.stat().st_mtime)
        if not cands:
            raise SystemExit("Nenhum vídeo renderizado para verificar.")
        arq = cands[-1]
    res = []

    def item(nivel, nome, detalhe):
        res.append({"nivel": nivel, "verificacao": nome, "detalhe": detalhe})

    log(f"QA de {arq.name}…")
    if not arq.exists() or arq.stat().st_size < 1000:
        item("ERRO", "Arquivo", "inexistente ou vazio")
        return _relatorio(ep, arq, res)
    # integridade
    r = rodar([ffmpeg_bin(), "-v", "error", "-i", str(arq), "-f", "null", "-"])
    erros_dec = r.stderr.decode("utf-8", "replace").strip()
    item("ERRO" if erros_dec else "OK", "Integridade (decodificação completa)", erros_dec[:300] or "sem erros")
    p = probe(arq)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    dur = float(p["format"]["duration"])
    vertical = v and int(v["height"]) > int(v["width"])
    rascunho = "RASCUNHO" in arq.name
    sem_narr = "SEM_NARRACAO" in arq.name
    spec = cfg()["exportacao"]["short" if vertical else "documentario"]
    if v:
        res_ok = (int(v["width"]), int(v["height"])) == (spec["largura"], spec["altura"])
        item("OK" if res_ok else ("AVISO" if rascunho else "ERRO"), "Resolução", f"{v['width']}x{v['height']} (padrão {spec['largura']}x{spec['altura']})")
        num, den = (int(x) for x in v["r_frame_rate"].split("/"))
        item("OK" if abs(num / den - spec["fps"]) < 0.01 else "ERRO", "Taxa de quadros", f"{num / den:.2f} fps")
        item("OK" if v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p" else "ERRO", "Codec de vídeo",
             f"{v['codec_name']} {v.get('profile', '')} {v.get('pix_fmt')}")
        mbps = float(p["format"].get("bit_rate", 0)) / 1e6
        item("OK" if 1 <= mbps <= 14 or rascunho else "AVISO", "Taxa de bits",
             f"{mbps:.1f} Mbps (YouTube recomenda ~8–12 Mbps para 1080p30; {arq.stat().st_size / 1e6:.0f} MB)")
    else:
        item("ERRO", "Vídeo", "sem trilha de vídeo")
    if a:
        item("OK" if a["codec_name"] == "aac" and int(a["sample_rate"]) == 48000 and int(a["channels"]) == 2 else "AVISO",
             "Áudio", f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} canais")
        dv, da = float(v.get("duration", dur)), float(a.get("duration", dur))
        item("OK" if abs(dv - da) < 0.15 else "ERRO", "Sincronia de durações A/V", f"vídeo {dv:.2f}s · áudio {da:.2f}s")
    else:
        item("ERRO", "Áudio", "sem trilha de áudio")
    # duração esperada
    tl_arq = episodios.pasta(ep, "edicao") / ("timeline_parcial.json" if "_PARTE_" in arq.name else "timeline_sem_narracao.json" if sem_narr else
                                               ("timeline_rascunho.json" if rascunho else "timeline.json"))
    tl = json.loads(tl_arq.read_text(encoding="utf-8")) if tl_arq.exists() and not vertical else None
    if tl:
        item("OK" if abs(tl["duracao_total"] - dur) < 0.6 else "ERRO", "Duração", f"{dur:.2f}s (esperado {tl['duracao_total']:.2f}s)")
        taxa = tl.get("taxa_correspondencia") or 0
        if not sem_narr:
          item("OK" if taxa >= 0.85 else ("AVISO" if taxa >= 0.7 else "ERRO"), "Sincronização roteiro↔narração",
             f"{taxa * 100:.0f}% das palavras do roteiro encontradas na narração ({tl.get('transcricao_modelo')})")
        curtas = [c["id"] for c in tl["cenas"] if c["fim"] - c["ini"] < 1.2]
        item("AVISO" if curtas else "OK", "Cortes", f"cenas com menos de 1,2 s: {', '.join(curtas)}" if curtas else
             f"{len(tl['cenas'])} cenas, nenhuma curta demais")
        ausentes = [f"{c['id']} ({c['render']['nota']})" for c in tl["cenas"] if c.get("render", {}).get("nota")]
        item("AVISO" if ausentes else "OK", "Mídias ausentes", "; ".join(ausentes) if ausentes else "todas as cenas têm visual")
        sem_lic = []
        for c in tl["cenas"]:
            m = c.get("render", {}).get("midia")
            if m and not midias.info(Path(m)):
                sem_lic.append(f"{c['id']}: {Path(m).name}")
        item("ERRO" if sem_lic else "OK", "Licenças de mídia", "sem registro de origem/licença: " + "; ".join(sem_lic)
             if sem_lic else "todas as mídias com origem e licença registradas")
        insercoes = [(c["ini"], c["fim"]) for c in tl["cenas"] if c.get("insercao")]
    else:
        insercoes = []
    # loudness
    txt = _filtro_log(arq, filtro_a="ebur128=peak=true")
    m_i = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    m_tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    if m_i:
        lufs = float(m_i[-1])
        alvo = cfg()["audio"]["lufs_alvo"]
        item("OK" if abs(lufs - alvo) <= 1.0 else "AVISO", "Loudness integrado", f"{lufs:.1f} LUFS (alvo {alvo})")
    if m_tp:
        tp = float(m_tp[-1])
        item("OK" if tp <= -1.0 else "AVISO", "Pico real (true peak)", f"{tp:.1f} dBTP (máx. -1.0)")
    # tela preta
    txt = _filtro_log(arq, filtro_v="blackdetect=d=1.0:pic_th=0.97:pix_th=0.06")
    pretos = [(float(x), float(y)) for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", txt)]
    item("AVISO" if pretos else "OK", "Tela preta (>1 s)", ", ".join(f"{x:.1f}–{y:.1f}s" for x, y in pretos) or "nenhuma")
    # quadro congelado
    txt = _filtro_log(arq, filtro_v="freezedetect=n=0.0005:d=6")
    cong = re.findall(r"freeze_start: ([\d.]+)", txt)
    item("AVISO" if cong else "OK", "Imagem congelada (>6 s)", ", ".join(f"{float(x):.1f}s" for x in cong) or "nenhuma")
    # silêncio fora das inserções
    txt = _filtro_log(arq, filtro_a="silencedetect=n=-45dB:d=3")
    sil = [(float(x), float(y)) for x, y in re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)", txt)]
    sil = [s for s in sil if not any(a0 - 0.5 <= s[0] and s[1] <= b0 + 0.5 for a0, b0 in insercoes)]
    item("AVISO" if sil else "OK", "Silêncio (>3 s)", ", ".join(f"{x:.1f}–{y:.1f}s" for x, y in sil) or "nenhum")
    # legendas
    if sem_narr:
        item("OK", "Legendas", "versão sem narração: legenda será gerada após a gravação (guia de narração em .srt ao lado do vídeo)")
    elif not vertical:
        m_parte = re.search(r"_PARTE_ate_cena\d+", arq.name)
        srt = episodios.pasta(ep, "legendas") / f"{ep['id']}_{ep['slug']}{m_parte.group(0) if m_parte else ''}.pt-BR.srt"
        if srt.exists():
            e = transcricao.validar_srt(srt, dur)
            item("ERRO" if e else "OK", "Legendas (SRT)", "; ".join(e[:5]) if e else f"{srt.name} válido")
        else:
            item("ERRO", "Legendas (SRT)", "arquivo não encontrado")
    else:
        srt = arq.with_suffix(".srt")
        item("OK" if srt.exists() else "AVISO", "Legendas", "queimadas no vídeo" + (" + SRT" if srt.exists() else ""))
        item("OK" if dur <= 61 else "AVISO", "Duração do Short", f"{dur:.1f}s (meta da série: 30–60 s)")
    return _relatorio(ep, arq, res)


def _relatorio(ep, arq, res) -> bool:
    pasta = episodios.pasta(ep, "relatorios")
    erros = [r for r in res if r["nivel"] == "ERRO"]
    avisos = [r for r in res if r["nivel"] == "AVISO"]
    ok = not erros
    icone = {"OK": "✅", "AVISO": "⚠️", "ERRO": "❌"}
    md = [f"# Relatório de qualidade — {arq.name}", "", f"Data: {hoje()} · Resultado: **{'APROVADO' if ok else 'REPROVADO'}** "
          f"({len(erros)} erros, {len(avisos)} avisos)", "", "| | Verificação | Detalhe |", "|---|---|---|"]
    md += [f"| {icone[r['nivel']]} | {r['verificacao']} | {r['detalhe']} |" for r in res]
    base = pasta / f"qa_{arq.stem}"
    base.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    base.with_suffix(".json").write_text(json.dumps({"arquivo": arq.name, "aprovado": ok, "itens": res, "data": hoje()},
                                                    ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res:
        log(f"  {icone[r['nivel']]} {r['verificacao']}: {r['detalhe']}")
    log(f"{'✔ QA APROVADO' if ok else '✖ QA REPROVADO'} — relatório: {base.with_suffix('.md')}")
    return ok


def aprovar(ep_id: str, forcar=False):
    ep = episodios.obter(ep_id)
    fin = episodios.pasta(ep, "finalizados")
    finais = [a for a in sorted(fin.glob("*.mp4"), key=lambda a: a.stat().st_mtime) if "RASCUNHO" not in a.name and not a.name.startswith("PREVIA")]
    if not finais:
        raise SystemExit("Não há versão final (não-rascunho) para aprovar.")
    rel = episodios.pasta(ep, "relatorios") / f"qa_{finais[-1].stem}.json"
    if not rel.exists():
        raise SystemExit(f"Rode o QA antes: python produtora.py qa {ep['id']}")
    if not json.loads(rel.read_text(encoding="utf-8"))["aprovado"] and not forcar:
        raise SystemExit("O QA da última versão tem erros. Corrija ou use --forcar (registrado no histórico).")
    episodios.definir_status(ep["id"], "Aprovado", f"aprovado: {finais[-1].name}" + (" (forçado)" if forcar else ""))
    episodios.registrar_aprovacao(ep["id"], "video_final", finais[-1].name)
    log(f"✔ {ep['id']} aprovado ({finais[-1].name}). A publicação continua exigindo sua confirmação explícita.")
