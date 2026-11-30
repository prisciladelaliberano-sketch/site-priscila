"""Montagem automática do documentário: narração → linha do tempo → cenas → vídeo final + legendas."""
from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import audio, episodios, midias, render, roteiro, transcricao
from .config import BIBLIOTECA, PASTAS, RENDER_VERSAO, cfg, duracao, ffmpeg, hoje, log, n_processos, x264_args

XFADE = {"fade": "fade", "dissolver": "dissolve", "preto": "fadeblack", "deslizar": "smoothleft", "branco": "fadewhite"}


def caminho_roteiro(ep: dict) -> Path:
    return episodios.pasta(ep, "roteiros") / "roteiro.md"


def obter_transcricao(ep: dict, rot: dict, narr: Path, forcar=False, estimar=False) -> dict:
    arq = episodios.pasta(ep, "edicao") / "transcricao.json"
    if arq.exists() and not forcar:
        t = json.loads(arq.read_text(encoding="utf-8"))
        if t.get("audio") == narr.name:
            return t
    if estimar:
        return transcricao.transcricao_estimada(narr, rot, arq)
    dica = " ".join(c["narracao"] for c in rot["cenas"])
    return transcricao.transcrever(narr, arq, dica)


# ---------------------------------------------------------------- linha do tempo
def construir_linha(rot: dict, alinh: dict) -> dict:
    a_cfg = cfg()["audio"]
    por_indice = {c["indice"]: c for c in alinh["cenas"]}
    linha, partes = [], []
    offset, ini_parte, ultimo_fim_audio = 0.0, 0.0, 0.0
    capitulo_n = 0
    for ci, c in enumerate(rot["cenas"]):
        item = {"indice": ci, "id": c["id"], "nome": c["nome"], "visual": c["visual"], "capitulo": c.get("capitulo"),
                "inicio_capitulo": bool(c.get("inicio_capitulo"))}
        if c.get("inicio_capitulo"):
            capitulo_n += 1
            item["capitulo_n"] = capitulo_n
        if c["narracao"] and ci in por_indice:
            a = por_indice[ci]
            item.update({"ini": a["ini_audio"] + offset, "fim": a["fim_audio"] + offset, "narrada": True})
            ultimo_fim_audio = a["fim_audio"]
        else:  # inserção sem fala (vinheta, pausa contemplativa)
            d = c["duracao"] or (a_cfg["duracao_vinheta"] if c["visual"] == "vinheta" else 3.0)
            p = min(ultimo_fim_audio, alinh["duracao_audio"]) if linha else 0.0
            # fecha a parte de narração anterior
            if p > ini_parte:
                partes.append((ini_parte, p, ini_parte + offset))
            if linha:  # a cena anterior termina onde começa a inserção
                linha[-1]["fim"] = p + offset
            item.update({"ini": p + offset, "fim": p + offset + d, "narrada": False, "insercao": True})
            offset += d
            ini_parte = p
        linha.append(item)
    partes.append((ini_parte, alinh["duracao_audio"], ini_parte + offset))
    fim_narr = linha[-1]["fim"]
    enc = a_cfg["duracao_encerramento"]
    linha.append({"indice": -1, "id": "FIM", "nome": "Encerramento", "visual": "encerramento", "ini": fim_narr,
                  "fim": fim_narr + enc, "narrada": False, "insercao": True})
    return {"cenas": linha, "partes": partes, "total": fim_narr + enc}


def desloc_func(partes):
    def f(t):
        for a, b, o in partes:
            if a - 0.01 <= t <= b + 0.01:
                return t - a + o
        return t - partes[-1][0] + partes[-1][2]
    return f


