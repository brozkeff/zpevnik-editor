#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./scripts/unix_env.sh
VERSION=$("$UV_CMD" run python -c 'from zpevnik_editor import __version__; print(__version__)')
"$UV_CMD" run python -m zpevnik_editor.guide
ARCH=$(uname -m)
"$UV_CMD" run --with pyinstaller pyinstaller --noconfirm --clean --onefile --windowed --name ZpevnikEditor --paths src --add-data "src/zpevnik_editor/assets:zpevnik_editor/assets" --add-data "build/prirucka.html:zpevnik_editor" --exclude-module markdown --distpath dist --workpath build src/zpevnik_editor/__main__.py
mkdir -p release
PACKAGE="zpevnik-editor-v${VERSION}-linux-${ARCH}"
mkdir -p "build/$PACKAGE"
cp build/prirucka.html dist/ZpevnikEditor LICENSE README.md CHANGELOG.md "build/$PACKAGE/"
(cd build && zip -qr "../release/$PACKAGE.zip" "$PACKAGE")
echo "Hotovo: release/$PACKAGE.zip"
