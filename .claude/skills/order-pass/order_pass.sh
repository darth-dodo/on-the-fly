#!/bin/sh
# The pass that lets the owner's browsers order more than five stories a day. Needs a fly login.
#   new   makes a new pass. The old one ends at once, in every browser
#   link  gives the link of the pass there is
#   end   removes the pass, so nobody has one
# The link goes to the clipboard and is not printed. With --show it is printed instead.
set -eu
sprite=${SPRITE:-on-the-fly}
file=${SPRITE_HOME:-/home/sprite}/order-pass # the tests use another folder

fail() { echo "$1" >&2; exit "${2:-1}"; }
on_sprite() { fly sprites exec -s "$sprite" -- sh -c "$1"; }

case "$#:${1-}:${2-}" in
  1:new: | 1:link: | 2:new:--show | 2:link:--show | 1:end:) ;;
  *) fail "Use: order_pass.sh new|link [--show], or order_pass.sh end" 2 ;;
esac

if [ "$1" = end ]; then
  on_sprite "rm -f $file" || fail "Not known whether the pass is gone. Run it again."
  echo "The pass is gone. Every browser has the limit of five again."
  exit
fi

# Before anything changes
[ "${2-}" = --show ] || command -v pbcopy > /dev/null || fail "There is no clipboard here. Nothing was changed. Use --show."

if [ "$1" = new ]; then
  # Beside the old one first, so a pass that could not be made does not replace it.
  value=$(on_sprite "umask 077; openssl rand -hex 32 > $file.new && [ \$(wc -c < $file.new) -eq 65 ] && mv $file.new $file && cat $file") ||
    fail "No new pass came back. If the connection dropped, it may be there all the same: run 'new' again."
else
  value=$(on_sprite "cat $file") || fail "There is no pass, or the Sprite could not be reached."
fi
value=$(printf %s "$value" | tr -d '\r\n ')
printf %s "$value" | grep -Eqx '[0-9a-f]{64}' || fail "What came back is not a pass made by this script. Run 'new'."

link="https://onthefly.cc/story#pass=$value"
[ "$1" = link ] || echo "There is a new pass. The old one no longer works."
if [ "${2-}" = --show ]; then
  echo "$link"
else
  printf %s "$link" | pbcopy
  echo "The link is on the clipboard."
fi
