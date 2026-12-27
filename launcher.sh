#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./scripts/unix_env.sh
if [ "$(uname -s)" = Linux ] && [ -d build/linux-tk ]; then
    export PYTHONPATH="$PWD/build/linux-tk:$PYTHONPATH"
fi
exec "$UV_CMD" run python -m zpevnik_editor
