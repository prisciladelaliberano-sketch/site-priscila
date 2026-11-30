---
episodio: EP00
titulo: Título provisório do documentário
trilha: contemplativo
descricao: Uma ou duas frases para o topo da descrição do YouTube (sem promessas exageradas).
---

<!--
MODELO DE ROTEIRO DOCUMENTAL — copie para 03_ROTEIROS/EPxx_slug/roteiro.md

ESTRUTURA NARRATIVA (use os capítulos como guia):
 1. Abertura com pergunta intrigante      → CAPÍTULO: Abertura (abertura fria + vinheta)
 2. Gancho narrativo                       → promessa honesta do que o episódio investiga
 3. Contextualização do problema
 4. Desenvolvimento científico             → 2 a 4 capítulos
 5. Exemplos cotidianos                    → em todos os capítulos
 6. Mecanismos envolvidos
 7. Contrapontos e limitações              → capítulo próprio ou cenas de "um cuidado"
 8. Aplicação prática                      → "experimento do dia" da série
 9. Conclusão que retoma a pergunta inicial + pergunta final

CAMPOS DE CADA CENA (todos opcionais, exceto o cabeçalho "## CENA"):
 visual:      ilustracao | quadrinhos | broll | imagem | animacao | texto | capitulo | vinheta
 ILUSTRAÇÃO (personagem do canal, desenhada pelo sistema):
   param.cenario:   sala | escritorio | quarto | parque | cozinha | mesa_de_cima | liso_creme | liso_azul | liso_mostarda | liso_rosa
   param.pose:      em_pe | bracos_cruzados | segurando_celular | pensando | comemorando | andando | apontando | sentada | sentada_celular | nenhuma
   param.expressao: neutra | sorriso | preocupada | cansada | surpresa | concentrada | pensativa
   param.extras:    notificacoes:N | balao:interrogacao|celular|relogio|notificacoes | relogio | postit:TEXTO | livro | xicara |
                    celular_mesa[:apagado] | interrogacao | brilho | zzz | alerta | linhas_movimento   (vários separados por " | ")
   param.espelhar:  sim   ·   param.movimento: zoom_in | zoom_out | pan
 QUADRINHOS (2 a 4 painéis que surgem em sequência):
   param.paineis:   cenario/pose/expressao/extra1+extra2 || cenario/pose/expressao || ...
 animacao:    texto | capitulo | numero | citacao | pergunta | rede_neural | foco | notificacoes | troca_tarefas |
              linha_do_tempo | diagrama | comparacao | barras | atmosfera | ondas
 param.xxx:   parâmetros da animação (listas separadas por " | ")  — ver 00_IDENTIDADE_VISUAL/manual_identidade.html
 busca:       termos (em inglês) para buscar b-roll no Pexels
 midia:       nome de arquivo em 05_MIDIAS/EPxx/ (alternativa à busca)
 movimento:   zoom_in | zoom_out | pan_dir | pan_esq | subir   (imagens)
 texto_tela:  texto curto sobre a imagem/animação (máx. ~8 palavras)
 fonte:       crédito exibido no rodapé (ex.: Autor et al., 2020)
 evidencia:   IDs da tabela de evidências (ex.: E01, E02) — OBRIGATÓRIO quando houver afirmação científica
 som:         whoosh | notificacao | pulso | tique | impacto | subida
 trilha:      normal | silencio
 transicao:   fade | corte | preto | dissolver | deslizar
 duracao:     estimativa em segundos (a duração real vem da narração; em cenas sem fala, é a duração exata)
 short:       sim  (sugere o trecho como Short)
 destaques:   palavras a destacar nas legendas dos Shorts (separadas por vírgula)
 NARRAÇÃO:    o texto lido (tudo até a próxima cena)

BOAS PRÁTICAS: frases curtas; um conceito por cena; 1 a 3 frases por cena; números só com evidência;
diga o tipo de estudo ("um experimento de laboratório", "uma metanálise"); evite "comprovado", "segredo", "milagre".
-->

# CAPÍTULO: Abertura

## CENA 01 | Pergunta de abertura
visual: broll
busca: person looking at phone in dark room
transicao: corte
NARRAÇÃO:
Uma pergunta concreta, sobre algo que o espectador viveu hoje?

## CENA 02 | Vinheta
visual: vinheta
duracao: 5

# CAPÍTULO: Nome do primeiro capítulo

## CENA 03 | Abertura do capítulo
visual: capitulo
som: whoosh
NARRAÇÃO:
Uma frase que abre o capítulo.

## CENA 04 | Um dado com fonte
visual: animacao
animacao: numero
param.valor: 40
param.unidade: s
param.rotulo: o que o número mede, em poucas palavras
fonte: Autor et al., 2016
evidencia: E01
NARRAÇÃO:
Contexto do estudo: quem, quantos, o que mediu, o que encontrou — e o limite do dado.

# CAPÍTULO: Aplicação

## CENA 05 | Experimento do dia
visual: animacao
animacao: diagrama
param.etapas: Passo 1 | Passo 2 | Observe
param.titulo: experimento · dia N
short: sim
NARRAÇÃO:
Uma prática simples e honesta, apresentada como observação, não como promessa.

## CENA 06 | Pergunta final
visual: animacao
animacao: pergunta
param.pergunta: Uma pergunta para os comentários?
NARRAÇÃO:
Retome a pergunta da abertura e convide à reflexão.
