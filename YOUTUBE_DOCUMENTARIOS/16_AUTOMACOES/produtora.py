#!/usr/bin/env python3
"""PRODUTORA — central de comandos. Use: python produtora.py <comando> [opções]

Comandos principais (detalhes: python produtora.py <comando> -h)
  diagnostico                    verifica o computador e as ferramentas
  painel                         abre o painel de controle no navegador (http://127.0.0.1:8765)
  vigiar                         observa a pasta de narrações e processa áudios novos
  plano gerar                    (re)gera episódios, calendário 31 dias (MD/CSV/ICS) e pastas
  status [EP] [--definir S]      mostra/define o status dos episódios
  referencias verificar EP       confere DOIs no Crossref e baixa resumos (OpenAlex)
  roteiro verificar EP           checagem editorial (sensacionalismo, evidências, estrutura)
  storyboard EP                  gera storyboard visual (HTML) com quadros reais das animações
  midias buscar EP               baixa b-roll gratuito do Pexels (requer PEXELS_API_KEY gratuita)
  midias registrar EP ARQ ...    registra origem/licença de uma mídia adicionada manualmente
  transcrever EP                 transcreve a narração com Whisper local
  montar EP [--rascunho]         monta o documentário completo (rascunho = 960x540 rápido)
  montar EP --sem-narracao       só as imagens (para narrar depois) + guia de narração cronometrado
  shorts sugerir EP              sugere trechos para Shorts (aguardam aprovação)
  shorts aprovar EP 1 3          aprova candidatos
  shorts renderizar EP           renderiza Shorts aprovados (9:16, edição própria)
  thumbnails EP                  gera 3 conceitos de thumbnail + SVG editáveis
  seo EP                         gera títulos, descrição, capítulos, tags, comentário fixado
  qa EP                          verificação técnica de qualidade do vídeo final
  aprovar EP                     marca o episódio como Aprovado (exige QA sem erros)
  youtube autorizar | publicar EP [--simular | --confirmar "PUBLICAR EP01"]
  identidade                     gera vinheta, encerramento, logo e exemplos do manual
  demo                           teste completo com materiais de demonstração (não publica nada)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="produtora", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("diagnostico")
    p = sub.add_parser("painel"); p.add_argument("--porta", type=int); p.add_argument("--sem-vigia", action="store_true")
    p.add_argument("--nao-abrir", action="store_true")
    p = sub.add_parser("vigiar"); p.add_argument("--renderizar", action="store_true", help="também monta o vídeo (pesado)")
    p.add_argument("--uma-vez", action="store_true")
    p = sub.add_parser("plano"); p.add_argument("acao", choices=["gerar"])
    p = sub.add_parser("status"); p.add_argument("ep", nargs="?"); p.add_argument("--definir"); p.add_argument("--nota", default="")
    p = sub.add_parser("referencias"); p.add_argument("acao", choices=["verificar"]); p.add_argument("ep")
    p = sub.add_parser("roteiro"); p.add_argument("acao", choices=["verificar"]); p.add_argument("ep")
    p = sub.add_parser("storyboard"); p.add_argument("ep")
    p = sub.add_parser("midias"); p.add_argument("acao", choices=["buscar", "registrar", "listar"]); p.add_argument("ep")
    p.add_argument("arquivo", nargs="?"); p.add_argument("--cena", default=""); p.add_argument("--origem", default="")
    p.add_argument("--licenca", default=""); p.add_argument("--autor", default=""); p.add_argument("--url", default="")
    p.add_argument("--vertical", action="store_true")
    p = sub.add_parser("transcrever"); p.add_argument("ep"); p.add_argument("--forcar", action="store_true")
    p = sub.add_parser("montar"); p.add_argument("ep"); p.add_argument("--rascunho", action="store_true")
    p.add_argument("--estimar", action="store_true", help="sem Whisper: distribui o texto pela duração do áudio")
    p.add_argument("--retranscrever", action="store_true")
    p.add_argument("--sem-narracao", action="store_true", help="só imagens + trilha, com guia de narração cronometrado")
    p.add_argument("--ate-cena", help="monta só até esta cena (para conferir uma parte gravada)")
    p = sub.add_parser("shorts"); p.add_argument("acao", choices=["sugerir", "aprovar", "reprovar", "renderizar", "listar"])
    p.add_argument("ep"); p.add_argument("ids", nargs="*")
    p = sub.add_parser("thumbnails"); p.add_argument("ep")
    p = sub.add_parser("seo"); p.add_argument("ep")
    p = sub.add_parser("qa"); p.add_argument("ep"); p.add_argument("--arquivo")
    p = sub.add_parser("aprovar"); p.add_argument("ep"); p.add_argument("--forcar", action="store_true")
    p = sub.add_parser("youtube"); p.add_argument("acao", choices=["autorizar", "publicar", "cotas"]); p.add_argument("ep", nargs="?")
    p.add_argument("--simular", action="store_true"); p.add_argument("--confirmar", default="")
    p.add_argument("--agendar", default="", help="AAAA-MM-DDTHH:MM (horário local) — publica como privado e agenda")
    sub.add_parser("identidade")
    p = sub.add_parser("demo"); p.add_argument("--rapido", action="store_true")

    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return

    if a.cmd == "diagnostico":
        from produtora import diagnostico
        diagnostico.executar()
    elif a.cmd == "painel":
        from produtora import painel
        painel.servir(a.porta, vigia=not a.sem_vigia, abrir=not a.nao_abrir)
    elif a.cmd == "vigiar":
        from produtora import vigia
        vigia.vigiar(renderizar=a.renderizar, uma_vez=a.uma_vez)
    elif a.cmd == "plano":
        from produtora import plano
        p = plano.gerar()
        print(f"✔ {len(p['documentarios'])} documentários, {len(p['shorts'])} shorts. Calendário em 01_PLANEJAMENTO_EDITORIAL/")
    elif a.cmd == "status":
        from produtora import episodios
        if a.definir:
            episodios.definir_status(a.ep.upper(), a.definir, a.nota)
        for e in episodios.carregar():
            if a.ep and e["id"] != a.ep.upper():
                continue
            print(f"{e['id']}  {episodios.status(e['id'])['status']:<20} {e['titulo_provisorio']}")
    elif a.cmd == "referencias":
        from produtora import referencias
        referencias.verificar(a.ep.upper())
    elif a.cmd == "roteiro":
        from produtora import storyboard
        storyboard.verificar_roteiro(a.ep.upper())
    elif a.cmd == "storyboard":
        from produtora import storyboard
        storyboard.gerar(a.ep.upper())
    elif a.cmd == "midias":
        from produtora import episodios, midias, roteiro
        from produtora.montagem import caminho_roteiro
        ep = episodios.obter(a.ep)
        pasta = episodios.pasta(ep, "midias")
        if a.acao == "buscar":
            rot = roteiro.ler(caminho_roteiro(ep))
            feitos = midias.buscar_pexels(ep["id"], rot["cenas"], pasta, "portrait" if a.vertical else "landscape")
            print(f"✔ {len(feitos)} mídias baixadas e registradas")
        elif a.acao == "registrar":
            if not (a.arquivo and a.origem and a.licenca):
                sys.exit("Informe: ARQUIVO --origem ... --licenca ... [--autor --url --cena]")
            midias.registrar(Path(a.arquivo), ep["id"], a.cena, a.origem, a.licenca, a.autor, a.url)
            print("✔ registrado")
        else:
            for i in midias.registro():
                if i["episodio"] == ep["id"]:
                    print(f"{i['cena']:>4}  {i['origem']:<10} {i['licenca'][:40]:<40} {i['arquivo']}")
    elif a.cmd == "transcrever":
        from produtora import episodios, roteiro, transcricao
        from produtora.montagem import caminho_roteiro, obter_transcricao
        ep = episodios.obter(a.ep)
        narr = episodios.narracao(ep)
        if not narr:
            sys.exit("Nenhuma narração encontrada na pasta do episódio.")
        rot = roteiro.ler(caminho_roteiro(ep))
        t = obter_transcricao(ep, rot, narr, forcar=a.forcar)
        al = transcricao.alinhar(rot, t)
        import json
        (episodios.pasta(ep, "edicao") / "alinhamento.json").write_text(json.dumps(al, ensure_ascii=False, indent=1), encoding="utf-8")
        episodios.avancar_status(ep["id"], "Narração recebida", narr.name)
        print(f"✔ Transcrição pronta. Correspondência com o roteiro: {al['taxa_correspondencia'] * 100:.0f}%")
    elif a.cmd == "montar":
        from produtora import montagem
        montagem.montar(a.ep, rascunho=a.rascunho, estimar=a.estimar, retranscrever=a.retranscrever, sem_narracao=a.sem_narracao, ate_cena=a.ate_cena)
    elif a.cmd == "shorts":
        from produtora import shorts
        getattr(shorts, a.acao)(a.ep.upper(), *a.ids)
    elif a.cmd == "thumbnails":
        from produtora import thumbnails
        thumbnails.gerar(a.ep.upper())
    elif a.cmd == "seo":
        from produtora import seo
        seo.gerar(a.ep.upper())
    elif a.cmd == "qa":
        from produtora import qa
        ok = qa.executar(a.ep.upper(), a.arquivo)
        sys.exit(0 if ok else 2)
    elif a.cmd == "aprovar":
        from produtora import qa
        qa.aprovar(a.ep.upper(), a.forcar)
    elif a.cmd == "youtube":
        from produtora import youtube
        if a.acao == "autorizar":
            youtube.autorizar()
        elif a.acao == "cotas":
            youtube.explicar_cotas()
        else:
            if not a.ep:
                sys.exit("Informe o episódio.")
            youtube.publicar(a.ep.upper(), simular=a.simular or not a.confirmar, confirmacao=a.confirmar, agendar=a.agendar)
    elif a.cmd == "identidade":
        from produtora import identidade
        identidade.gerar()
    elif a.cmd == "demo":
        from produtora import demo
        demo.executar(rapido=a.rapido)


if __name__ == "__main__":
    main()
