#!/bin/sh
# Checks a running site from outside, the way a player reaches it. Usage: check_site.sh <address> [commit]
# SITE_TOKEN is for a private address. Never set it for onthefly.cc.
set -u
site=$1
commit=${2:-}

answer=$(mktemp)
trap 'rm -f "$answer"' EXIT

# A blocked visitor and a server that is down look alike without the code. cf-mitigated and cf-ray come from Cloudflare.
get() { # path
  said=$(curl -sf --compressed -m 10 -o "$answer" ${SITE_TOKEN:+-H "Authorization: Bearer $SITE_TOKEN"} "$site$1" \
    -w 'HTTP %{http_code}, server "%header{server}", cf-mitigated "%header{cf-mitigated}", cf-ray "%header{cf-ray}"')
  code=$?
  [ $code = 0 ] || echo "$site$1 does not answer: curl $code, $said"
  return $code
}

works() {
  get /health || return 1
  health=$(cat "$answer")
  case $health in *"$commit"*) ;; *) echo "Expected $commit, got $health"; return 1 ;; esac
  for path in / /how /privacy /whats-new /suspects /flynn /postcards /take-home /story /case.js /case-2.js /score.js /settings.js /game.js /story.js /robots.txt /llms.txt /sitemap.txt /api/job; do
    get "$path" || return 1
  done
  get /api/cases || return 1
  grep -q '"id"' "$answer" || { echo "$site/api/cases has no cases"; return 1; }
}

end=$(($(date +%s) + ${CHECK_SECONDS:-60}))
while :; do
  works && echo "$site works" && exit 0
  [ "$(date +%s)" -lt $end ] || break
  sleep 3
done
exit 1
