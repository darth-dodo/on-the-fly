#!/bin/sh
# Puts the current commit on the Sprite. CI runs this after a merge to main. By hand: scripts/deploy.sh
# Needs flyctl and a login, or SPRITE_TOKEN. SPRITE_WEB_TOKEN too, if the Sprite's address is private.
# TURNSTILE_SECRET switches on the check that a person orders, and the value "off" switches it off. Without it nothing changes.
set -eu
cd "$(dirname "$0")/.."
sprite=${SPRITE:-on-the-fly}
site=${SITE:-https://on-the-fly-canvf.sprites.app}
home=${SPRITE_HOME:-/home/sprite} # the tests use another folder
verify=${TURNSTILE_VERIFY:-https://challenges.cloudflare.com/turnstile/v0/siteverify}
commit=$(git rev-parse HEAD)

# Two merges close together can finish their checks in the wrong order.
live=$(curl -s -m 10 ${SPRITE_WEB_TOKEN:+-H "Authorization: Bearer $SPRITE_WEB_TOKEN"} "$site/health" | sed -n 's/.*"commit": "\([0-9a-f]\{40\}\)".*/\1/p')
git fetch -q origin main 2> /dev/null || true
if [ -n "$live" ] && [ "$live" != "$commit" ] && git merge-base --is-ancestor "$commit" "$live" 2> /dev/null; then
  echo "A newer version, $live, is already live. Nothing was changed. To go back, revert the newer commit."
  exit 0
fi

release() { flyctl sprites exec -s "$sprite" -- sh "$home/incoming/scripts/install_release.sh" "$1"; }

upload() { # gzip, because plain tar accepts an archive that was cut off between two files
  git archive --format=tar.gz HEAD game scripts themes pyproject.toml uv.lock | flyctl sprites exec -s "$sprite" --stdin -- \
    sh -c "rm -rf $home/incoming && mkdir $home/incoming && tar -xz -C $home/incoming"
}
again() {
  echo "The upload failed, trying again"
  sleep 10 # the dropped command may still be writing on the Sprite
  upload
}

person_check() { # the two keys go in by stdin, so they stand in no command and no log
  secret=$(printf %s "${TURNSTILE_SECRET:-}" | tr -d '[:space:]')
  [ -n "$secret" ] || return 0
  keys=
  if [ "$secret" != off ]; then
    # A wrong key would stop every order, and only Cloudflare can tell. When it does not answer, the deploy goes on.
    if printf 'secret=%s&response=none' "$secret" | curl -s -m 10 -d @- "$verify" | grep -q invalid-input-secret; then
      echo "Cloudflare does not know the key in TURNSTILE_SECRET. Nothing was changed."
      return 1
    fi
    keys="$TURNSTILE_SITE $secret"
  fi
  echo "$keys" | flyctl sprites exec -s "$sprite" --stdin -- \
    sh -c "umask 077; cat > $home/turnstile.new && mv $home/turnstile.new $home/turnstile"
}

person_check
upload || again || again # flyctl does not reconnect when an upload drops
release "$commit"
if ! SITE_TOKEN=${SPRITE_WEB_TOKEN:-} sh scripts/check_site.sh "$site" "$commit"; then
  echo "The public site does not work, going back to the previous version"
  release --back
  exit 1
fi
