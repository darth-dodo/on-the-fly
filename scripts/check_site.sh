#!/bin/sh
# Checks a running site from outside, the way a player reaches it. Usage: check_site.sh <address> [commit]
set -u
site=$1
commit=${2:-}

works() {
  health=$(curl -sf -m 10 "$site/health") || { echo "$site/health does not answer"; return 1; }
  case $health in *"$commit"*) ;; *) echo "Expected $commit, got $health"; return 1 ;; esac
  for path in / /story /case.js /case-2.js /score.js /game.js /story.js; do
    curl -sf -m 10 -o /dev/null "$site$path" || { echo "$site$path does not answer"; return 1; }
  done
  curl -sf -m 10 "$site/api/cases" | grep -q '"id"' || { echo "$site/api/cases has no cases"; return 1; }
}

for _ in $(seq 10); do
  works && echo "$site works" && exit 0
  sleep 3
done
exit 1
