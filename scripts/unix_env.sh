# Spouštějte z kořene projektu přes launcher.sh nebo build_linux.sh.
UV_CMD=uv
if ! command -v uv >/dev/null 2>&1; then
    UV_CMD="$HOME/.local/bin/uv"
    if [ ! -x "$UV_CMD" ]; then
        echo 'Nainstalujte uv z https://docs.astral.sh/uv/' >&2
        exit 1
    fi
fi
# Distribuční Tk obvykle vykresluje písmo přes Xft.
if [ "$(uname -s)" = Linux ] && [ -z "${UV_PYTHON:-}" ] && /usr/bin/python3 -c 'import sys, tkinter; sys.exit(sys.version_info[:2] != (3, 15))' 2>/dev/null; then
    export UV_PYTHON=/usr/bin/python3
fi
case "$(uname -s)" in
    Darwin) export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-.venv-macos}" ;;
    Linux) export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-.venv-linux}" ;;
esac
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
