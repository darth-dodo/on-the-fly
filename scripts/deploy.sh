#!/bin/sh
# Puts the current commit on the Sprite. CI runs this after a merge to main. By hand: scripts/deploy.sh
# Needs flyctl and a login, or SPRITE_TOKEN.
set -eu
cd "$(dirname "$0")/.."
sprite=${SPRITE:-on-the-fly}
commit=$(git rev-parse HEAD)
git archive HEAD prototype scripts themes | flyctl sprites exec -s "$sprite" --stdin -- \
  sh -c 'rm -rf /home/sprite/incoming && mkdir /home/sprite/incoming && tar -x -C /home/sprite/incoming'
flyctl sprites exec -s "$sprite" -- sh /home/sprite/incoming/scripts/install_release.sh "$commit"
