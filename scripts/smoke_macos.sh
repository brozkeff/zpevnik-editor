#!/bin/sh
# Kontrola podpisu a spuštění z rozbaleného distribučního ZIPu.
set -eu
archive=$1
package=$(basename "$archive" .zip)
scratch=$(mktemp -d)
app_pid=
cleanup() {
    if [ -n "$app_pid" ]; then
        kill "$app_pid" 2>/dev/null || true
        wait "$app_pid" 2>/dev/null || true
    fi
}
trap cleanup EXIT
ditto -x -k "$archive" "$scratch"
app="$scratch/$package/ZpevnikEditor.app"
codesign --verify --deep --strict "$app"
test -f "$scratch/$package/prirucka.html"
env PATH=/usr/bin:/bin HOME="$scratch" "$app/Contents/MacOS/ZpevnikEditor" >"$scratch/launch.log" 2>&1 &
app_pid=$!
for attempt in 1 2 3 4 5; do
    sleep 1
    if ! kill -0 "$app_pid" 2>/dev/null; then
        cat "$scratch/launch.log" >&2
        exit 1
    fi
done
if grep -Eq "Traceback|Failed to execute script" "$scratch/launch.log"; then
    cat "$scratch/launch.log" >&2
    exit 1
fi
echo "Editor spuštěn z $app"
