# Mídias de apoio: fontes gratuitas, licenças e registro

## Regra do projeto
**Nenhuma mídia entra em um vídeo sem origem e licença registradas** em `05_MIDIAS/registro_midias.json`.
O QA reprova o vídeo se encontrar mídia sem registro.

## Como a mídia chega a uma cena
1. **Automático (Pexels, gratuito):** cenas `visual: broll` ou `imagem` com `busca:` (termos em inglês funcionam melhor).
   - Crie uma chave gratuita em <https://www.pexels.com/api/> (sem cartão).
   - Defina a variável de ambiente `PEXELS_API_KEY` (Windows: `setx PEXELS_API_KEY "sua_chave"`; Mac/Linux: `export PEXELS_API_KEY=...` no `~/.zshrc`).
   - `python produtora.py midias buscar EP01` (ou o botão no painel). O sistema baixa 1 mídia por cena, evita repetir mídias já
     usadas no canal e registra autor, URL e licença.
   - Licença Pexels: uso comercial gratuito, sem atribuição obrigatória (o canal credita mesmo assim no registro). Não é permitido
     revender a mídia sem modificação nem sugerir endosso de pessoas identificáveis.
2. **Manual:** salve o arquivo em `05_MIDIAS/EPxx_*/` com o nome `cena_<ID>_descricao.ext` (ex.: `cena_13_escritorio.mp4`)
   ou indique `midia: arquivo.ext` no roteiro. Depois registre:
   `python produtora.py midias registrar EP01 05_MIDIAS/EP01_atencao-roubada/cena_13_escritorio.mp4 --cena 13 --origem "Pixabay" --licenca "Pixabay Content License" --autor "Nome" --url "https://..."`
3. **Sem mídia:** a cena vira uma animação atmosférica da identidade (nunca tela preta). O QA lista essas substituições.

## Outras fontes gratuitas compatíveis com monetização (confira sempre a licença do item)
| Fonte | Tipo | Observação |
|---|---|---|
| Pexels | vídeo/foto | Pexels License |
| Pixabay | vídeo/foto/música | Pixabay Content License |
| Biblioteca de Áudio do YouTube | música/efeitos | no YouTube Studio; algumas faixas exigem atribuição na descrição |
| Wikimedia Commons | foto/ilustração científica | licenças variam (CC BY, CC BY-SA, domínio público) — exige atribuição |
| NASA, NIH, NOAA (imagens públicas dos EUA) | ciência | geralmente domínio público; ver política de cada acervo |
| Smithsonian Open Access | acervo | CC0 |

**Evite**: imagens do Google, prints de vídeos de terceiros, músicas comerciais, logotipos de apps (as animações do sistema são genéricas).

## Música
A trilha padrão é composta pelo próprio sistema (`audio.py`) — obra original, sem risco de Content ID.
Para usar uma faixa da Biblioteca de Áudio: salve em `05_MIDIAS/_biblioteca/musica/`, registre a licença e indique
no cabeçalho do roteiro `trilha: arquivo:nome-da-faixa.mp3`.
