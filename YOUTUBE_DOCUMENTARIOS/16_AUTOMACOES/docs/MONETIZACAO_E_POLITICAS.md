# Monetização, originalidade e políticas do YouTube

> As regras do YouTube mudam. Este resumo orienta o sistema; **confira sempre a Central de Ajuda do YouTube** antes de
> solicitar o Programa de Parcerias (YPP). Pontos marcados com (verificar) dependem da versão vigente das políticas.

## Requisitos do YPP (verificar valores atuais)
- Patamar com receita de anúncios: historicamente **1.000 inscritos** + **4.000 horas de exibição públicas em 12 meses**
  **ou** **10 milhões de visualizações válidas de Shorts em 90 dias**.
- Existe um patamar inicial (recursos de fãs) com exigências menores, disponível em alguns países (verificar).
- Conta com verificação em duas etapas, sem avisos ativos de diretrizes, AdSense vinculado.

## Políticas que mais afetam este canal
1. **Conteúdo reutilizado** — material de terceiros sem contribuição original significativa não é monetizável.
   → O canal usa b-roll apenas como apoio, com narração, roteiro, pesquisa e animações próprias.
2. **Conteúdo repetitivo/inautêntico** (o YouTube passou a chamar parte disso de "inautêntico" — verificar) — vídeos produzidos
   em massa, com estrutura quase idêntica e pouca variação.
   → Cada episódio tem pergunta, pesquisa e roteiro próprios; a identidade varia por semente; a narração é humana.
3. **Conteúdo alterado ou sintético** — é obrigatório marcar no envio quando houver conteúdo **realista** gerado/alterado
   (pessoa real dizendo algo que não disse, cena realista que não aconteceu, voz sintética que imita pessoa real etc.).
   → Animações gráficas e esquemas **não** exigem marcação. Se um dia usar voz ou imagem realista gerada por IA, marque
   `conteudo_sintetico_realista: true` em `youtube_metadata.json` (o envio pela API transmite a marcação).
   → O EP00 (voz sintética de teste) é bloqueado para publicação.
4. **Desinformação médica** — o canal trata de saúde mental/sono/comportamento: nada de conselhos que contrariem
   autoridades de saúde; a descrição inclui aviso de conteúdo educativo.
5. **Direitos autorais** — apenas mídias com licença registrada; trilha original ou da Biblioteca de Áudio.

## Como o sistema protege a originalidade (checklist por episódio)
- [ ] Pergunta central e pesquisa próprias (`02_PESQUISA_CIENTIFICA/EPxx`) com referências verificadas
- [ ] Roteiro autoral com exemplos e explicações próprias (verificação editorial sem alertas)
- [ ] Narração humana (sua voz)
- [ ] ≥ 40% das cenas com animação/tipografia própria (ver storyboard)
- [ ] Mídias de terceiros só como apoio, todas registradas (QA)
- [ ] Descrição com referências e nota de transparência
- [ ] Marcação de conteúdo sintético revisada

## Boas práticas de títulos e thumbnails (anti-clickbait)
- O título promete exatamente o que o vídeo entrega; pergunta legítima é melhor que afirmação exagerada.
- Thumbnail sem números inventados, sem "CHOCANTE", sem setas/rostos exagerados.
- Números em thumbnail só se estiverem na tabela de evidências (ex.: "40 s" — Mark et al., 2016).
