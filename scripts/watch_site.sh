#!/bin/sh
# Checks the live site and keeps one bug issue about it: opened when it is down, commented on while it stays down,
# closed when it works again. GitHub runs this every 6 hours (.github/workflows/watch.yml). Needs gh and a login.
# Fails when the site is down, and when GitHub cannot be asked, so that the run shows red.
set -eu
cd "$(dirname "$0")/.."
site=${SITE:-https://on-the-fly-canvf.sprites.app}
title="Scheduled check: the live site is down"
run=${RUN_URL:-a run by hand}

issue=$(gh issue list --state open --label bug --limit 500 --json number,title \
  --jq "map(select(.title == \"$title\"))[0].number // empty")

if found=$(sh scripts/check_site.sh "$site"); then
  echo "$site works"
  [ -z "$issue" ] || gh issue close "$issue" --comment "The site works again. Checked by $run"
  exit 0
fi

problem="$(echo "$found" | tail -1)

Checked by $run"
echo "$problem"
if [ -n "$issue" ]; then
  gh issue comment "$issue" --body "Still down. $problem"
else
  gh issue create --title "$title" --label bug --body "$problem"
fi
exit 1
