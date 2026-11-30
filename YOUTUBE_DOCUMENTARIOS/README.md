# YOUTUBE_DOCUMENTARIOS — Produtora automatizada de documentários

Sistema local, **gratuito e open-source**, que transforma **roteiro + sua narração** em **documentário editado**,
**Shorts verticais**, **legendas**, **thumbnails**, **descrição/SEO** e **pacote de publicação** para o YouTube.

> Custo adicional: **zero**. Python + FFmpeg + Whisper local. Nenhuma API paga, nenhuma chamada à API da Anthropic,
> nenhum teste gratuito com cartão. Serviços externos opcionais e gratuitos: Pexels (b-roll), Crossref/OpenAlex
> (verificação de referências) e YouTube Data API (publicação, dentro da cota gratuita).

---

## 1. Instalação (uma vez)

1. Baixe esta pasta para o seu computador (GitHub → branch → *Code → Download ZIP*, ou `git clone`).
2. Rode o instalador:
   - **Windows:** clique duas vezes em `16_AUTOMACOES\instalar.bat`
   - **Mac / Linux:** no Terminal, `bash 16_AUTOMACOES/instalar.sh`
3. O instalador verifica Python e FFmpeg, cria um ambiente virtual isolado (`16_AUTOMACOES/.venv`) e instala só o necessário.
   Ao final, roda o **diagnóstico** e grava o relatório em `14_RELATORIOS/`.

Detalhes do que é instalado e por quê: [`16_AUTOMACOES/docs/INSTALACAO.md`](16_AUTOMACOES/docs/INSTALACAO.md).

## 2. Seu trabalho (6 passos)

| # | Você faz | O sistema faz |
|---|---|---|
| 1 | **Revisa o roteiro** — `03_ROTEIROS/EPxx_*/roteiro.md` e o `storyboard.html` | Verifica sensacionalismo, evidências e estrutura |
| 2 | **Grava a narração** lendo os blocos `NARRAÇÃO:` (um arquivo só, WAV/MP3/M4A) | — |
| 3 | **Coloca o áudio** em `04_NARRACOES/EPxx_*/` (ou arrasta no painel) | Detecta, transcreve (Whisper local) e sincroniza com o roteiro |
| 4 | **Clica em “Montar documentário final”** no painel | Cenas, animações, b-roll, textos, trilha, efeitos, mixagem, legendas, render 1080p, QA |
| 5 | **Confere** o vídeo, aprova os Shorts sugeridos e escolhe a thumbnail | Renderiza Shorts 9:16 com edição própria, gera SEO com capítulos reais |
| 6 | **Aprova e autoriza a publicação** (digitando `PUBLICAR EPxx`) | Envia como **privado**/agendado, com thumbnail, legenda e playlist |

## 2b. Narrar depois (vídeo só com imagens)

1. `python produtora.py montar EP01 --sem-narracao` (ou o botão **Montar só as imagens** no painel) gera o vídeo com
   ilustrações, animações e trilha, no tempo estimado do roteiro, e o **`GUIA_DE_NARRACAO.md`** com a minutagem de cada fala
   (também em `.srt` ao lado do vídeo — abra o vídeo no VLC e as falas aparecem como legenda, tipo teleprompter).
2. Grave acompanhando o vídeo e salve o áudio em `04_NARRACOES/EP01_*/`.
3. `montar EP01`: o sistema reajusta os cortes à sua voz real e gera legendas, Shorts e SEO.

**Estilo visual:** ilustrações em cartum desenhadas pelo próprio sistema (personagem recorrente "Lia", cenários e quadrinhos,
sem IA e sem custo) combinadas com as cartelas, dados e títulos na identidade do canal.

## 3. Comandos

Abra o painel (recomendado): **Windows** `16_AUTOMACOES\abrir_painel.bat` · **Mac** `16_AUTOMACOES/abrir_painel.command`
· ou `python produtora.py painel` dentro de `16_AUTOMACOES` → <http://127.0.0.1:8765>

