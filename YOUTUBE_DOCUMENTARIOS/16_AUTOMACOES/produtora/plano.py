"""Planejamento editorial: gera episodios.json, calendário (MD/CSV/ICS) a partir de dados/plano_fonte.py."""
from __future__ import annotations

import csv
import importlib.util
import json
from datetime import date, datetime, timedelta

from .config import AUTOMACOES, PASTAS, cfg
from . import episodios


def _fonte():
    spec = importlib.util.spec_from_file_location("plano_fonte", AUTOMACOES / "dados" / "plano_fonte.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def gerar():
    f = _fonte()
    c = cfg()["calendario"]
    ini = date.fromisoformat(c["inicio"])
    dias_doc = c["dias_documentarios"]
    docs = []
    for i, d in enumerate(f.DOCS):
        d = dict(d)
        dia = dias_doc[i]
        d["dia_serie"] = dia
        d["data_publicacao"] = (ini + timedelta(days=dia - 1)).isoformat()
        d["shorts"] = [f"S{s[0]:02d}" for s in f.SHORTS if s[1] == d["id"]]
        docs.append(d)
    shorts = []
    for dia, ep, tit, gancho, perg in f.SHORTS:
        shorts.append({"id": f"S{dia:02d}", "dia_serie": dia, "data_publicacao": (ini + timedelta(days=dia - 1)).isoformat(),
                       "documentario_origem": ep, "titulo": tit, "gancho": gancho, "pergunta_final": perg,
                       "duracao_alvo_s": "30–60", "tipo": "experimento" if tit.startswith("Experimento") else "derivado"})
    plano = {"serie": f.SERIE, "gerado_em": datetime.now().isoformat(timespec="seconds"), "inicio": c["inicio"],
             "horario": c["horario_publicacao"], "documentarios": docs, "shorts": shorts}
    # preserva episódios extras criados manualmente (ex.: EP00 de demonstração)
    if episodios.ARQ_EPISODIOS.exists():
        antigo = json.loads(episodios.ARQ_EPISODIOS.read_text(encoding="utf-8"))
        ids = {d["id"] for d in docs}
        extras = [d for d in antigo.get("documentarios", []) if d["id"] not in ids]
        plano["documentarios"] = extras + docs
    episodios.ARQ_EPISODIOS.write_text(json.dumps(plano, ensure_ascii=False, indent=2), encoding="utf-8")
    for d in plano["documentarios"]:
        episodios.criar_pastas(d)
    escrever_calendario(plano)
    return plano


def escrever_calendario(plano):
    p = PASTAS["planejamento"]
    dias = {}
    for d in plano["documentarios"]:
        if d.get("dia_serie"):
            dias.setdefault(d["dia_serie"], {})["doc"] = d
    for s in plano["shorts"]:
        dias.setdefault(s["dia_serie"], {})["short"] = s
    sem = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
    linhas = [f"# Calendário — {plano['serie']['titulo']}", "", f"*{plano['serie']['subtitulo']}*", "",
              f"Início: **{plano['inicio']}** · publicação às {plano['horario']} (fuso {cfg()['calendario']['fuso']}). "
              "Datas recalculadas com `python produtora.py plano gerar` após mudar `calendario.inicio` em config.json.", "",
              "| Dia | Data | Documentário | Short |", "|---|---|---|---|"]
    rows = []
    for dia in range(1, 32):
        x = dias.get(dia, {})
        dt = date.fromisoformat(plano["inicio"]) + timedelta(days=dia - 1)
        doc = x.get("doc")
        sh = x.get("short")
        linhas.append(f"| {dia} | {dt.strftime('%d/%m')} ({sem[dt.weekday()]}) | "
                      f"{'**' + doc['id'] + '** — ' + doc['titulo_provisorio'] if doc else ''} | "
                      f"{sh['id'] + ' — ' + sh['titulo'] + ' *(de ' + sh['documentario_origem'] + ')*' if sh else ''} |")
        rows.append([dia, dt.isoformat(), doc["id"] if doc else "", doc["titulo_provisorio"] if doc else "",
                     sh["id"] if sh else "", sh["titulo"] if sh else "", sh["documentario_origem"] if sh else ""])
    linhas += ["", "## Documentários", ""]
    for d in plano["documentarios"]:
        if not d.get("dia_serie"):
            continue
        linhas += [f"### {d['id']} — {d['titulo_provisorio']}", "",
                   f"- **Ato:** {d['ato']} · **Dia:** {d['dia_serie']} ({d['data_publicacao']}) · **Duração estimada:** {d['duracao_estimada_min']} min",
                   f"- **Tema:** {d['tema']}", f"- **Objetivo:** {d['objetivo']}", f"- **Pergunta central:** {d['pergunta_central']}",
                   f"- **Relação com a série:** {d['relacao']}", f"- **Shorts derivados:** {', '.join(d['shorts'])}",
                   f"- **Pergunta para comentários:** {d['pergunta_comentarios']}", ""]
    (p / "calendario_31_dias.md").write_text("\n".join(linhas), encoding="utf-8")
    with open(p / "calendario_31_dias.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["dia", "data", "documentario", "titulo_documentario", "short", "titulo_short", "short_origem"])
        w.writerows(rows)
    hh, mm = plano["horario"].split(":")
    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//produtora//31dias//PT", "CALSCALE:GREGORIAN"]
    for r in rows:
        for tipo, tid, tit in (("Documentário", r[2], r[3]), ("Short", r[4], r[5])):
            if not tid:
                continue
            dt = r[1].replace("-", "")
            ics += ["BEGIN:VEVENT", f"UID:{tid}-{dt}@produtora", f"DTSTAMP:{datetime.now().strftime('%Y%m%dT%H%M%S')}",
                    f"DTSTART;TZID={cfg()['calendario']['fuso']}:{dt}T{hh}{mm}00",
                    f"SUMMARY:[{tipo}] {tid} — {tit}", "END:VEVENT"]
    ics.append("END:VCALENDAR")
    (p / "calendario_31_dias.ics").write_text("\r\n".join(ics), encoding="utf-8")
