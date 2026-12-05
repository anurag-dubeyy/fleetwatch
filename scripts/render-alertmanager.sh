#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

set -a
source .env
set +a

sed \
-e "s|__TELEGRAM_BOT_TOKEN__|${TELEGRAM_BOT_TOKEN}|g" \
-e "s|__TELEGRAM_CHAT_ID__|${TELEGRAM_CHAT_ID}|g" \
monitoring/alertmanager/alertmanager.tmpl.yml \
> monitoring/alertmanager/alertmanager.yml

echo 'alertmanager.yml generated'