"""Shorts automáticos (9:16) com edição própria — não é um recorte do vídeo horizontal.

Fluxo: sugerir (pontua trechos) → aprovar/reprovar (painel ou CLI) → renderizar (só aprovados).
Cada Short: cenas re-renderizadas em layout vertical a partir das fontes originais, gancho nos
primeiros segundos, legendas palavra a palavra com destaques, barra de progresso, identidade da série
e cartela final com pergunta.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import audio, episodios, montagem, roteiro, transcricao
from .config import FONTES, cfg, ffmpeg, hoje, log, rgb

PALAVRAS_GANCHO = ("estudo", "pesquisa", "cérebro", "atenção", "experimento", "cientistas", "pesquisadores", "dados",
                   "metanálise", "replicação", "por que", "você")


def _arquivos(ep):
    ed = episodios.pasta(ep, "edicao")
    trans = json.loads((ed / "transcricao.json").read_text(encoding="utf-8"))
    alinh = json.loads((ed / "alinhamento.json").read_text(encoding="utf-8"))
    rot = roteiro.ler(montagem.caminho_roteiro(ep))
    return ed, trans, alinh, rot


def _arq_cands(ep):
    return episodios.pasta(ep, "shorts") / "candidatos.json"


def _plano_shorts(ep_id):
    return [s for s in episodios.plano().get("shorts", []) if s["documentario_origem"] == ep_id]


def sugerir(ep_id: str, *_):
    ep = episodios.obter(ep_id)
    ed, trans, alinh, rot = _arquivos(ep)
    cenas = alinh["cenas"]
    cands = []
    for i in range(len(cenas)):
        for j in range(i, len(cenas)):
            a0, a1 = cenas[i]["ini_audio"], cenas[j]["fim_audio"]
            dur = a1 - a0
            if dur > 62:
                break
            if dur < 24:
                continue
            idx = [cenas[k]["indice"] for k in range(i, j + 1)]
            txt = " ".join(rot["cenas"][k]["narracao"] for k in idx)
            primeira = re.split(r"(?<=[.?!])\s", txt.strip())[0]
            pts, motivos = 0.0, []
            if any(rot["cenas"][k]["short"] for k in idx):
                pts += 3; motivos.append("marcado no roteiro (short: sim)")
            if "?" in primeira:
                pts += 2; motivos.append("abre com pergunta")
            nums = re.findall(r"\d+", txt)
            if nums:
                pts += min(2, len(nums)) * 0.7; motivos.append("contém dado numérico")
            if any(p in txt.lower() for p in PALAVRAS_GANCHO):
                pts += 1; motivos.append("vocabulário de curiosidade/ciência")
            if txt.strip().endswith((".", "?", "!")):
                pts += 0.5
            if any(rot["cenas"][k]["visual"] == "animacao" for k in idx):
                pts += 0.5; motivos.append("tem animação própria")
            pts -= abs(dur - 45) / 20
            cands.append({"cenas": [cenas[k]["id"] for k in range(i, j + 1)], "indices": idx, "ini_audio": round(a0, 2),
                          "fim_audio": round(a1, 2), "duracao": round(dur, 1), "texto": txt, "pontuacao": round(pts, 2),
                          "motivos": motivos})
    cands.sort(key=lambda c: -c["pontuacao"])
    escolhidos = []
    for c in cands:  # seleção gulosa sem sobreposição
        if all(c["fim_audio"] <= e["ini_audio"] + 3 or c["ini_audio"] >= e["fim_audio"] - 3 for e in escolhidos):
            escolhidos.append(c)
        if len(escolhidos) >= 5:
            break
    escolhidos.sort(key=lambda c: c["ini_audio"])
    plano = _plano_shorts(ep["id"])
    for n, c in enumerate(escolhidos, 1):
        c["n"] = n
        c["status"] = "pendente"
        ps = plano[n - 1] if n - 1 < len(plano) else None
        c["short_plano"] = ps["id"] if ps else ""
        c["titulo"] = ps["titulo"] if ps else re.split(r"(?<=[.?!])\s", c["texto"])[0][:70]
        c["gancho"] = ps["gancho"] if ps else c["titulo"]
        c["pergunta"] = ps["pergunta_final"] if ps else ep.get("pergunta_comentarios", "O que você acha?").split("?")[0] + "?"
        c["dia"] = ps["dia_serie"] if ps else None
    out = {"episodio": ep["id"], "gerado_em": hoje(), "candidatos": escolhidos}
    _arq_cands(ep).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Candidatos a Shorts — {ep['id']}", "", "Aprove no painel ou com `python produtora.py shorts aprovar "
          f"{ep['id']} <n>`.", ""]
    for c in escolhidos:
        md += [f"## {c['n']}. {c['titulo']}  ({c['duracao']} s, pontuação {c['pontuacao']})", f"- Cenas: {', '.join(c['cenas'])}",
               f"- Motivos: {', '.join(c['motivos']) or '—'}", f"- Gancho: {c['gancho']}", f"- Pergunta final: {c['pergunta']}",
               f"- Texto: {c['texto']}", ""]
    (episodios.pasta(ep, "shorts") / "candidatos.md").write_text("\n".join(md), encoding="utf-8")
    log(f"✔ {len(escolhidos)} candidatos a Short sugeridos (aguardando aprovação)")
    return escolhidos


def _mudar(ep_id, ids, status):
    ep = episodios.obter(ep_id)
    arq = _arq_cands(ep)
    d = json.loads(arq.read_text(encoding="utf-8"))
    for c in d["candidatos"]:
        if str(c["n"]) in [str(i) for i in ids]:
            c["status"] = status
    arq.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    episodios.registrar_aprovacao(ep["id"], "shorts", [c["n"] for c in d["candidatos"] if c["status"] == "aprovado"])
    log(f"Candidatos {', '.join(map(str, ids))} → {status}")


def aprovar(ep_id, *ids):
    _mudar(ep_id, ids, "aprovado")


def reprovar(ep_id, *ids):
    _mudar(ep_id, ids, "reprovado")


def listar(ep_id, *_):
    d = json.loads(_arq_cands(episodios.obter(ep_id)).read_text(encoding="utf-8"))
    for c in d["candidatos"]:
        print(f"{c['n']}. [{c['status']}] {c['duracao']:>5}s  {c['titulo']}")


# ---------------------------------------------------------------- legendas ASS (estilo Shorts)
def _ass_cor(nome, alpha=0):
    r, g, b = rgb(nome)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def _ass_t(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def gerar_ass(ws: list, saida: Path, W: int, H: int, gancho: str, rotulo: str, total: float, fim_fala: float,
              destaques: set):
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,Inter,74,{_ass_cor('creme')},{_ass_cor('creme')},{_ass_cor('marrom_noite', 0x30)},{_ass_cor('marrom_noite', 0x60)},-1,0,0,0,100,100,0,0,1,5,2,5,80,80,0,1
Style: Gancho,Playfair Display,82,{_ass_cor('creme')},{_ass_cor('creme')},{_ass_cor('bordo_escuro', 0x00)},{_ass_cor('bordo', 0x10)},-1,0,0,0,100,100,0,0,3,26,0,8,90,90,260,1
Style: Rotulo,Inter,34,{_ass_cor('creme_escuro')},{_ass_cor('creme')},{_ass_cor('marrom_noite', 0x80)},{_ass_cor('marrom_noite', 0xFF)},-1,0,0,0,100,100,6,0,1,2,0,8,60,60,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # barra de progresso (retenção): retângulo revelado por \clip animado ao longo do Short
    ms = int(total * 1000)
    ev.append(f"Dialogue: 4,{_ass_t(0)},{_ass_t(total)},Rotulo,,0,0,0,,{{\\an7\\pos(0,0)\\bord0\\shad0\\c{_ass_cor('bordo_claro')}"
              f"\\clip(0,0,0,12)\\t(0,{ms},\\clip(0,0,{W},12))\\p1}}m 0 0 l {W} 0 {W} 12 0 12{{\\p0}}")
    if rotulo:
        ev.append(f"Dialogue: 2,{_ass_t(0)},{_ass_t(fim_fala)},Rotulo,,0,0,0,,{{\\fad(300,300)}}{rotulo.upper()}")
    if gancho:
        linhas, atual_l = [], ""
        for pal in gancho.split():
            if len(atual_l) + len(pal) + 1 > 20 and atual_l:
                linhas.append(atual_l)
                atual_l = pal
            else:
                atual_l = (atual_l + " " + pal).strip()
        linhas.append(atual_l)
        gancho = "\\N".join(linhas)
        ev.append(f"Dialogue: 3,{_ass_t(0.05)},{_ass_t(2.6)},Gancho,,0,0,0,,{{\\fad(150,350)\\fscx96\\fscy96\\t(0,250,\\fscx100\\fscy100)}}{gancho}")
    # legendas em grupos de até 3 palavras; palavra atual destacada
    grupos, atual = [], []
    for w in ws:
        atual.append(w)
        if len(atual) >= 3 or w["p"].endswith((".", "?", "!", ",")):
            grupos.append(atual)
            atual = []
    if atual:
        grupos.append(atual)
    hl, dest_cor = _ass_cor("bordo_claro"), _ass_cor("ouro")
    for gi, g in enumerate(grupos):
        fim_g = grupos[gi + 1][0]["ini"] if gi + 1 < len(grupos) else min(fim_fala, g[-1]["fim"] + 0.4)
        for i, w in enumerate(g):
            ini = max(w["ini"], 2.6) if gi == 0 and w["ini"] < 2.6 and gancho else w["ini"]
            fim = g[i + 1]["ini"] if i + 1 < len(g) else fim_g
            if fim <= ini:
                continue
            partes = []
            for k, x in enumerate(g):
                p = x["p"].replace("{", "").replace("}", "")
                limpo = roteiro.normalizar(p)
                if k == i:
                    partes.append(f"{{\\c{hl}\\fscx108\\fscy108}}{p}{{\\r}}")
                elif limpo in destaques or re.search(r"\d", p):
                    partes.append(f"{{\\c{dest_cor}}}{p}{{\\r}}")
                else:
                    partes.append(p)
            ev.append(f"Dialogue: 1,{_ass_t(ini)},{_ass_t(fim)},Leg,,0,0,0,,{{\\pos({W // 2},{int(H * 0.72)})}}{' '.join(partes)}")
    saida.write_text(cab + "\n".join(ev) + "\n", encoding="utf-8")


def renderizar(ep_id: str, *_):
    ep = episodios.obter(ep_id)
    ed, trans, alinh, rot = _arquivos(ep)
    d = json.loads(_arq_cands(ep).read_text(encoding="utf-8"))
    aprovados = [c for c in d["candidatos"] if c["status"] == "aprovado"]
    if not aprovados:
        raise SystemExit("Nenhum candidato aprovado. Use: shorts aprovar EP n")
    ex = cfg()["exportacao"]
    W, H, fps = ex["short"]["largura"], ex["short"]["altura"], ex["short"]["fps"]
    crf_i, preset_i, ss = ex["intermediario"]["crf"], ex["intermediario"]["preset"], ex["supersampling_animacoes"]
    pasta_sh = episodios.pasta(ep, "shorts")
    pasta_seg = ed / "segmentos_shorts"
    pasta_seg.mkdir(exist_ok=True)
    narr_proc = ed / "narracao_tratada.wav"
    if not narr_proc.exists():
        audio.tratar_narracao(episodios.narracao(ep), narr_proc)
    audio.garantir_biblioteca()
    feitos = []
    por_id = {c["id"]: c for c in alinh["cenas"]}
    for c in aprovados:
        a0, a1 = c["ini_audio"], c["fim_audio"]
        fim_fala = a1 - a0
        dur_final = 3.6
        total = fim_fala + dur_final
        itens, trans_l = [], []
        for k, cid in enumerate(c["cenas"]):
            al = por_id[cid]
            ini, fim = max(0, al["ini_audio"] - a0), min(fim_fala, al["fim_audio"] - a0)
            itens.append({"id": cid, "indice": al["indice"], "visual": rot["cenas"][al["indice"]]["visual"], "ini": ini, "fim": fim,
                          "capitulo": rot["cenas"][al["indice"]].get("capitulo")})
        itens.append({"id": "Q", "indice": -1, "visual": "animacao", "ini": fim_fala, "fim": total})
        tarefas = []
        for k, it in enumerate(itens):
            d_in = 0.15 if k > 0 else 0
            d_out = 0.15 if k + 1 < len(itens) else 0
            dur = it["fim"] - it["ini"] + d_in + d_out
            if it["id"] == "Q":
                cena = {"params": {"pergunta": c["pergunta"], "kicker": "comente"}, "animacao": "pergunta"}
            else:
                cena = dict(rot["cenas"][it["indice"]])
                if cena["visual"] == "vinheta":
                    cena = {"visual": "animacao", "animacao": "atmosfera", "params": {}}
            t = montagem.tarefa_da_cena(cena, it, dur, W, H, fps, episodios.pasta(ep, "midias"), pasta_seg, crf_i, preset_i,
                                        ss, semente=k * 5 + 3 + c["n"], sufixo="_v")
            tarefas.append(t)
            trans_l.append(("fade", 0.3) if k > 0 else ("corte", 0))
        montagem.renderizar_tarefas(tarefas)
        # palavras do trecho
        ws = [dict(w, ini=w["ini"] - a0, fim=w["fim"] - a0) for w in transcricao.palavras(trans)
              if w["ini"] >= a0 - 0.05 and w["fim"] <= a1 + 0.3]
        destaques = set()
        for i in c["indices"]:
            for x in rot["cenas"][i].get("destaques", "").split(","):
                if x.strip():
                    destaques.add(roteiro.normalizar(x.strip()))
        rotulo = f"{cfg()['canal']['serie']}" + (f"  ·  dia {c['dia']}" if c.get("dia") else "")
        ass = pasta_seg / f"short_{c['n']}.ass"
        gerar_ass(ws, ass, W, H, c["gancho"], rotulo, total, fim_fala, destaques)
        # áudio
        linha = pasta_seg / f"short_{c['n']}_narr.wav"
        audio.montar_linha_narracao(narr_proc, [(a0, a1, 0.0)], total, linha)
        trilha = pasta_seg / "trilha_short.wav"
        if not trilha.exists():
            audio.gerar_trilha(trilha, 75, "contemplativo", semente=99)
        mix = pasta_seg / f"short_{c['n']}_mix.wav"
        from .config import BIBLIOTECA
        audio.mixar(linha, trilha, total, mix, [(BIBLIOTECA / "sfx" / "whoosh.wav", 0.0, -12),
                                               (BIBLIOTECA / "sfx" / "impacto.wav", fim_fala, -14)], [], [])
        nome = (c.get("short_plano") or f"{ep['id']}_short{c['n']}")
        slug = re.sub(r"[^a-z0-9]+", "-", roteiro.normalizar(c["titulo"]))[:40].strip("-")
        pref = f"{nome}_{slug}"
        v = episodios.proxima_versao(pasta_sh, pref)
        saida = pasta_sh / f"{pref}_v{v:03d}_{hoje()}.mp4"
        segs = [(Path(t["saida"]), t["dur"]) for t in tarefas]
        log(f"Montando Short {c['n']} ({total:.0f} s)…")
        montagem.concatenar(segs, trans_l, saida, mix, W, H, fps, ex["short"]["crf"], ex["short"]["preset"], legendas_ass=ass, maxrate="10M")
        # legenda SRT do short (para upload)
        blocos = transcricao.blocos_legenda(ws, lambda t: t, max_chars=32, max_dur=3.5)
        transcricao.salvar_srt(blocos, saida.with_suffix(".srt"))
        c["arquivo"] = saida.name
        c["status_render"] = "renderizado"
        feitos.append(saida)
        log(f"✔ Short pronto: {saida.name}")
    _arq_cands(ep).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return feitos
