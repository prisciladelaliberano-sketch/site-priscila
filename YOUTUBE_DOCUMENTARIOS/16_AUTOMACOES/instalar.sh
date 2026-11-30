#!/usr/bin/env bash
# Instalador da Produtora (Mac / Linux). Instala apenas ferramentas gratuitas, num ambiente isolado.
set -e
cd "$(dirname "$0")"
echo "== Produtora de documentários — instalação =="
PY=$(command -v python3 || true)
if [ -z "$PY" ]; then
  echo "Python 3 não encontrado."
  if [ "$(uname)" = "Darwin" ]; then echo "Instale em https://www.python.org/downloads/ (gratuito) e rode de novo."; else echo "sudo apt install python3 python3-venv"; fi
  exit 1
fi
echo "Python: $($PY --version)"
if ! command -v ffmpeg >/dev/null; then
  echo "FFmpeg não encontrado (gratuito, necessário para editar e renderizar)."
  if [ "$(uname)" = "Darwin" ]; then
    if command -v brew >/dev/null; then read -p "Instalar com Homebrew agora? [s/N] " r; [ "$r" = "s" ] && brew install ffmpeg
    else echo "Instale o Homebrew (https://brew.sh) e depois: brew install ffmpeg"; exit 1; fi
  else
    read -p "Instalar com apt agora (pede senha de administrador)? [s/N] " r; [ "$r" = "s" ] && sudo apt-get install -y ffmpeg
  fi
fi
command -v ffmpeg >/dev/null || { echo "FFmpeg ainda ausente. Instale e rode de novo."; exit 1; }
echo "FFmpeg: $(ffmpeg -version | head -1)"
echo "Criando ambiente virtual em 16_AUTOMACOES/.venv (não altera o Python do sistema)…"
$PY -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip -q
echo "Instalando: numpy, Pillow (imagens), faster-whisper (transcrição local)…"
pip install -r requirements.txt -q
python -m playwright install chromium
read -p "Instalar também as bibliotecas de publicação no YouTube (opcional)? [s/N] " r
[ "$r" = "s" ] && pip install -r requirements-youtube.txt -q
python produtora.py diagnostico
echo "Gerando vinheta e encerramento em alta resolução (~2 min)..."
python produtora.py identidade
chmod +x abrir_painel.command 2>/dev/null || true
echo; echo "Pronto! Para abrir o painel: bash 16_AUTOMACOES/abrir_painel.command  (ou clique duas vezes no Mac)"
echo "Teste completo opcional (gera um vídeo de demonstração, ~10–20 min): .venv/bin/python produtora.py demo"