```
python produtora.py diagnostico              # verifica o computador
python produtora.py painel                   # painel de controle (com vigia de narrações)
python produtora.py roteiro verificar EP01   # checagem editorial
python produtora.py referencias verificar EP01  # confere DOIs no Crossref
python produtora.py storyboard EP01          # storyboard visual
python produtora.py midias buscar EP01       # b-roll gratuito (requer PEXELS_API_KEY gratuita)
python produtora.py montar EP01 --rascunho   # prévia rápida 960x540
python produtora.py montar EP01              # documentário final 1920x1080
python produtora.py montar EP01 --sem-narracao   # só as imagens + guia de narração cronometrado (narrar depois)
python produtora.py shorts sugerir EP01      # candidatos (aguardam aprovação)
python produtora.py shorts aprovar EP01 1 3  # aprova candidatos 1 e 3
python produtora.py shorts renderizar EP01   # Shorts 1080x1920
python produtora.py thumbnails EP01          # 3 conceitos + SVG editável
python produtora.py seo EP01                 # títulos, descrição, capítulos, tags
python produtora.py qa EP01                  # verificação de qualidade
python produtora.py aprovar EP01             # status Aprovado (exige QA sem erros)
python produtora.py youtube publicar EP01 --simular   # mostra o que seria enviado
python produtora.py demo                     # teste completo com materiais de demonstração
```

## 4. Onde está cada coisa

Tudo é organizado **por episódio** (`EP01_atencao-roubada`) e os arquivos gerados levam **versão e data**
(`EP01_atencao-roubada_v002_2027-01-02.mp4`). Cada pasta tem um `LEIAME.md`.

| Pasta | Conteúdo |
|---|---|
| `00_IDENTIDADE_VISUAL` | Manual (`manual_identidade.html`), fontes OFL, logo, avatar, banner, exemplos |
| `01_PLANEJAMENTO_EDITORIAL` | Estratégia, `episodios.json` (12 docs + 31 Shorts), calendário MD/CSV/ICS, `status.json` |
| `02_PESQUISA_CIENTIFICA` | Por episódio: `pesquisa.md`, `referencias.json`, `evidencias.csv`, `resumos/`, verificação |
| `03_ROTEIROS` | `roteiro.md` (formato estruturado) + `storyboard.html` + quadros |
| `04_NARRACOES` | **Coloque aqui a sua gravação** (pasta do episódio) |
| `05_MIDIAS` | B-roll/imagens por episódio + `_biblioteca` (trilhas, efeitos) + `registro_midias.json` (origem e licença) |
| `06_ANIMACOES` | Vinheta e encerramento (`_marca`) |
| `07_PROJETOS_DE_EDICAO` | Transcrição, alinhamento, `timeline.json`, segmentos (cache), mixagens |
| `08_DOCUMENTARIOS_FINALIZADOS` | Vídeos finais e rascunhos |
| `09_SHORTS` | Candidatos (`candidatos.md`) e Shorts renderizados |
| `10_THUMBNAILS` | PNG 1280×720, SVG editáveis, prancha de legibilidade |
| `11_LEGENDAS` | SRT e VTT |
| `12_DESCRICOES_E_SEO` | `seo.md` + `youtube_metadata.json` |
| `13_PUBLICACOES` | Simulações e registros de envio |
| `14_RELATORIOS` | QA, diagnóstico, verificação de roteiro |
| `15_TEMPLATES` | Modelos de roteiro, pesquisa, thumbnails |
| `16_AUTOMACOES` | Código, painel, instaladores, documentação técnica |

## 5. Documentação

- [Arquitetura e decisões técnicas](16_AUTOMACOES/docs/ARQUITETURA.md)
- [Formato do roteiro e como escrever cenas](15_TEMPLATES/roteiro_modelo.md)
- [Fluxo de pesquisa científica](15_TEMPLATES/pesquisa/FLUXO_DE_PESQUISA.md)
- [Mídias gratuitas, licenças e Pexels](16_AUTOMACOES/docs/MIDIAS.md)
- [Configurar o YouTube (OAuth) e cotas](16_AUTOMACOES/docs/YOUTUBE_OAUTH.md)
- [Monetização, originalidade e políticas do YouTube](16_AUTOMACOES/docs/MONETIZACAO_E_POLITICAS.md)
- [Estratégia editorial da série](01_PLANEJAMENTO_EDITORIAL/estrategia_editorial.md)

## 6. Garantias de segurança

- **Nada é publicado** sem status *Aprovado* + QA aprovado + confirmação digitada `PUBLICAR EPxx`. Envio sempre como privado/agendado.
- **Credenciais fora do projeto** (`~/.produtora_youtube/`), nunca no código nem no Git (`.gitignore` bloqueia).
- **Tarefas pesadas** (montagem, Shorts) só começam com o seu clique; o painel avisa antes.
- **Nenhum arquivo pessoal é alterado**: o sistema só escreve dentro de `YOUTUBE_DOCUMENTARIOS`.
- O episódio **EP00** é uma demonstração com voz sintética e está **bloqueado para publicação**.
