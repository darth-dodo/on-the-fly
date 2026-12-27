#!/bin/sh
# Starts nod with the OpenRouter key read from cantastorie/.env at launch. The key is never saved or printed.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
OPENROUTER_API_KEY=$(sed -n 's/^OPENROUTER_API_KEY=//p' "$root/cantastorie/.env" | head -1 | tr -d "\"'\r")
[ -n "$OPENROUTER_API_KEY" ] || { echo "No OpenRouter key found in cantastorie/.env"; exit 1; }
export OPENROUTER_API_KEY LLM_PROVIDER=openrouter LLM_MODEL="${LLM_MODEL:?Set LLM_MODEL to an OpenRouter model ID}"
export NOD_ANALYTICS_ENABLED=false COREPACK_ENABLE_DOWNLOAD_PROMPT=0
cd "$root/nod"
exec node scripts/start.mjs --production
