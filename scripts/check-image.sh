#!/usr/bin/env bash
# Starts the image the way a public address would, and checks the few things that must hold there:
#   ./scripts/check-image.sh agara
set -euo pipefail
image=$1

# Runs it, and wants it to stop for this reason and no other.
refuses() {
  local reason=$1; shift
  if out=$(docker run --rm "$@" "$image" 2>&1); then
    echo "It started." && exit 1
  fi
  grep -q "$reason" <<<"$out" || { echo "It stopped for another reason:"; tail -5 <<<"$out"; exit 1; }
}

echo "It refuses to start without a login"
refuses "SUPABASE_PUBLISHABLE_KEY" -e PUBLIC_URL=https://agara.example

echo "It refuses the demo login on a public address"
refuses "This is the demo login" -e APP_ENV=development -e PUBLIC_URL=https://agara.example

echo "It starts, and serves the pages"
id=$(docker run -d -e APP_ENV=development -p 127.0.0.1::8000 "$image")
trap 'docker rm -f "$id" >/dev/null' EXIT
url="http://$(docker port "$id" 8000/tcp | head -1)"
for _ in $(seq 1 30); do
  curl -sf "$url/healthz" >/dev/null && break
  sleep 1
done
curl -sf "$url/healthz"
curl -sf "$url/" | grep -q '<div id="root">'
curl -sf "$url/privacy.html" | grep -q 'Privacy · Agara'
curl -sf "$url/g/not-a-link" -o /dev/null || [ $? -eq 22 ]
[ "$(docker exec "$id" id -un)" = agara ]
if docker exec "$id" sh -c 'ls -a /app /app/backend | grep -q "^\.env"'; then
  echo "A .env file is in the image." && exit 1
fi
echo " OK"
