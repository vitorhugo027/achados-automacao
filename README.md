# Automação de posts de achados (custo zero)

Todo dia o GitHub Actions lê o calendário (`dados/calendario.csv`), busca produtos na Shopee
(e na lista do Mercado Livre em `dados/produtos_mercadolivre.csv`), escolhe os melhores por regra
(mais vendidos, nota 4,5 ou mais, um de cada tipo), monta o carrossel e a legenda, manda a prévia
no seu Telegram e publica no Instagram depois que você aprova.

Tudo grátis: GitHub Actions e GitHub Pages (repositório público), API de afiliados da Shopee,
API do Instagram e bot do Telegram. Nenhum segredo fica no código: as chaves vão em
Settings > Secrets and variables > Actions.

## Testar sem conectar nada

```
pip install -r requirements.txt
python -m automacao.principal gerar --data 2027-01-04
```
O post de exemplo sai em `saida/2027-01-04/`.

## Ligar de verdade

1. Segredos: `SHOPEE_APP_ID`, `SHOPEE_SECRET`, `IG_USER_ID`, `IG_TOKEN`, `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`.
2. Variáveis: `PERFIL` (seu @), `URL_PUBLICA` (endereço do GitHub Pages) e `SIMULADO=0`.
3. Ative o GitHub Pages (Settings > Pages > Deploy from branch > main).
4. Link da bio: `URL_PUBLICA/saida/` (lista os links dos últimos posts).

Fase 1 cobre carrosséis. Reels entram na fase 2.
