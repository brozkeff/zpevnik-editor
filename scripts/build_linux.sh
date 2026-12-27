#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
UV_CMD=uv
if ! command -v "$UV_CMD" >/dev/null 2>&1; then
    UV_CMD="$HOME/.local/bin/uv"
fi
VERSION=$(${UV_CMD} run python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
ARCH=$(uname -m)
"$UV_CMD" run python scripts/generate_assets.py
"$UV_CMD" run --with pyinstaller pyinstaller --noconfirm --clean --onefile --windowed --name ZpevnikEditor --paths src --add-data "src/zpevnik_editor/assets:zpevnik_editor/assets" --distpath dist --workpath build src/zpevnik_editor/__main__.py
mkdir -p release
PACKAGE="zpevnik-editor-v${VERSION}-linux-${ARCH}"
mkdir -p "build/$PACKAGE"
cp dist/ZpevnikEditor LICENSE README.md CHANGELOG.md "build/$PACKAGE/"
(cd build && zip -qr "../release/$PACKAGE.zip" "$PACKAGE")
echo "Hotovo: release/$PACKAGE.zip"
