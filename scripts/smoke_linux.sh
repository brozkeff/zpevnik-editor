#!/bin/sh
# Spuštění distribučního ZIPu na čistém systému bez Pythonu.
set -eu
archive=$(realpath "$1")
version=$2
shift 2

for image in "$@"; do
    echo "==> Kontrola $image"
    docker run --rm -i --mount "type=bind,src=$archive,dst=/editor.zip,readonly" \
        "$image" sh -eu -s -- "$version" <<'CONTAINER'
export DEBIAN_FRONTEND=noninteractive
export LC_ALL=C.UTF-8
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    fonts-dejavu-core libxft2 libxss1 unzip x11-utils xauth xvfb
for tool in python python3 uv; do
    if command -v "$tool"; then
        echo "Testovací obraz obsahuje $tool" >&2
        exit 1
    fi
done
mkdir /tmp/editor
unzip -q /editor.zip -d /tmp/editor
cd /tmp/editor/zpevnik-editor-v"$1"-linux-x86_64
xvfb-run -a sh -eu -s -- "$1" <<'DISPLAY'
export HOME=/tmp
LD_DEBUG=libs ./ZpevnikEditor > /tmp/launch.log 2>&1 &
app=$!
trap 'kill "$app" 2>/dev/null || true' EXIT
for attempt in $(seq 1 30); do
    if xwininfo -root -tree | grep -Fq "Zpěvník+ v$1" &&
        grep -F 'calling init:' /tmp/launch.log | grep -Fq 'libXft.so.2'; then
        echo "Editor v$1 se spustil s Xft."
        exit 0
    fi
    kill -0 "$app" 2>/dev/null || break
    sleep 1
done
tail -60 /tmp/launch.log >&2
exit 1
DISPLAY
CONTAINER
done
