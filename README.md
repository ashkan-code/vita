# Crypto 15m Scanner

Scans the top 200 Binance USDT symbols that also exist as XT USDT perpetuals. It confirms only closed 15-minute sweep signals aligned with BTC and the symbol trend.

Required GitHub Actions secrets:

- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

The workflow runs every five minutes.