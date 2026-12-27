#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./scripts/unix_env.sh
exec "$UV_CMD" run python -m zpevnik_editor
