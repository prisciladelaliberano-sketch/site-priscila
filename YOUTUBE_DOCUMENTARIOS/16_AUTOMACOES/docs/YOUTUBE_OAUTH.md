# Configurar a publicação no YouTube (gratuito)

A YouTube Data API v3 é gratuita dentro da cota diária. Não exige cartão de crédito.

## Passo a passo (uma vez, ~15 min)
1. Acesse <https://console.cloud.google.com/> com a conta Google **dona do canal**.
2. Crie um projeto (ex.: `produtora-documentarios`). **Não ative faturamento** — não é necessário.
3. *APIs e serviços → Biblioteca* → ative **YouTube Data API v3**.
4. *APIs e serviços → Tela de consentimento OAuth*: tipo **Externo**, preencha nome e e-mail, adicione seu e-mail em
   **Usuários de teste**. Mantenha em modo "Teste" (suficiente para uso próprio).
5. *Credenciais → Criar credenciais → ID do cliente OAuth* → tipo **App para computador**. Baixe o JSON.
6. Renomeie para `client_secret.json` e coloque em:
   - Windows: `C:\Users\<você>\.produtora_youtube\client_secret.json`
   - Mac/Linux: `~/.produtora_youtube/client_secret.json`
7. Instale as bibliotecas opcionais: `pip install -r requirements-youtube.txt` (o instalador oferece).
8. Rode `python produtora.py youtube autorizar` → o navegador abre → autorize. O token fica nessa mesma pasta, **fora do projeto**.

## Uso
```
python produtora.py youtube cotas                          # custos de cota
python produtora.py youtube publicar EP01 --simular        # gera o pacote e lista pendências (nada é enviado)
python produtora.py youtube publicar EP01 --confirmar "PUBLICAR EP01"                       # envia como PRIVADO
python produtora.py youtube publicar EP01 --confirmar "PUBLICAR EP01" --agendar 2027-01-04T18:00   # privado + agendado
```
Bloqueios automáticos: status precisa ser **Aprovado**, QA aprovado, SEO com capítulos reais, episódio não pode ser demonstração.
Para playlists, coloque o ID da playlist da série em `config.json → youtube.playlist_serie`.

## Limites e exigências documentadas
- **Cota**: 10.000 unidades/dia por padrão. Envio de vídeo ≈ 1.600; thumbnail 50; legenda 400; item de playlist 50
  (confira a tabela oficial, que pode mudar). ≈ 5 publicações completas por dia.
- **Projetos não verificados**: vídeos enviados por apps de API não auditados ficam **restritos a privado** até a aprovação
  de uma **auditoria gratuita** do Google (formulário "YouTube API Services – Audit and Quota Extension"). Enquanto isso, envie
  pela API (privado) e mude a visibilidade no YouTube Studio — ou faça o envio final manualmente com o pacote gerado.
- **Thumbnails personalizadas** exigem canal com recursos intermediários liberados (verificação por telefone).
- **Token do modo "Teste"** pode expirar em 7 dias: se a publicação pedir nova autorização, rode `youtube autorizar` de novo.
- **Conteúdo sintético realista**: o campo `containsSyntheticMedia` é enviado conforme `youtube_metadata.json`
  (padrão `false`, pois a narração é humana e as animações são gráficas).

## Segurança
- Nunca copie `client_secret.json` ou `token.json` para dentro de `YOUTUBE_DOCUMENTARIOS` — o `.gitignore` também os bloqueia.
- Para revogar o acesso: <https://myaccount.google.com/permissions>.
