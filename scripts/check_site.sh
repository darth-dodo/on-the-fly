#!/bin/sh
# Checks a running site from outside, the way a player reaches it. Usage: check_site.sh <address> [commit]
set -u
site=$1
commit=${2:-}

works() {
  health=$(curl -sf --compressed -m 10 "$site/health") || { echo "$site/health does not answer"; return 1; }
  case $health in *"$commit"*) ;; *) echo "Expected $commit, got $health"; return 1 ;; esac
  for path in / /how /privacy /whats-new /suspects /flynn /postcards /take-home /story /case.js /case-2.js /score.js /settings.js /game.js /story.js /robots.txt /llms.txt /sitemap.txt /api/job; do
    curl -sf --compressed -m 10 -o /dev/null "$site$path" || { echo "$site$path does not answer"; return 1; }
  done
  curl -sf --compressed -m 10 "$site/api/cases" | grep -q '"id"' || { echo "$site/api/cases has no cases"; return 1; }
}

end=$(($(date +%s) + ${CHECK_SECONDS:-60}))
while :; do
  works && echo "$site works" && exit 0
  [ "$(date +%s)" -lt $end ] || break
  sleep 3
done
exit 1