# ---------------------------------------------------------------- tarefas de render
def _trabalho(tarefa: dict) -> dict:
    t0 = time.time()
    saida = Path(tarefa["saida"])
    if saida.exists() and saida.with_suffix(".ok").exists():
        return {"id": tarefa["id"], "cache": True, "seg": 0}
    w, h, fps = tarefa["w"], tarefa["h"], tarefa["fps"]
    crf, preset = tarefa["crf"], tarefa["preset"]
    tipo = tarefa["tipo"]
    if tipo == "animacao":
        render.render_animacao(saida, tarefa["animacao"], tarefa["dur"], w, h, fps, tarefa["params"], tarefa["semente"],
                               tarefa.get("texto_tela", ""), tarefa.get("fonte", ""), crf, preset, tarefa.get("ss"))
    elif tipo == "imagem":
        render.render_imagem(saida, Path(tarefa["midia"]), tarefa["dur"], w, h, fps, tarefa["movimento"], tarefa["semente"],
                             tarefa.get("texto_tela", ""), tarefa.get("fonte", ""), crf, preset)
    elif tipo in ("ilustracao", "quadrinhos"):
        from . import render_ilustracao as RI
        fn = RI.render_ilustracao if tipo == "ilustracao" else RI.render_quadrinhos
        fn(saida, tarefa["params"], tarefa["dur"], w, h, fps, tarefa["semente"], Path(tarefa["cache_ilu"]),
           tarefa.get("texto_tela", ""), tarefa.get("fonte", ""), crf, preset)
    elif tipo == "video":
        render.render_video(saida, Path(tarefa["midia"]), tarefa["dur"], w, h, fps, float(tarefa.get("inicio_midia", 0)),
                            tarefa.get("texto_tela", ""), tarefa.get("fonte", ""), crf, preset)
    saida.with_suffix(".ok").write_text("ok")
    return {"id": tarefa["id"], "cache": False, "seg": round(time.time() - t0, 1)}


