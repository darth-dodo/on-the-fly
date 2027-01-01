#!/bin/sh
# Puts the Worker of this commit, with its copy of the pictures, at Cloudflare. CI runs this after scripts/deploy.sh.
# By hand: scripts/deploy_worker.sh. Needs Node and a login of wrangler, or CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID.
set -eu
cd "$(dirname "$0")/../cloudflare"
sprite=${SPRITE_SITE:-https://on-the-fly-canvf.sprites.app}
site=${SITE:-https://onthefly.cc}
plain=${PLAIN_SITE:-http://onthefly.cc}
commit=$(git rev-parse HEAD)
answer=$(mktemp)
trap 'rm -f "$answer"' EXIT

if [ -n "${CI:-}" ] && [ -z "${CLOUDFLARE_API_TOKEN:-}" ]; then
  echo "::warning::The Worker was not deployed: the secret CLOUDFLARE_API_TOKEN is missing. docs/ARCHITECTURE.md says how to make it."
  exit 0
fi

# The pictures must belong to the version that is live, also when two merges finish in the wrong order.
live=$(curl -s -m 10 ${SPRITE_WEB_TOKEN:+-H "Authorization: Bearer $SPRITE_WEB_TOKEN"} "$sprite/health" | sed -n 's/.*"commit": "\([0-9a-f]\{40\}\)".*/\1/p')
if [ "$live" != "$commit" ]; then
  echo "The game runs version ${live:-unknown}, not $commit. The Worker was not changed."
  [ -n "$live" ] && git merge-base --is-ancestor "$commit" "$live" 2> /dev/null && exit 0 # its own run deploys the Worker
  exit 1
fi

npm ci --ignore-scripts --no-audit --no-fund --silent
field() { node -pe 'const said = JSON.parse(require("fs").readFileSync(0, "utf8")); '"$1"; }
now() { npx wrangler deployments status --json | field 'said.versions[0].version_id'; }

before=$(now)
[ -n "$before" ] || { echo "Cloudflare does not say which version is live. Nothing was changed."; exit 1; }
deployed=$(npx wrangler versions view "$before" --json | field '(said.annotations || {})["workers/tag"] || ""')
if [ -n "$deployed" ] && git merge-base --is-ancestor "$deployed" HEAD 2> /dev/null \
  && git diff --quiet "$deployed" HEAD -- . ../game/assets; then
  echo "Nothing in cloudflare/ or game/assets/ changed since $deployed. The Worker stays as it is."
  exit 0
fi
# Without it all players would share one limit.
npx wrangler secret list | grep -q '"WORKER_SECRET"' || { echo "The Worker has no WORKER_SECRET. Nothing was changed."; exit 1; }

says() { # address, what curl should say about it, in its own words for -w
  said=$(curl -s -m 10 -o "$answer" -w "$2" "$1") || true
  [ "$said" = "$3" ] || { echo "$1 should say \"$3\" and says \"$said\""; return 1; }
}
# Cloudflare asks GitHub's machines to prove that they are a browser, but only for pages and the API, not for files.
# So the files always show that each way through the Worker works, and the pages are checked where that is possible.
files() {
  says "$site/game.js?v=$(echo "$commit" | cut -c 1-7)" '%{http_code}' 200 || return 1 # from the Sprite, or the kept copy
  says "$site/robots.txt" '%{http_code}' 200 || return 1
  says "$site/assets/no-such.jpg" '%{http_code}' 404 || return 1 # the game says so, not Cloudflare
  says "$plain/robots.txt" '%{http_code} %{redirect_url}' "301 $site/robots.txt" || return 1
  says "$site/assets/share.jpg" '%{http_code}' 200
}
works() {
  files || { sleep 20; files; } || return 1
  [ "$refused" = yes ] || sh ../scripts/check_site.sh "$site"
}
new_picture() { # Cloudflare has the files of this commit
  curl -s -m 10 -o "$answer" "$site/assets/share.jpg" && cmp -s "$answer" ../game/assets/share.jpg && return
  echo "$site/assets/share.jpg is not the picture of this commit"
  return 1
}

refused=no
says "$site/health" '%header{cf-mitigated}' challenge > /dev/null && refused=yes
[ "$refused" = no ] || echo "Cloudflare does not let this machine see the pages, so only files are checked."
works || { echo "$site does not work already. Nothing was changed."; exit 1; }

echo "Deploying the Worker. The way back is $before"
if npx wrangler deploy --tag "$(git rev-parse --short=12 HEAD)" --message "$(git log -1 --format=%s | cut -c 1-100)"; then
  sleep 20 # until it has reached all of Cloudflare's places
  if works && new_picture; then
    echo "The Worker of $commit is live"
    exit 0
  fi
fi
echo "The deploy failed or the new Worker does not work, going back to $before"
npx wrangler rollback "$before" --yes --message "the checks of $commit failed"
sleep 20
works || echo "ONTHEFLY.CC DOES NOT WORK, with the old Worker either"
exit 1
