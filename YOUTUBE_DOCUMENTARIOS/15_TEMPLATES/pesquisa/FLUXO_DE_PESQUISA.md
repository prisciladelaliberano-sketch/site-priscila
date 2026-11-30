# Fluxo de pesquisa científica (antes de qualquer roteiro)

Pasta do episódio: `02_PESQUISA_CIENTIFICA/EPxx_slug/` — copie `referencias_modelo.json` → `referencias.json`
e `evidencias_modelo.csv` → `evidencias.csv`.

## 1. Pergunta central
Uma pergunta que o espectador faria, respondível pela ciência. Quebre em 5–9 sub-perguntas (uma por capítulo).

## 2. Levantamento bibliográfico (gratuito)
- **Google Scholar**, **PubMed**, **OpenAlex** (openalex.org), **Semantic Scholar**, **SciELO** (pt-BR).
- Comece por **revisões sistemáticas e metanálises** (filtro "review"/"meta-analysis"), depois estudos primários citados nelas.
- Para cada fonte, registre em `referencias.json`: DOI, autores, ano, título, periódico, tipo de estudo.
- Acesso a textos completos de forma legal: versão do autor (Google Scholar → "[PDF]"), Unpaywall, repositórios
  institucionais, PubMed Central. Se não houver acesso ao texto completo, use **apenas o que está no resumo** e sinalize.

## 3. Hierarquia de evidência (priorize de cima para baixo)
1. Metanálises e revisões sistemáticas (pré-registradas são melhores)
2. Ensaios randomizados / experimentos pré-registrados e replicações diretas
3. Experimentos isolados de laboratório
4. Estudos longitudinais e de coorte
5. Estudos transversais/correlacionais
6. Estudos de caso, opinião de especialistas, matérias jornalísticas (só para contexto — nunca como prova)

Consulte também **instituições** (OMS, NIH, sociedades científicas) para temas de saúde.

## 4. Controvérsias e replicações
Para cada achado famoso, pesquise: `"<efeito>" replication`, `"<efeito>" meta-analysis`, `failed to replicate`.
Registre em `pesquisa.md → Controvérsias`.

## 5. Tabela de evidências (`evidencias.csv`, separador `;`)
| Coluna | Conteúdo |
|---|---|
| id | E01, E02… (as cenas do roteiro apontam para este ID) |
| afirmacao | exatamente o que o vídeo vai afirmar |
| referencias | IDs de `referencias.json` (R01, R02) — de preferência 2+ para afirmações amplas |
| fonte | citação curta |
| doi_url | links |
| tipo_estudo | metanálise, experimento, observacional… |
| principais_resultados | o que foi encontrado (sem exagero) |
| limitacoes | amostra, contexto, medidas, correlação ≠ causa |
| grau_seguranca | **Alto** (vários estudos/metanálises convergentes) · **Moderado** (poucos estudos, algum conflito) · **Baixo** (estudo único/preliminar) · **Controverso** (resultados conflitantes/replicação falhou) · **Hipótese** |
| trecho_que_sustenta | citação literal do resumo/artigo |
| cenas | cenas do roteiro que usam a evidência |
| observacoes | pendências ("ler texto completo") |

## 6. Verificação automática
`python produtora.py referencias verificar EPxx` — confere cada DOI no Crossref (título e ano), baixa o resumo
oficial (OpenAlex) para `resumos/`, e aponta evidências sem fonte verificada ou com grau "Alto" sustentado por uma fonte só.

## 7. Regras inegociáveis
- Não inventar referências, autores, DOIs, resultados ou estatísticas.
- Não usar um único estudo para conclusões amplas.
- Se não houver evidência suficiente, **dizer isso no vídeo**.
- Diferenciar no roteiro: "os estudos mostram" × "um estudo sugere" × "é uma hipótese".
- Números na tela só se estiverem na tabela de evidências.
