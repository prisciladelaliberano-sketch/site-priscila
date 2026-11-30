"""Painel de controle local (http://127.0.0.1:8765). Apenas biblioteca padrão do Python.

Os botões executam os comandos reais do sistema (produtora.py) em uma fila de tarefas, com log ao vivo.
Acessível somente pelo próprio computador (127.0.0.1).
"""
from __future__ import annotations

import json
import mimetypes
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import episodios, referencias
from .config import AUTOMACOES, RAIZ, cfg, log

PAINEL = AUTOMACOES / "painel"
JOBS: dict = {}
FILA: list = []
TRAVA = threading.Lock()

ACOES = {
    "verificar_referencias": (["referencias", "verificar"], False, "Verificar referências (Crossref)"),
    "verificar_roteiro": (["roteiro", "verificar"], False, "Verificar roteiro"),
    "storyboard": (["storyboard"], False, "Gerar storyboard"),
    "buscar_midias": (["midias", "buscar"], False, "Buscar b-roll (Pexels)"),
    "transcrever": (["transcrever"], False, "Transcrever narração"),
    "montar_rascunho": (["montar", "{ep}", "--rascunho"], True, "Montar rascunho"),
    "montar_sem_narracao": (["montar", "{ep}", "--sem-narracao"], True, "Montar só as imagens (narrar depois)"),
    "montar_final": (["montar"], True, "Montar documentário final"),
    "sugerir_shorts": (["shorts", "sugerir"], False, "Sugerir Shorts"),
    "renderizar_shorts": (["shorts", "renderizar"], True, "Renderizar Shorts aprovados"),
    "thumbnails": (["thumbnails"], False, "Gerar thumbnails"),
    "seo": (["seo"], False, "Gerar SEO"),
    "qa": (["qa"], False, "Verificação de qualidade"),
    "aprovar": (["aprovar"], False, "Aprovar episódio"),
    "publicar_simulacao": (["youtube", "publicar", "{ep}", "--simular"], False, "Simular publicação"),
    "publicar": (["youtube", "publicar", "{ep}", "--confirmar", "{confirmacao}"], False, "PUBLICAR no YouTube"),
}


def _args(acao, ep, confirmacao=""):
    base, pesado, nome = ACOES[acao]
    if "{ep}" in base:
        return [a.replace("{ep}", ep).replace("{confirmacao}", confirmacao) for a in base], pesado, nome
    return base + [ep], pesado, nome


