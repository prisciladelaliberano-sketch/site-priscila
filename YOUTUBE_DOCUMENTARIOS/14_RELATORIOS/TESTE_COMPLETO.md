# Relatório do teste completo (ETAPA 11) — 30/11/2026

Ambiente de teste: contêiner Linux (Ubuntu 24.04), 4 núcleos, 15,7 GB de RAM, sem GPU, FFmpeg 6.1, Python 3.13.
Comando: `python produtora.py demo` (EP00, materiais de demonstração). **Nada foi publicado.**

## O que foi executado de verdade
| Etapa | Resultado |
|---|---|
| Narração de teste (voz sintética espeak-ng, 53,6 s) | gerada — **não publicável** |
| Transcrição local (faster-whisper "small", int8, CPU) | ✅ palavras com marcação de tempo |
| Alinhamento roteiro↔narração | ✅ 100% das palavras encontradas |
| Linha do tempo (vinheta inserida, encerramento) | ✅ 71,37 s exatos |
| Segmentos 1080p (imagem Ken Burns, vídeo com correção de cor, 6 animações, vinheta, encerramento) | ✅ 162 s (3 processos) |
| Trilha original + efeitos + ducking + loudness | ✅ −14,0 LUFS, pico −1,4 dBTP |
| Montagem final 1920×1080 30 fps H.264/AAC | ✅ 12,4 Mbps · tempo total 287 s |
| Legendas SRT/VTT | ✅ válidas |
| Shorts: sugestão → aprovação → render 1080×1920 com legendas palavra a palavra | ✅ 49,5 s · 10,5 Mbps |
| Thumbnails (3 conceitos + SVG + prancha de legibilidade) | ✅ |
| SEO (descrição, capítulos, tags, comentário fixado) | ✅ |
| QA do documentário e do Short | ✅ APROVADO (0 erros, 0 avisos) |
| Publicação — simulação | ✅ bloqueada corretamente (EP00 não publicável, status, QA) |
| Painel: estado, ação real (SEO via botão/API), recusa de publicação sem confirmação, bloqueio de caminho fora do projeto (403), vídeo com Range (206) | ✅ |
| Vigia de narrações (espera estabilizar → detecta → não reprocessa) | ✅ |
| Verificação de referências do EP01 (Crossref) | ✅ 23/23 DOIs verificados |
| Storyboard EP01 (45 cenas, quadros reais de todas as animações e parâmetros do roteiro) | ✅ |

Prévias leves (para ver sem baixar o sistema): `08_DOCUMENTARIOS_FINALIZADOS/EP00_demonstracao/PREVIA_720p_EP00_demonstracao.mp4`
e `09_SHORTS/EP00_demonstracao/PREVIA_540p_EP00_short1.mp4`. Relatórios de QA: `14_RELATORIOS/EP00_demonstracao/`.

## Problemas encontrados e corrigidos durante o teste
1. Encerramento cortado (áudio da narração não era estendido) → corrigido com fonte de silêncio na mixagem.
2. Expressão de volume inválida no FFmpeg (`max` com 3 argumentos) → corrigido.
3. Incompatibilidade do PyAV no faster-whisper → áudio passou a ser decodificado pelo FFmpeg.
4. **Bitrate excessivo (41 Mbps)** causado pela granulação de filme → grão em blocos 2×2, amplitude menor e limite VBV
   (12 Mbps documentário / 10 Mbps Shorts). O QA agora verifica a taxa de bits.
5. Gancho dos Shorts sem quebra de linha e legenda sobre o texto da cena → corrigidos.
6. Verificador de DOIs rígido com subtítulos → passa a comparar título + subtítulo.

## Estimativas para o EP01 (~12–13 min) nesta máquina de teste
- Transcrição: ~2–4 min · Rascunho 960×540: ~10–15 min · Final 1080p: ~35–50 min · Cada Short: ~3–4 min.
- Computadores atuais com 8+ núcleos tendem a ser 2–3× mais rápidos.

## Não testado aqui (depende de credenciais suas, gratuitas)
- Busca real no Pexels (`PEXELS_API_KEY`) — lógica implementada, sem chamada real.
- Envio real ao YouTube (OAuth) — testado apenas o modo simulação e os bloqueios.
- Instaladores `.bat`/`.command` em Windows/Mac reais (o `.sh` foi validado sintaticamente; o sistema roda em Linux).
