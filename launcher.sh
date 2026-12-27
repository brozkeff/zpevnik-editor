#!/bin/sh
set -eu
cd "$(dirname "$0")"
UV_CMD=uv
if ! command -v "$UV_CMD" >/dev/null 2>&1; then
    UV_CMD="${HOME}/.local/bin/uv"
    if [ ! -x "$UV_CMD" ]; then
        echo 'Nástroj uv nebyl nalezen. Instalace: https://docs.astral.sh/uv/' >&2
        exit 1
    fi
fi
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
exec "$UV_CMD" run python -m zpevnik_editor
