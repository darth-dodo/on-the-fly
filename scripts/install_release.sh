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

install_packages() { # one folder for each lock file and Python, so going back finds its own packages again
  python=$(command -v python3)
  packages=$PWD/venvs/$("$python" -c 'import platform; print(platform.python_version())')-$(sha256sum < incoming/uv.lock | cut -c1-16)
  if [ ! -f "$packages/complete" ]; then # nothing, or an install that was cut off
    rm -rf "$packages"
    # Exactly the files in the lock file, and never a package that would run its own code to install itself.
    (cd incoming && PATH="$PATH:$HOME/.local/bin" UV_PROJECT_ENVIRONMENT="$packages" UV_PYTHON_DOWNLOADS=never \
      uv sync --quiet --frozen --no-dev --no-build --python "$python") || return 1
    "$packages/bin/python" -c 'import fastapi, uvicorn' || return 1
    touch "$packages/complete"
  fi
  echo "$packages" > incoming/game/venv.txt # server.py switches to it
}

remove_old_packages() { # all but those of the live and the previous version
  for folder in venvs/*/; do
    cat on-the-fly/game/venv.txt previous/game/venv.txt 2> /dev/null | grep -qxF "$PWD/${folder%/}" || rm -rf "$folder"
  done
}

put() { # folder
  gateway=same
  cmp -s "$1/scripts/nod_gateway.py" on-the-fly/scripts/nod_gateway.py || gateway=new
  cp -R "$1/." on-the-fly/ || return 1
  [ -f "$1/game/brief-next.md" ] || rm -f on-the-fly/game/brief-next.md # a copy deletes nothing, and the file means a trial
  [ $gateway = same ] || sprite-env services restart nod-gateway > /dev/null || return 1
  sprite-env services restart http > /dev/null
}

go_back() {
  before=$(cat previous/game/commit.txt 2> /dev/null || echo '"ok"')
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
echo "$commit" > incoming/game/commit.txt

install_packages || { echo "The packages could not be installed. Nothing was changed."; exit 1; }

echo "Trying $commit on a spare port"
(cd incoming/game && HOST=127.0.0.1 PORT=$spare exec python3 server.py) &
trial=$!
trap 'kill $trial 2>/dev/null || true' EXIT
healthy "$spare" "$commit" 15 || { echo "The new version does not start. Nothing was changed."; exit 1; }
kill $trial

# The folder used to be called prototype. The Sprite's service still starts there, so a link keeps that name working.
if [ ! -L on-the-fly/prototype ]; then
  [ ! -d on-the-fly/prototype ] || mv on-the-fly/prototype on-the-fly/game
  ln -s game on-the-fly/prototype || { mv on-the-fly/game on-the-fly/prototype; exit 1; }
fi

# The game saves its queue and carries on after the restart, so stories do not matter here.
rm -rf previous && mkdir previous
tar -C on-the-fly --exclude=./prototype --exclude=./game/cases --exclude=./game/assets --exclude=./game/.art -c . | tar -C previous -x
if put incoming && healthy "$live" "$commit" 30; then
  echo "Installed: $commit"
  remove_old_packages
else
  echo "Unhealthy, going back to the previous version"
  go_back || true
  exit 1
fi
