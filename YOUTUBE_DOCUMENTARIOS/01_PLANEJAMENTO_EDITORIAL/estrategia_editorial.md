# Estratégia editorial — 31 Dias para Mudar a Direção

*Um experimento sobre comportamento, atenção e transformação.*

## Posicionamento
**Ciência aplicada à vida real.** Documentários que fazem o espectador entender o próprio comportamento por uma
perspectiva científica — com as dúvidas da ciência incluídas. O diferencial não é ter a resposta mais confiante,
é ter a resposta mais honesta.

**Para quem:** adultos curiosos (25–45 anos), que consomem divulgação científica e desconfiam de autoajuda genérica.
**Promessa do canal:** "Você vai entender o que os estudos realmente dizem — e o que fazer com isso."

## A série
- **12 documentários** (12–14 min) em 3 atos: *Perceber* (atenção, recompensa, mente errante, sono) →
  *Entender* (hábito, procrastinação, ambiente, força de vontade) → *Agir* (estresse, descanso, intenção, síntese).
- **31 Shorts** (30–60 s), um por dia: cada Short é um "dia do experimento" — uma ideia ou prática observável,
  derivada de um documentário e ligada à evidência.
- Calendário: `calendario_31_dias.md` / `.csv` / `.ics` (importável no Google Agenda). Datas mudam em `config.json → calendario.inicio`.

### Progressão de complexidade
Do fenômeno cotidiano (notificação) ao mecanismo (recompensa, redes cerebrais), daí ao método científico
(replicação, metanálise — EP01 e EP08) e por fim à mudança realista (EP11–EP12). Cada episódio cita o anterior e
anuncia o próximo (continuidade narrativa e sessão de exibição mais longa).

### Ritmo de produção sugerido
12 documentários em 31 dias é intenso para produção solo. Recomendação: **ter EP01–EP04 gravados antes do dia 1**
e manter 1 episódio de folga. Alternativa sustentável: série de 31 Shorts diários + 1 documentário por semana
(o calendário se recalcula alterando `dias_documentarios` em `config.json`).

## Estrutura de retenção dos documentários
1. **0–30 s:** pergunta concreta + situação reconhecível (sem vinheta antes!). 2. **30–60 s:** promessa honesta do
episódio + vinheta curta (5 s). 3. **Capítulos de 1,5–3 min** com micro-ganchos ("mas há um problema…").
4. **Contraponto explícito** (a parte que diferencia o canal). 5. **Aplicação prática** (experimento do dia).
6. **Retorno à pergunta inicial** + pergunta para comentários + tela final de 12 s.

## Títulos
- Pergunta legítima ou afirmação verificável; ≤ 60 caracteres sempre que possível; palavra-chave no início.
- Nunca: "chocante", "segredo", "ninguém te conta", números inventados, promessas de transformação.
- Cada episódio tem 5 opções em `episodios.json` (teste A/B de título do YouTube Studio, se disponível no canal).

## Shorts
- Gancho em 2 s (texto + primeira frase), 1 ideia, fim com pergunta.
- Edição própria vertical (não é recorte do vídeo horizontal); legendas palavra a palavra.
- Cada Short aponta para o documentário (link de vídeo relacionado no Studio).

## Comentários e comunidade
- Comentário fixado com a pergunta do episódio + convite a apontar erros ou estudos contrários.
- Responder nas primeiras 2 h; registrar dúvidas recorrentes como pauta (planilha em `01_PLANEJAMENTO_EDITORIAL`).
- Correções públicas: se um erro for apontado, corrigir na descrição e no comentário fixado (credibilidade é o ativo).

## SEO
- Palavra-chave principal no título, nos primeiros 150 caracteres da descrição e no arquivo de legenda (fala natural).
- Capítulos com nomes descritivos (gerados do roteiro, tempos reais da montagem).
- Referências na descrição: sinal de qualidade para o público e diferencial editorial.
- Playlists: "31 Dias para Mudar a Direção" (ordem da série) + playlists temáticas (Atenção, Hábitos, Sono).

## Métricas de acompanhamento (YouTube Studio, gratuito)
CTR da thumbnail (meta inicial 4–7%), retenção aos 30 s (meta > 70%), duração média (> 40%), inscritos por vídeo,
comentários por 1.000 visualizações. Registrar semanalmente em `14_RELATORIOS/metricas_semanais.md`.