def _trabalhador():
    while True:
        job = None
        with TRAVA:
            for j in FILA:
                if JOBS[j]["estado"] == "na fila":
                    job = JOBS[j]
                    break
        if not job:
            time.sleep(0.5)
            continue
        job["estado"] = "executando"
        job["inicio"] = time.time()
        p = subprocess.Popen([sys.executable, "-u", str(AUTOMACOES / "produtora.py")] + job["args"], cwd=str(AUTOMACOES),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for linha in p.stdout:
            job["log"].append(linha.rstrip())
            job["log"] = job["log"][-400:]
        p.wait()
        job["estado"] = "concluído" if p.returncode == 0 else f"falhou (código {p.returncode})"
        job["fim"] = time.time()


def _vigia_loop():
    from . import vigia
    while True:
        try:
            ev = vigia.verificar_uma_vez(executar=False)
            for ep_id, _ in ev:
                if cfg()["painel"]["transcrever_automaticamente"]:
                    _enfileirar("transcrever", ep_id)
                if cfg()["painel"]["renderizar_automaticamente"]:
                    _enfileirar("montar_final", ep_id)
        except Exception as e:  # nunca derruba o painel
            log(f"vigia: {e}")
        time.sleep(cfg()["painel"]["intervalo_vigia_s"])


def _enfileirar(acao, ep, confirmacao=""):
    args, pesado, nome = _args(acao, ep, confirmacao)
    jid = uuid.uuid4().hex[:8]
    with TRAVA:
        JOBS[jid] = {"id": jid, "acao": acao, "nome": nome, "ep": ep, "args": args, "pesado": pesado, "estado": "na fila",
                     "log": [], "criado": time.time()}
        FILA.append(jid)
    return jid


def _ler(p: Path, limite=200_000):
    return p.read_text(encoding="utf-8")[:limite] if p.exists() else ""


def estado():
    plano = episodios.plano()
    eps = []
    for e in plano["documentarios"]:
        st = episodios.status(e["id"])
        arqs = episodios.resumo_arquivos(e)
        eps.append({"id": e["id"], "titulo": e["titulo_provisorio"], "data": e.get("data_publicacao"), "dia": e.get("dia_serie"),
                    "ato": e.get("ato"), "status": st["status"], "demo": e.get("demo", False),
                    "etapas": {k: bool(v) for k, v in arqs.items()}})
    jobs = sorted(JOBS.values(), key=lambda j: -j["criado"])[:15]
    return {"canal": cfg()["canal"], "estados": episodios.ESTADOS, "episodios": eps, "shorts": plano.get("shorts", []),
            "serie": plano.get("serie", {}), "jobs": [{k: v for k, v in j.items() if k != "log"} for j in jobs],
            "acoes": {k: {"nome": v[2], "pesado": v[1]} for k, v in ACOES.items()}}


def detalhe(ep_id):
    e = episodios.obter(ep_id)
    st = episodios.status(e["id"])
    def lista(etapa, padrao):
        p = episodios.pasta(e, etapa, criar=False)
        return [str(a.relative_to(RAIZ)).replace("\\", "/") for a in sorted(p.glob(padrao), key=lambda a: a.stat().st_mtime)] if p.exists() else []
    cand = episodios.pasta(e, "shorts") / "candidatos.json"
    qa = sorted(episodios.pasta(e, "relatorios").glob("qa_*.md"), key=lambda a: a.stat().st_mtime)
    narr = episodios.narracao(e)
    return {"ep": e, "status": st, "roteiro": _ler(episodios.pasta(e, "roteiros") / "roteiro.md"),
            "storyboard": lista("roteiros", "storyboard.html"), "evidencias": referencias.carregar_evidencias(e),
            "pesquisa": _ler(episodios.pasta(e, "pesquisa") / "pesquisa.md"),
            "narracao": str(narr.relative_to(RAIZ)).replace("\\", "/") if narr else None,
            "videos": lista("finalizados", "*.mp4"), "shorts": lista("shorts", "*.mp4"),
            "candidatos": json.loads(cand.read_text(encoding="utf-8"))["candidatos"] if cand.exists() else [],
            "thumbnails": lista("thumbnails", "*_thumb_*.png") + lista("thumbnails", "*_thumb_*.jpg"),
            "midias": lista("midias", "*.*"), "legendas": lista("legendas", "*.srt"),
            "seo": _ler(episodios.pasta(e, "seo") / "seo.md"), "qa": _ler(qa[-1]) if qa else "",
            "publicacoes": lista("publicacoes", "*.json"), "pasta_narracao": str(episodios.pasta(e, "narracoes").relative_to(RAIZ))}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _corpo(self):
        n = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(n) if n else b""

    def _arquivo(self, caminho: Path):
        caminho = caminho.resolve()
        if RAIZ.resolve() not in caminho.parents and caminho != RAIZ.resolve():
            return self._json({"erro": "acesso negado"}, 403)
        if not caminho.is_file():
            return self._json({"erro": "não encontrado"}, 404)
        tam = caminho.stat().st_size
        tipo = mimetypes.guess_type(str(caminho))[0] or "application/octet-stream"
        if caminho.suffix in (".md", ".srt", ".vtt", ".csv", ".json", ".ass"):
            tipo = "text/plain; charset=utf-8"
        ini, fim = 0, tam - 1
        rng = self.headers.get("Range")
        if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
            ini = int(m.group(1) or 0)
            fim = int(m.group(2)) if m.group(2) else tam - 1
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        self.end_headers()
        with open(caminho, "rb") as f:
            f.seek(ini)
            restante = fim - ini + 1
            while restante > 0:
                b = f.read(min(1 << 20, restante))
                if not b:
                    break
                try:
                    self.wfile.write(b)
                except (BrokenPipeError, ConnectionResetError):
                    return
                restante -= len(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path in ("/", "/index.html"):
                return self._arquivo_painel("index.html")
            if u.path == "/api/estado":
                return self._json(estado())
            if u.path == "/api/episodio":
                return self._json(detalhe(q["id"][0]))
            if u.path == "/api/job":
                j = JOBS.get(q["id"][0])
                return self._json(j or {"erro": "job inexistente"}, 200 if j else 404)
            if u.path == "/arquivo":
                return self._arquivo(RAIZ / q["p"][0])
        except Exception as e:
            return self._json({"erro": str(e)}, 500)
        self._json({"erro": "rota inexistente"}, 404)

    def _arquivo_painel(self, nome):
        b = (PAINEL / nome).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == "/api/upload":
                ep = episodios.obter(q["ep"][0])
                nome = Path(q["nome"][0]).name
                if Path(nome).suffix.lower() not in episodios.EXT_AUDIO:
                    return self._json({"erro": "formato de áudio não suportado"}, 400)
                destino = episodios.pasta(ep, "narracoes") / nome
                destino.write_bytes(self._corpo())
                episodios.avancar_status(ep["id"], "Narração recebida", f"upload pelo painel: {nome}")
                return self._json({"ok": True, "arquivo": str(destino.relative_to(RAIZ))})
            d = json.loads(self._corpo() or b"{}")
            if u.path == "/api/acao":
                acao, ep = d["acao"], d["ep"].upper()
                if acao not in ACOES:
                    return self._json({"erro": "ação desconhecida"}, 400)
                if acao == "publicar" and d.get("confirmacao", "") != f"PUBLICAR {ep}":
                    return self._json({"erro": f"Para publicar, digite exatamente: PUBLICAR {ep}"}, 400)
                return self._json({"job": _enfileirar(acao, ep, d.get("confirmacao", ""))})
            if u.path == "/api/status":
                episodios.definir_status(d["ep"].upper(), d["status"], d.get("nota", "alterado pelo painel"))
                return self._json({"ok": True})
            if u.path == "/api/shorts":
                from . import shorts
                (shorts.aprovar if d["decisao"] == "aprovado" else shorts.reprovar)(d["ep"].upper(), str(d["n"]))
                return self._json({"ok": True})
            if u.path == "/api/thumbnail":
                episodios.registrar_aprovacao(d["ep"].upper(), "thumbnail", Path(d["arquivo"]).name)
                return self._json({"ok": True})
        except Exception as e:
            return self._json({"erro": str(e)}, 500)
        self._json({"erro": "rota inexistente"}, 404)


def servir(porta=None, vigia=True, abrir=True):
    porta = porta or cfg()["painel"]["porta"]
    threading.Thread(target=_trabalhador, daemon=True).start()
    if vigia:
        threading.Thread(target=_vigia_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    url = f"http://127.0.0.1:{porta}"
    log(f"Painel em {url}  (Ctrl+C para encerrar){' · vigia de narrações ativo' if vigia else ''}")
    if abrir:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("Painel encerrado.")
