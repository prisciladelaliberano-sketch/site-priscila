"""Publicação no YouTube via YouTube Data API v3 (gratuita, dentro da cota diária).

SEGURANÇA
- Nada é enviado sem: status 'Aprovado' + QA aprovado + confirmação digitada exatamente "PUBLICAR EPxx".
- O padrão é SIMULAR (gera o pacote e mostra o que seria enviado).
- Vídeos sobem como PRIVADOS; com --agendar, ficam privados até a data (publishAt).
- Credenciais OAuth ficam FORA do projeto (~/.produtora_youtube), nunca no código nem no Git.
Configuração passo a passo: 16_AUTOMACOES/docs/YOUTUBE_OAUTH.md
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from . import episodios
from .config import agora, cfg, log

ESCOPOS = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube",
           "https://www.googleapis.com/auth/youtube.force-ssl"]

COTAS = [("videos.insert (envio de vídeo)", "≈1.600"), ("thumbnails.set (thumbnail)", "50"),
         ("captions.insert (legenda)", "400"), ("playlistItems.insert (playlist)", "50"), ("Cota diária padrão", "10.000")]


def _pasta_cred() -> Path:
    p = Path(cfg()["youtube"]["pasta_credenciais"]).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def explicar_cotas():
    print("Custos aproximados por operação (unidades da cota gratuita; confira a tabela oficial em "
          "developers.google.com/youtube/v3/determine_quota_cost):")
    for op, c in COTAS:
        print(f"  {op:<38} {c}")
    print("\nCom a cota padrão: ~5 publicações completas por dia (vídeo + thumbnail + legenda + playlist). Sem custo.")
    print("ATENÇÃO: projetos de API não verificados pelo Google têm vídeos enviados travados como PRIVADOS até passarem\n"
          "por uma auditoria gratuita (formulário de auditoria da API). Até lá: suba via API e mude para público no Studio.")


def _servico():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError:
        raise SystemExit("Instale as bibliotecas opcionais: pip install -r requirements-youtube.txt")
    tok = _pasta_cred() / "token.json"
    if not tok.exists():
        raise SystemExit("Não autorizado. Rode: python produtora.py youtube autorizar")
    cred = Credentials.from_authorized_user_file(str(tok), ESCOPOS)
    if cred.expired and cred.refresh_token:
        cred.refresh(Request())
        tok.write_text(cred.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=cred)


def autorizar():
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise SystemExit("Instale as bibliotecas opcionais: pip install -r requirements-youtube.txt")
    seg = _pasta_cred() / "client_secret.json"
    if not seg.exists():
        raise SystemExit(f"Coloque o arquivo OAuth 'client_secret.json' (tipo: App para computador) em {seg}\n"
                         "Passo a passo: 16_AUTOMACOES/docs/YOUTUBE_OAUTH.md")
    flow = InstalledAppFlow.from_client_secrets_file(str(seg), ESCOPOS)
    cred = flow.run_local_server(port=0, prompt="consent")
    (_pasta_cred() / "token.json").write_text(cred.to_json(), encoding="utf-8")
    log(f"✔ Autorizado. Token salvo em {_pasta_cred()} (fora do projeto).")


def _pacote(ep, agendar=""):
    fin = episodios.pasta(ep, "finalizados")
    finais = [a for a in sorted(fin.glob("*.mp4"), key=lambda a: a.stat().st_mtime) if "RASCUNHO" not in a.name and not a.name.startswith("PREVIA")]
    meta_arq = episodios.pasta(ep, "seo") / "youtube_metadata.json"
    pend = []
    if ep.get("nao_publicar"):
        pend.append("Episódio marcado como NÃO PUBLICÁVEL (demonstração/voz sintética)")
    st = episodios.status(ep["id"])
    if st["status"] != "Aprovado":
        pend.append(f"Status atual '{st['status']}' — precisa estar 'Aprovado'")
    if not finais:
        pend.append("Sem vídeo final (não-rascunho)")
    video = finais[-1] if finais else None
    if video:
        qa = episodios.pasta(ep, "relatorios") / f"qa_{video.stem}.json"
        if not qa.exists() or not json.loads(qa.read_text(encoding="utf-8"))["aprovado"]:
            pend.append("QA do vídeo final ausente ou reprovado")
    if not meta_arq.exists():
        pend.append("Sem metadados de SEO (rode: seo EP)")
    meta = json.loads(meta_arq.read_text(encoding="utf-8")) if meta_arq.exists() else {}
    if meta and not meta.get("capitulos_reais"):
        pend.append("Capítulos ainda estimados — gere o SEO de novo após a montagem final")
    escolha = st.get("aprovacoes", {}).get("thumbnail", {}).get("valor")
    thumbs = sorted(episodios.pasta(ep, "thumbnails").glob(f"{ep['id']}_thumb_*.png")) + \
        sorted(episodios.pasta(ep, "thumbnails").glob(f"{ep['id']}_thumb_*.jpg"))
    thumb = next((t for t in thumbs if t.name == escolha), thumbs[0] if thumbs else None)
    srt = episodios.pasta(ep, "legendas") / f"{ep['id']}_{ep['slug']}.pt-BR.srt"
    publish_at = None
    if agendar:
        from zoneinfo import ZoneInfo
        dt = datetime.fromisoformat(agendar).replace(tzinfo=ZoneInfo(cfg()["calendario"]["fuso"]))
        publish_at = dt.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")
    corpo = {"snippet": {"title": meta.get("titulo", ""), "description": meta.get("descricao", ""), "tags": meta.get("tags", []),
                         "categoryId": meta.get("categoria_id", "27"), "defaultLanguage": meta.get("idioma", "pt-BR"),
                         "defaultAudioLanguage": meta.get("idioma", "pt-BR")},
             "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                        "containsSyntheticMedia": bool(meta.get("conteudo_sintetico_realista", False))}}
    if publish_at:
        corpo["status"]["publishAt"] = publish_at
    return {"video": video, "thumb": thumb, "srt": srt if srt.exists() else None, "corpo": corpo, "pendencias": pend,
            "playlist": cfg()["youtube"].get("playlist_serie", "")}


def publicar(ep_id: str, simular=True, confirmacao="", agendar=""):
    ep = episodios.obter(ep_id)
    pk = _pacote(ep, agendar)
    pub = episodios.pasta(ep, "publicacoes")
    resumo = {"episodio": ep["id"], "quando": agora(), "video": pk["video"].name if pk["video"] else None,
              "thumbnail": pk["thumb"].name if pk["thumb"] else None, "legenda": pk["srt"].name if pk["srt"] else None,
              "playlist": pk["playlist"] or None, "requisicao": pk["corpo"], "pendencias": pk["pendencias"]}
    if simular:
        arq = pub / f"simulacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        arq.write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"SIMULAÇÃO (nada foi enviado). Pacote: {arq}")
        for p in pk["pendencias"]:
            log(f"  ✖ pendência: {p}")
        if not pk["pendencias"]:
            log(f"  ✔ Pronto para publicar. Para enviar de verdade: youtube publicar {ep['id']} --confirmar \"PUBLICAR {ep['id']}\"")
        return resumo
    if confirmacao.strip() != f"PUBLICAR {ep['id']}":
        raise SystemExit(f"Confirmação incorreta. Digite exatamente: PUBLICAR {ep['id']}")
    if pk["pendencias"]:
        raise SystemExit("Publicação bloqueada:\n  - " + "\n  - ".join(pk["pendencias"]))
    from googleapiclient.http import MediaFileUpload
    yt = _servico()
    log(f"Enviando {pk['video'].name} como PRIVADO{' (agendado)' if agendar else ''}…")
    req = yt.videos().insert(part="snippet,status", body=pk["corpo"],
                             media_body=MediaFileUpload(str(pk["video"]), chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        prog, resp = req.next_chunk()
        if prog:
            log(f"  {prog.progress() * 100:.0f}%")
    vid = resp["id"]
    resumo["video_id"] = vid
    resumo["url"] = f"https://youtu.be/{vid}"
    if pk["thumb"]:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(pk["thumb"]))).execute()
        except Exception as e:  # canal sem verificação de telefone não aceita thumbnail personalizada
            resumo["erro_thumbnail"] = str(e)
    if pk["srt"]:
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": "pt-BR", "name": "Português",
                                                                 "isDraft": False}},
                                 media_body=MediaFileUpload(str(pk["srt"]), mimetype="application/octet-stream")).execute()
        except Exception as e:
            resumo["erro_legenda"] = str(e)
    if pk["playlist"]:
        try:
            yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": pk["playlist"],
                                                                        "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
        except Exception as e:
            resumo["erro_playlist"] = str(e)
    (pub / f"publicacao_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    episodios.definir_status(ep["id"], "Publicado", f"{resumo['url']} (privado{', agendado ' + agendar if agendar else ''})")
    log(f"✔ Enviado: {resumo['url']} — privado{'; agendado para ' + agendar if agendar else ''}. Revise no YouTube Studio.")
    return resumo
