#!/bin/sh
# Runs on the Sprite, started by deploy.sh. Tries the new version on a spare port, installs it, and goes back if it is unhealthy.
# Saved cases, pictures and spending records in the live folder are never removed.
set -eu
commit=$1
cd /home/sprite
echo "$commit" > incoming/prototype/commit.txt

job() { curl -s -m 5 "localhost:$1/api/job" || true; }
healthy() { # port, tries
  for _ in $(seq "$2"); do
    curl -s -m 5 "localhost:$1/health" | grep -q "$commit" && curl -sf -m 5 -o /dev/null "localhost:$1/story" && return 0
    sleep 1
  done
  return 1
}

echo "Trying $commit on a spare port"
(cd incoming/prototype && HOST=127.0.0.1 PORT=8092 exec python3 server.py) &
trial=$!
trap 'kill $trial 2>/dev/null || true' EXIT
healthy 8092 15 || { echo "The new version does not start. Nothing was changed."; exit 1; }
kill $trial

# A restart would throw away a case that is being written. The writer gives up after about half an hour.
tries=0
while job 8080 | grep -q '"running"'; do
  tries=$((tries + 1))
  [ $tries -le 120 ] || { echo "A case has been running for 40 minutes. Nothing was changed."; exit 1; }
  [ $tries -gt 1 ] || echo "Waiting for a case to be finished"
  sleep 20
done

gateway=same
cmp -s incoming/scripts/nod_gateway.py on-the-fly/scripts/nod_gateway.py || gateway=new
rm -rf previous && mkdir previous
tar -C on-the-fly --exclude=./prototype/cases --exclude=./prototype/assets --exclude=./prototype/.art -c . | tar -C previous -x
cp -R incoming/. on-the-fly/
restart() {
  [ $gateway = same ] || sprite-env services restart nod-gateway > /dev/null
  sprite-env services restart http > /dev/null
}
restart
if healthy 8080 30; then
  rm -rf incoming
  echo "Live: $commit"
else
  echo "Unhealthy, going back to the previous version"
  cp -R previous/. on-the-fly/
  restart
  commit='"ok"' # any healthy version will do now
  healthy 8080 30 && echo "The previous version is live again" || echo "THE GAME IS DOWN: the previous version is not answering either"
  exit 1
fi
