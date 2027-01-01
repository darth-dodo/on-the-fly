#!/bin/sh
# Runs game/backup.py on the Sprite. backup.yml does this once a day.
#   backup.sh            makes the copy of today
#   backup.sh --try      brings the newest copy back into a folder that is then deleted
#   backup.sh --afresh   makes the copy of today and deletes all others
# Needs flyctl and SPRITE_TOKEN, and BACKUP_URL, BACKUP_KEY_ID and BACKUP_SECRET. Without all three it does nothing.
set -eu
sprite=${SPRITE:-on-the-fly}
home=${SPRITE_HOME:-/home/sprite} # the tests use another folder

if [ -z "${BACKUP_URL:-}${BACKUP_KEY_ID:-}${BACKUP_SECRET:-}" ]; then
  echo "There is no bucket for the backup yet, so nothing was saved. docs/ARCHITECTURE.md says how to switch it on."
  exit 0
fi

run() { # the keys go in by stdin, so they stand in no command and are never saved on the Sprite
  printf '%s\n' "${BACKUP_URL:-}" "${BACKUP_KEY_ID:-}" "${BACKUP_SECRET:-}" |
    flyctl sprites exec -s "$sprite" --stdin -- python3 "$home/on-the-fly/game/backup.py" "$@"
}

run "$@" && exit 0
echo "That failed, trying once more in a minute"
sleep 60 # a deploy may be running, or the connection dropped
run "$@"
