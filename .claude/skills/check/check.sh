#!/bin/sh
# Runs every check as a part of its own, several at a time, and passes only when each part returned 0.
cd "$(dirname "$0")/../../.." || exit 1
unset BROWSER # or `make browser` runs only that one
logs=$(mktemp -d)

part() {
  make "$1" > "$logs/$1.log" 2>&1
  echo $? > "$logs/$1.code"
}
together() {
  for name in "$@"; do part "$name" & done
  wait
}

make node_modules/.package-lock.json || exit 1 # or two parts would install the tools at the same time
first="lint test-python test-deploy test-js"
then="test-behaviour test-behaviour-old"
part browser # alone, because on a busy computer a test can miss its moment
# shellcheck disable=SC2086 # a list of words
together $first
# shellcheck disable=SC2086
together $then

failed=0
for name in browser $first $then; do
  code=$(cat "$logs/$name.code" 2> /dev/null || echo none) # no code: the part was stopped
  echo "$name: exit code $code"
  [ "$code" = 0 ] || failed=1
done
echo "Checked: $(pwd), $(git rev-parse --short HEAD) and what is not committed"
echo "Logs: $logs"
[ $failed = 0 ] && echo "PASSED" || echo "FAILED"
exit $failed
