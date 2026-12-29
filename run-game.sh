#!/bin/sh
# Starts the game with the OpenRouter key read from cantastorie/.env at launch. The key is never saved or printed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
OPENROUTER_API_KEY=$(sed -n 's/^OPENROUTER_API_KEY=//p' "$here/../cantastorie/.env" | head -1 | tr -d "\"'\r")
[ -n "$OPENROUTER_API_KEY" ] || { echo "No OpenRouter key found in cantastorie/.env"; exit 1; }
export OPENROUTER_API_KEY
exec uv run --no-dev --project "$here" python "$here/game/server.py"
