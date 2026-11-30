# Arquitetura e decisões técnicas

## Princípios
1. **Custo zero**: só software livre e local; serviços externos apenas gratuitos e opcionais.
2. **Simples e robusto**: Python + FFmpeg. O painel usa só a biblioteca padrão (sem servidor web extra).
3. **Reprodutível**: o roteiro em Markdown é a "fonte da verdade" do vídeo; a montagem é determinística (sementes fixas).
4. **Incremental**: cada cena vira um segmento em cache (hash dos parâmetros). Mudou uma cena? Só ela é re-renderizada.
5. **Honestidade científica embutida**: tabela de evidências ligada às cenas, verificação de DOIs, verificação editorial.

## Fluxo
```
roteiro.md ──► storyboard.html                                  (03)
     │
narração (04) ──► Whisper local ──► transcricao.json ──► alinhamento roteiro↔fala (difflib)   (07)
     │                                                    │
     │                         linha do tempo (vinheta/pausas inseridas, partes da narração)
     │                                                    │
     ├─► segmentos por cena (paralelo):                    │
     │     animação programática (Pillow → FFmpeg rawvideo)
     │     imagem com Ken Burns subpixel + partículas
     │     vídeo b-roll com correção de cor da identidade
     │     textos na tela / fonte científica no rodapé
     ├─► áudio: tratamento da voz → linha da narração → trilha original → efeitos → ducking → loudness 2 passagens
     └─► concatenação com transições (xfade) → MP4 H.264/AAC (08) → legendas SRT/VTT (11) → QA (14)
              │
              ├─► Shorts: candidatos pontuados → aprovação → re-render vertical + legendas ASS + gancho + pergunta (09)
              ├─► thumbnails (10) · SEO com capítulos reais (12) · pacote de publicação (13)
```

## Componentes (`16_AUTOMACOES/produtora/`)
| Módulo | Função |
|---|---|
| `config.py` | caminhos, paleta, fontes, utilitários FFmpeg, parâmetros x264 compatíveis com o YouTube |
| `episodios.py` | registro de episódios, status (9 estados), pastas por episódio, versionamento |
| `plano.py` | gera `episodios.json` e calendário (MD/CSV/ICS) a partir de `dados/plano_fonte.py` |
| `roteiro.py` | parser do roteiro estruturado + verificação editorial |
| `transcricao.py` | faster-whisper local, alinhamento roteiro↔narração, legendas |
| `graficos.py` / `animacoes.py` | primitivas da identidade e 17 motion graphics (16:9 e 9:16) |
| `render.py` | renderização de segmentos (animação, imagem, vídeo, textos) |
| `audio.py` | trilha original procedural, efeitos, tratamento de voz, mixagem e loudness |
| `montagem.py` | orquestra o documentário |
| `shorts.py` | sugestão, aprovação e renderização dos Shorts |
| `thumbnails.py`, `seo.py`, `qa.py` | entrega e controle de qualidade |
| `referencias.py`, `storyboard.py` | pesquisa e roteiro |
| `midias.py` | registro de licenças e busca Pexels |
| `youtube.py` | publicação (OAuth, cotas, simulação) |
| `painel.py` + `painel/index.html` | painel local com fila de tarefas reais |
| `vigia.py` | detecção de novas narrações |
| `identidade.py`, `diagnostico.py`, `demo.py` | ativos de marca, diagnóstico, teste completo |

## Decisões
- **Animações em Python (Pillow) em vez de navegador/Remotion/After Effects**: zero dependências pesadas, roda em qualquer
  sistema, renderização determinística e paralela. Antisserrilhado via supersampling 2×.
- **faster-whisper** (CTranslate2) em vez do Whisper original: mesma qualidade, ~4× mais rápido na CPU, sem PyTorch.
  Áudio decodificado pelo FFmpeg (evita incompatibilidades do PyAV).
- **Alinhamento por sequência de palavras**: tolera improvisos e erros de transcrição; a QA reporta a taxa de correspondência.
- **Trilha procedural original**: elimina risco de Content ID; músicas da Biblioteca de Áudio do YouTube podem substituí-la.
- **Legendas do documentário como SRT** (não queimadas): acessibilidade, SEO e tradução automática do YouTube.
  **Shorts com legendas queimadas** (ASS/libass) e destaque palavra a palavra.
- **Loudness -14 LUFS / -1,5 dBTP** (2 passagens): padrão de normalização do YouTube.
- **Exportação**: H.264 High, yuv420p, BT.709, 30 fps, GOP de meio segundo, B-frames 2, `+faststart`, AAC 320 kbps 48 kHz.

## Desempenho medido (contêiner de teste: 4 núcleos, sem GPU)
- Animação 1080p: 90–170 ms por quadro por processo (3 processos em paralelo).
- Demonstração de 71 s em 1080p: ver relatório de teste em `14_RELATORIOS/TESTE_COMPLETO.md`.
- Transcrição (Whisper small, int8): bem mais rápida que tempo real na CPU.

## Limitações conhecidas
- Pexels e YouTube exigem chaves/credenciais gratuitas suas; não foram testados contra as APIs reais neste ambiente
  (o modo simulação e a lógica foram testados).
- Sem GPU, a renderização final de 13 min leva dezenas de minutos — rode o rascunho para revisar e o final uma vez.
- A trilha procedural é discreta e funcional; para mais variedade, use a Biblioteca de Áudio do YouTube.