def tarefa_da_cena(c: dict, item: dict, dur: float, w: int, h: int, fps: int, pasta_midia: Path, pasta_seg: Path,
                   crf: int, preset: str, ss: int, semente: int, sufixo="") -> dict:
    base = {"id": item["id"], "dur": round(dur, 3), "w": w, "h": h, "fps": fps, "crf": crf, "preset": preset, "ss": ss,
            "semente": semente, "texto_tela": c.get("texto_tela", "") if c else "", "fonte": c.get("fonte", "") if c else ""}
    visual = item["visual"]
    params = dict(c.get("params", {})) if c else {}
    nota = ""
    if visual in ("vinheta", "encerramento"):
        base.update(tipo="animacao", animacao=visual, params=params, texto_tela="", fonte="")
    elif visual == "capitulo":
        params.setdefault("numero", f"{item.get('capitulo_n', ''):02d}" if item.get("capitulo_n") else "")
        params.setdefault("titulo", item.get("capitulo") or c.get("texto_tela", ""))
        base.update(tipo="animacao", animacao="capitulo", params=params, texto_tela="")
    elif visual == "texto":
        base.update(tipo="animacao", animacao="texto", params=params)
    elif visual in ("ilustracao", "quadrinhos"):
        base.update(tipo=visual, params=params, cache_ilu=str(CACHE_ILU))
    elif visual in ("broll", "imagem"):
        m = midias.resolver(c, pasta_midia)
        if m is None:
            params.setdefault("palavra", params.get("palavra", ""))
            base.update(tipo="animacao", animacao=c.get("animacao_substituta", "atmosfera"), params=params)
            nota = f"mídia ausente (busca: {c.get('busca', '-')}) → animação atmosférica"
        elif midias.eh_video(m):
            base.update(tipo="video", midia=str(m), inicio_midia=c.get("inicio_midia", 0), mtime=m.stat().st_mtime)
        else:
            mov = c.get("movimento") or render.MOVIMENTOS[semente % len(render.MOVIMENTOS)]
            base.update(tipo="imagem", midia=str(m), movimento=mov, mtime=m.stat().st_mtime)
    else:  # animacao
        base.update(tipo="animacao", animacao=c.get("animacao", "atmosfera"), params=params)
    base["versao_render"] = RENDER_VERSAO
    chave = hashlib.sha1(json.dumps(base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    base["saida"] = str(pasta_seg / f"{item['id']}{sufixo}_{chave}.mp4")
    base["nota"] = nota
    return base


CACHE_ILU = PASTAS["animacoes"] / "_ilustracoes_cache"


def preparar_ilustracoes(tarefas: list):
    """Desenha (uma vez, num só navegador) as camadas de todas as cenas ilustradas antes do render paralelo."""
    ilus = [t for t in tarefas if t.get("tipo") in ("ilustracao", "quadrinhos")]
    if not ilus:
        return
    from . import ilustracoes as I, render_ilustracao as RI
    CACHE_ILU.mkdir(parents=True, exist_ok=True)
    r = I.Renderizador()
    try:
        for t in ilus:
            if t["tipo"] == "ilustracao":
                RI.camadas(RI.spec_da_cena(t["params"]), CACHE_ILU, r)
            else:
                for bloco in str(t["params"].get("paineis", "")).split("||"):
                    pt = [x.strip() for x in bloco.split("/")]
                    if pt and pt[0]:
                        RI.camadas(RI.spec_da_cena({"cenario": pt[0], "pose": pt[1] if len(pt) > 1 else "em_pe",
                                                    "expressao": pt[2] if len(pt) > 2 else "neutra",
                                                    "extras": (pt[3] if len(pt) > 3 else "").replace("+", "|")}), CACHE_ILU, r)
    finally:
        r.fechar()
    log(f"Ilustrações desenhadas/em cache: {len(ilus)} cenas")


def renderizar_tarefas(tarefas: list):
    preparar_ilustracoes(tarefas)
    pendentes = [t for t in tarefas if not (Path(t["saida"]).exists() and Path(t["saida"]).with_suffix(".ok").exists())]
    log(f"{len(tarefas)} segmentos ({len(tarefas) - len(pendentes)} em cache, {len(pendentes)} a renderizar, "
        f"{n_processos()} processos)")
    if not pendentes:
        return
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=n_processos()) as ex:
        futs = {ex.submit(_trabalho, t): t for t in pendentes}
        for k, f in enumerate(as_completed(futs), 1):
            r = f.result()
            log(f"  [{k}/{len(pendentes)}] cena {r['id']} pronta em {r['seg']} s")
    log(f"Segmentos renderizados em {time.time() - t0:.0f} s")


def concatenar(segs: list, transicoes: list, saida_video: Path, audio_wav: Path | None, w, h, fps, crf, preset,
               legendas_ass: Path | None = None, maxrate: str = "12M"):
    """segs = [(arquivo, duração)]; transicoes[i] = (tipo, dur) entre seg i-1 e i."""
    entradas, filtros = [], []
    for k, (arq, _) in enumerate(segs):
        entradas += ["-i", str(arq)]
        filtros.append(f"[{k}:v]settb=AVTB,fps={fps},format=yuv420p,setsar=1[s{k}]")
    atual, T = "s0", segs[0][1]
    for k in range(1, len(segs)):
        tipo, d = transicoes[k]
        nome = f"x{k}"
        if tipo == "corte" or d <= 0:
            filtros.append(f"[{atual}][s{k}]concat=n=2:v=1:a=0[{nome}]")
            T += segs[k][1]
        else:
            filtros.append(f"[{atual}][s{k}]xfade=transition={XFADE.get(tipo, 'fade')}:duration={d:.3f}:offset={T - d:.3f}[{nome}]")
            T += segs[k][1] - d
        atual = nome
    if legendas_ass:
        from .config import FONTES
        caminho = str(legendas_ass).replace("\\", "/").replace(":", "\\:")
        fontes = str(FONTES).replace("\\", "/").replace(":", "\\:")
        filtros.append(f"[{atual}]ass='{caminho}':fontsdir='{fontes}'[leg]")
        atual = "leg"
    args = entradas
    if audio_wav:
        args += ["-i", str(audio_wav)]
    args += ["-filter_complex", ";".join(filtros), "-map", f"[{atual}]"]
    if audio_wav:
        args += ["-map", f"{len(segs)}:a", "-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    args += x264_args(crf, preset, fps, maxrate) + ["-shortest", str(saida_video)]
    ffmpeg(args)
    return T


# ---------------------------------------------------------------- principal
PAUSA_ENTRE_CENAS = 0.7


def alinhamento_estimado(rot: dict) -> dict:
    """Sem narração: tempo de cada cena estimado pelo roteiro (~145 palavras/min + pausa)."""
    cenas, t = [], 0.0
    for ci, c in enumerate(rot["cenas"]):
        if not c["narracao"]:
            continue
        d = max(3.0, c["n_palavras"] / roteiro.PALAVRAS_POR_MINUTO * 60 + PAUSA_ENTRE_CENAS)
        cenas.append({"indice": ci, "id": c["id"], "ini_audio": round(t, 3), "fim_audio": round(t + d, 3)})
        t += d
    return {"taxa_correspondencia": None, "duracao_audio": round(t, 3), "cenas": cenas, "estimado": True}


def guia_narracao(ep, rot, linha, saida_video: Path):
    """Guia com minutagem para gravar acompanhando o vídeo sem narração (MD + SRT para exibir no player)."""
    def tc(x):
        return f"{int(x // 60)}:{x % 60:04.1f}"
    md = [f"# Guia de narração — {ep['id']}: {rot['meta'].get('titulo', ep['titulo_provisorio'])}", "",
          f"Vídeo: `{saida_video.name}` · duração {tc(linha['total'])}", "",
          "Assista ao vídeo e leia cada trecho no intervalo indicado (ritmo calmo, ~145 palavras/min).",
          "Não precisa acertar o tempo exato: depois de gravar, rode **Montar documentário final** e o sistema",
          "reajusta os cortes à sua voz real.", "", "| Tempo | Cena | Narração |", "|---|---|---|"]
    srt, n = [], 0
    for it in linha["cenas"]:
        if it["indice"] < 0:
            continue
        c = rot["cenas"][it["indice"]]
        if not c["narracao"]:
            md.append(f"| {tc(it['ini'])}–{tc(it['fim'])} | {c['id']} | *({c['visual']} — sem fala)* |")
            continue
        md.append(f"| {tc(it['ini'])}–{tc(it['fim'])} | {c['id']} | {c['narracao']} |")
        n += 1
        srt += [str(n), f"{transcricao._fmt(it['ini'])} --> {transcricao._fmt(it['fim'] - 0.1)}", f"[{c['id']}] {c['narracao']}", ""]
    pasta = episodios.pasta(ep, "narracoes")
    (pasta / "GUIA_DE_NARRACAO.md").write_text("\n".join(md), encoding="utf-8")
    saida_video.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    return pasta / "GUIA_DE_NARRACAO.md"


def montar(ep_id: str, rascunho=False, estimar=False, retranscrever=False, sem_narracao=False, ate_cena=None) -> Path:
    t_ini = time.time()
    ep = episodios.obter(ep_id)
    episodios.criar_pastas(ep)
    rot = roteiro.ler(caminho_roteiro(ep))
    if ate_cena:  # montagem parcial (ex.: primeira parte gravada)
        ids = [c["id"] for c in rot["cenas"]]
        alvo = str(ate_cena).zfill(2)
        if alvo not in ids:
            raise SystemExit(f"Cena {alvo} não existe no roteiro.")
        rot["cenas"] = rot["cenas"][:ids.index(alvo) + 1]
        log(f"Montagem PARCIAL: cenas {ids[0]} a {alvo}")
    ed = episodios.pasta(ep, "edicao")
    if sem_narracao:
        narr, trans = None, {"segmentos": [], "modelo": "sem narração"}
        alinh = alinhamento_estimado(rot)
        log(f"Modo SEM NARRAÇÃO: tempos estimados pelo roteiro ({alinh['duracao_audio'] / 60:.1f} min de fala prevista)")
    else:
        narr = episodios.narracao(ep)
        if narr is None:
            raise SystemExit(f"Nenhuma narração em {episodios.pasta(ep, 'narracoes')}. Grave e salve o áudio lá "
                             f"(ou use --sem-narracao para gerar só as imagens).")
        episodios.avancar_status(ep["id"], "Em edição", "montagem iniciada")
        trans = obter_transcricao(ep, rot, narr, retranscrever, estimar)
        alinh = transcricao.alinhar(rot, trans)
        (ed / "alinhamento.json").write_text(json.dumps(alinh, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"Correspondência roteiro↔narração: {alinh['taxa_correspondencia'] * 100:.0f}%")
    linha = construir_linha(rot, alinh)
    if ate_cena:  # sem encerramento no trecho parcial
        linha["cenas"] = [c for c in linha["cenas"] if c["id"] != "FIM"]
        linha["total"] = linha["cenas"][-1]["fim"]

    ex = cfg()["exportacao"]
    W, H, fps = ex["documentario"]["largura"], ex["documentario"]["altura"], ex["documentario"]["fps"]
    crf_i, preset_i, ss = ex["intermediario"]["crf"], ex["intermediario"]["preset"], ex["supersampling_animacoes"]
    crf_f, preset_f = ex["documentario"]["crf"], ex["documentario"]["preset"]
    if rascunho:
        e = ex["rascunho"]["escala"]
        W, H = int(W * e) // 2 * 2, int(H * e) // 2 * 2
        crf_i = crf_f = ex["rascunho"]["crf"]
        preset_i = preset_f = ex["rascunho"]["preset"]
        ss = 1
    pasta_seg = ed / ("segmentos_rascunho" if rascunho else "segmentos")
    pasta_seg.mkdir(exist_ok=True)
    pasta_midia = episodios.pasta(ep, "midias")

    tcfg = cfg()["transicoes"]
    itens = linha["cenas"]
    trans_lista = [("corte", 0.0)]
    for k in range(1, len(itens)):
        c = rot["cenas"][itens[k]["indice"]] if itens[k]["indice"] >= 0 else {}
        tipo = (c.get("transicao") if c else None) or ("preto" if itens[k]["visual"] in ("vinheta", "encerramento") or
                                                          itens[k - 1]["visual"] == "vinheta" else tcfg["padrao"])
        trans_lista.append((tipo, 0.0 if tipo == "corte" else tcfg["duracao"]))
    tarefas = []
    for k, it in enumerate(itens):
        d_in = trans_lista[k][1] / 2 if k > 0 else 0
        d_out = trans_lista[k + 1][1] / 2 if k + 1 < len(itens) else 0
        dur = (it["fim"] - it["ini"]) + d_in + d_out
        c = rot["cenas"][it["indice"]] if it["indice"] >= 0 else {}
        t = tarefa_da_cena(c, it, dur, W, H, fps, pasta_midia, pasta_seg, crf_i, preset_i, ss, semente=k * 7 + 1)
        it["render"] = {k2: t.get(k2) for k2 in ("tipo", "animacao", "midia", "movimento", "saida", "nota")}
        it["transicao_entrada"] = trans_lista[k][0]
        if t.get("midia"):
            it["midia_registro"] = midias.info(Path(t["midia"]))
        tarefas.append(t)
    for t in tarefas:
        if t["nota"]:
            log(f"  ⚠ cena {t['id']}: {t['nota']}")
    renderizar_tarefas(tarefas)

    # ---------------- áudio
    log("Tratando narração e montando a mixagem…")
    audio.garantir_biblioteca()
    narr_linha = ed / "narracao_linha.wav"
    if sem_narracao:
        narr_linha = ed / "silencio_linha.wav"
        ffmpeg(["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{linha['total']:.3f}", str(narr_linha)])
    else:
        narr_proc = ed / "narracao_tratada.wav"
        if not narr_proc.exists() or narr_proc.stat().st_mtime < narr.stat().st_mtime:
            audio.tratar_narracao(narr, narr_proc)
        audio.montar_linha_narracao(narr_proc, linha["partes"], linha["total"], narr_linha)
    humor = rot["meta"].get("trilha", "contemplativo")
    if humor.startswith("arquivo:"):
        trilha = BIBLIOTECA / "musica" / humor.split(":", 1)[1].strip()
    else:
        trilha = ed / f"trilha_{humor}.wav"
        if not trilha.exists() or duracao(trilha) < linha["total"] - 0.5:
            log(f"Compondo trilha original ({humor}, {linha['total']:.0f} s)…")
            audio.gerar_trilha(trilha, linha["total"] + 1, humor, semente=int(ep["numero"]))
    mudos, extras, sfx = [], [], []
    a_cfg = cfg()["audio"]
    for it in itens:
        c = rot["cenas"][it["indice"]] if it["indice"] >= 0 else {}
        if it["visual"] == "vinheta":
            mudos.append((it["ini"], it["fim"]))
            va = BIBLIOTECA / "sfx" / "vinheta.wav"
            if not va.exists():
                audio.gerar_audio_vinheta(va, a_cfg["duracao_vinheta"])
            extras.append((va, it["ini"], -3))
        if c and c.get("trilha", "").lower() == "silencio":
            mudos.append((it["ini"], it["fim"]))
        if c and c.get("som"):
            for s in c["som"].replace(",", " ").split():
                arq = BIBLIOTECA / "sfx" / f"{s.strip()}.wav"
                if arq.exists():
                    sfx.append((arq, max(0, it["ini"] - (0.5 if s == "whoosh" else 0)), a_cfg["sfx_db"]))
    mix = ed / ("mix_sem_narracao.wav" if sem_narracao else ("mix_rascunho.wav" if rascunho else "mix_final.wav"))
    audio.mixar(narr_linha, trilha, linha["total"], mix, sfx, mudos, extras)

    # ---------------- vídeo final
    fin = episodios.pasta(ep, "finalizados")
    pref = (f"{ep['id']}_{ep['slug']}" + ("_SEM_NARRACAO" if sem_narracao else "") +
            (f"_PARTE_ate_cena{str(ate_cena).zfill(2)}" if ate_cena else "") + ("_RASCUNHO" if rascunho else ""))
    v = episodios.proxima_versao(fin, pref)
    saida = fin / f"{pref}_v{v:03d}_{hoje()}.mp4"
    segs = [(Path(t["saida"]), t["dur"]) for t in tarefas]
    log(f"Montando vídeo final ({len(segs)} cenas, {W}x{H}, {linha['total'] / 60:.1f} min)…")
    T = concatenar(segs, trans_lista, saida, mix, W, H, fps, crf_f, preset_f)

    if sem_narracao:
        g = guia_narracao(ep, rot, linha, saida)
        (ed / "timeline_sem_narracao.json").write_text(json.dumps({"episodio": ep["id"], "video": saida.name, "estimado": True,
            "duracao_total": round(linha["total"], 2), "cenas": linha["cenas"], "resolucao": [W, H], "fps": fps},
            ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        log(f"✔ Vídeo sem narração pronto: {saida}  ({time.time() - t_ini:.0f} s)")
        log(f"✔ Guia de narração com minutagem: {g}")
        return saida

    # ---------------- legendas
    desl = desloc_func(linha["partes"])
    blocos = transcricao.blocos_legenda(transcricao.palavras_corrigidas(rot, trans), desl)
    leg = episodios.pasta(ep, "legendas")
    nome_leg = f"{ep['id']}_{ep['slug']}" + (f"_PARTE_ate_cena{str(ate_cena).zfill(2)}" if ate_cena else "")
    transcricao.salvar_srt(blocos, leg / f"{nome_leg}.pt-BR.srt")
    transcricao.salvar_vtt(blocos, leg / f"{nome_leg}.pt-BR.vtt")

    caps = []
    for it in itens:
        if it.get("inicio_capitulo"):
            caps.append({"tempo": round(it["ini"], 2), "titulo": it["capitulo"]})
    if caps and caps[0]["tempo"] > 0.5:
        caps.insert(0, {"tempo": 0.0, "titulo": "Abertura"})
    elif caps:
        caps[0]["tempo"] = 0.0
    projeto = {"episodio": ep["id"], "gerado_em": hoje(), "rascunho": rascunho, "video": saida.name,
               "resolucao": [W, H], "fps": fps, "duracao_total": round(linha["total"], 2), "duracao_concat": round(T, 2),
               "narracao": narr.name, "taxa_correspondencia": alinh["taxa_correspondencia"],
               "transcricao_modelo": trans.get("modelo"), "partes_narracao": linha["partes"], "capitulos": caps,
               "cenas": itens, "trilha": str(trilha.name), "efeitos": [(Path(a).name, round(i, 2)) for a, i, _ in sfx]}
    (ed / ("timeline_parcial.json" if ate_cena else ("timeline_rascunho.json" if rascunho else "timeline.json"))).write_text(
        json.dumps(projeto, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if not rascunho and not ate_cena:
        episodios.avancar_status(ep["id"], "Aguardando revisão", f"render {saida.name}")
    log(f"✔ Documentário pronto: {saida}  ({time.time() - t_ini:.0f} s)")
    return saida
