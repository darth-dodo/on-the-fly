#!/bin/sh
# Runs on the Sprite, started by deploy.sh:
#   install_release.sh <commit>  tries the new version on a spare port, installs it, and goes back if it is unhealthy
#   install_release.sh --back    puts the previous version back
# Saved cases, the queue, pictures and spending records in the live folder are never removed.
set -eu
cd "${SPRITE_HOME:-/home/sprite}"
live=${LIVE_PORT:-8080}
spare=${SPARE_PORT:-8092}

healthy() { # port, commit, tries
  for _ in $(seq "$3"); do
    curl -s -m 5 "localhost:$1/health" | grep -q "$2" && curl -sf -m 5 -o /dev/null "localhost:$1/story" && return 0
    sleep 1
  done
  return 1
}

put() { # folder
  gateway=same
  cmp -s "$1/scripts/nod_gateway.py" on-the-fly/scripts/nod_gateway.py || gateway=new
  cp -R "$1/." on-the-fly/ || return 1
  [ $gateway = same ] || sprite-env services restart nod-gateway > /dev/null || return 1
  sprite-env services restart http > /dev/null
}

go_back() {
  before=$(cat previous/prototype/commit.txt 2> /dev/null || echo '"ok"')
  if put previous && healthy "$live" "$before" 30; then
    echo "The previous version is live again"
  else
    echo "THE GAME IS DOWN: the previous version is not answering either"
    return 1
  fi
}

if [ "$1" = --back ]; then
  go_back
  exit 0
fi

commit=$1
echo "$commit" > incoming/prototype/commit.txt

echo "Trying $commit on a spare port"
(cd incoming/prototype && HOST=127.0.0.1 PORT=$spare exec python3 server.py) &
trial=$!
trap 'kill $trial 2>/dev/null || true' EXIT
healthy "$spare" "$commit" 15 || { echo "The new version does not start. Nothing was changed."; exit 1; }
kill $trial

# The game saves its queue and carries on after the restart, so stories do not matter here.
rm -rf previous && mkdir previous
tar -C on-the-fly --exclude=./prototype/cases --exclude=./prototype/assets --exclude=./prototype/.art -c . | tar -C previous -x
if put incoming && healthy "$live" "$commit" 30; then
  echo "Installed: $commit"
else
  echo "Unhealthy, going back to the previous version"
  go_back || true
  exit 1
fi
