# Diagnóstico do computador — 2026-11-30

| | Item | Resultado |
|---|---|---|
| ✅ | Sistema operacional | Linux 6.18.44-fc-v880 (x86_64) |
| ✅ | Processadores (núcleos lógicos) | 4 |
| ✅ | Memória RAM | 15.7 GB |
| ✅ | Espaço livre no disco do projeto | 58 GB (recomendado ≥ 20 GB; cada episódio usa ~2–6 GB com intermediários) |
| ✅ | Python | 3.13.18 |
| ✅ | FFmpeg | ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers |
| ✅ | Filtros FFmpeg necessários | todos presentes |
| ✅ | Codificador H.264 (libx264) | ok |
| ✅ | numpy | 2.5.3 |
| ✅ | Pillow | 13.0.0 |
| ✅ | faster-whisper (transcrição) | 1.2.1 |
| ⚠️ | google-api-python-client (publicação) | não instalado (opcional) |
| ⚠️ | google-auth-oauthlib (publicação) | não instalado (opcional) |
| ✅ | Fontes da identidade | ok |
| ⚠️ | GPU NVIDIA | não detectada (tudo roda na CPU — normal) |
| ⚠️ | Modelos Whisper em cache | models--Systran--faster-whisper-small |
| ⚠️ | Variável PEXELS_API_KEY | não definida (opcional: b-roll automático) |

## Recomendações

- Modelo Whisper: config atual 'small'; sugerido para 16 GB de RAM: 'small' (medium é mais preciso e ~2× mais lento).
- Processos paralelos de renderização: 3 (config 'processos_paralelos': 0 = automático).
- Estimativa de tempo (CPU de 4 núcleos): documentário de 13 min ≈ 25–45 min de renderização final; rascunho (960×540) ≈ 8–15 min; cada Short ≈ 3–5 min. Máquinas mais novas são bem mais rápidas.