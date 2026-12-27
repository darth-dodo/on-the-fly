#!/bin/sh
# Puts the current commit on the Sprite. CI runs this after a merge to main. By hand: scripts/deploy.sh
# Needs flyctl and a login, or SPRITE_TOKEN.
set -eu
cd "$(dirname "$0")/.."
sprite=${SPRITE:-on-the-fly}
site=${SITE:-https://on-the-fly-canvf.sprites.app}
home=${SPRITE_HOME:-/home/sprite} # the tests use another folder
commit=$(git rev-parse HEAD)

# Two merges close together can finish their checks in the wrong order.
live=$(curl -s -m 10 "$site/health" | sed -n 's/.*"commit": "\([0-9a-f]\{40\}\)".*/\1/p')
git fetch -q origin main || echo "Could not fetch main"
if [ -n "$live" ] && ! git cat-file -e "$live" 2> /dev/null; then
  echo "The live version, $live, is not in this repo, so it may be newer. Nothing was changed."
  exit 1
fi
if [ -n "$live" ] && [ "$live" != "$commit" ] && git merge-base --is-ancestor "$commit" "$live"; then
  echo "A newer version, $live, is already live. Nothing was changed. To go back, revert the newer commit."
  exit 0
fi

release() { flyctl sprites exec -s "$sprite" -- sh "$home/incoming/scripts/install_release.sh" "$1"; }

git archive HEAD prototype scripts themes | flyctl sprites exec -s "$sprite" --stdin -- \
  sh -c "rm -rf $home/incoming && mkdir $home/incoming && tar -x -C $home/incoming"
release "$commit"
if sh scripts/check_site.sh "$site" "$commit"; then
  release --done || echo "Could not reopen orders. They reopen by themselves within 5 minutes."
else
  echo "The public site does not work, going back to the previous version"
  release --back
  exit 1
fi
