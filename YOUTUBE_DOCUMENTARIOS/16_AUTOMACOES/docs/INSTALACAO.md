# Instalação — o que é instalado e por quê

Tudo é gratuito e open-source. Nada é instalado fora do necessário; as bibliotecas Python ficam num ambiente
isolado (`16_AUTOMACOES/.venv`), sem mexer no Python do sistema nem em outros projetos.

| Ferramenta | Para quê | Como |
|---|---|---|
| **Python 3.9+** | roda o sistema | python.org ou `winget install Python.Python.3.12` |
| **FFmpeg** (build completo, com libx264 e libass) | edição, renderização, áudio, QA | Windows: `winget install Gyan.FFmpeg` · Mac: `brew install ffmpeg` · Linux: `apt install ffmpeg` |
| numpy, Pillow | animações, imagens, trilha | `requirements.txt` |
| faster-whisper | transcrição local da narração | `requirements.txt` (modelo baixado do Hugging Face na 1ª vez, ~460 MB para "small") |
| google-api-python-client, google-auth-oauthlib | publicação (opcional) | `requirements-youtube.txt` |

## Instalação manual (se preferir)
```
cd YOUTUBE_DOCUMENTARIOS/16_AUTOMACOES
python -m venv .venv
.venv\Scripts\activate          (Windows)   |   source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python produtora.py diagnostico
python produtora.py demo        (opcional: teste completo, ~10–20 min)
```

## Escolha do modelo Whisper (`config.json → whisper.modelo`)
| RAM | Modelo | Observação |
|---|---|---|
| < 8 GB | `base` | mais leve, um pouco menos preciso |
| 8–16 GB | `small` (padrão) | bom equilíbrio para português |
| > 16 GB | `medium` | mais preciso, ~2× mais lento |
Com GPU NVIDIA + CUDA, use `"dispositivo": "cuda"` e `"compute_type": "float16"`.

## Ajustes de desempenho (`config.json → exportacao`)
- `processos_paralelos`: 0 = automático (núcleos − 1).
- `supersampling_animacoes`: 2 (suave) · 1 (mais rápido, bordas menos suaves).
- Revise sempre com `montar EPxx --rascunho` (960×540, ~4× mais rápido) e renderize o final uma vez.

## Problemas comuns
- **"FFmpeg não encontrado"** após instalar no Windows: feche e reabra o terminal (o PATH só atualiza em janelas novas).
- **Legendas dos Shorts sem a fonte do canal**: confirme que `00_IDENTIDADE_VISUAL/fontes/` existe (o FFmpeg lê dali).
- **Primeira transcrição demora**: é o download único do modelo Whisper.
