#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -s)-$(uname -m)" != Darwin-arm64 ]; then
    echo 'Sestavení vyžaduje macOS na Apple Silicon.' >&2
    exit 1
fi
. ./scripts/unix_env.sh
export UV_MANAGED_PYTHON=1
export UV_PYTHON=3.15.2
VERSION=$("$UV_CMD" run --locked --group release python -c 'from zpevnik_editor import __version__; print(__version__)')
PACKAGE="zpevnik-editor-v${VERSION}-macos-arm64"
RELEASE_DIR=${ZPEVNIK_RELEASE_DIR:-release}
ARCHIVE="$RELEASE_DIR/$PACKAGE.zip"
if [ -e "$ARCHIVE" ]; then
    echo "ZIP již existuje: $ARCHIVE" >&2
    exit 1
fi
export ZPEVNIK_BUILD_VERSION="$VERSION"
mkdir -p build/ZpevnikEditor.iconset
for size in 16 32 128 256 512; do
    sips -z "$size" "$size" src/zpevnik_editor/assets/app_icon.png \
        --out "build/ZpevnikEditor.iconset/icon_${size}x${size}.png" >/dev/null
    double=$((size * 2))
    sips -z "$double" "$double" src/zpevnik_editor/assets/app_icon.png \
        --out "build/ZpevnikEditor.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns -o build/macos.icns build/ZpevnikEditor.iconset
"$UV_CMD" run --locked --group release python -m zpevnik_editor.guide
"$UV_CMD" run --locked --group release pyinstaller --noconfirm --clean \
    --distpath dist --workpath build scripts/macos_bundle.spec
STAGE=$(mktemp -d "$PWD/build/macos-stage.XXXXXX")
mkdir -p "$STAGE/$PACKAGE/docs" "$RELEASE_DIR"
ditto dist/ZpevnikEditor.app "$STAGE/$PACKAGE/ZpevnikEditor.app"
cp build/prirucka.html LICENSE LICENSE.cs COPYRIGHT README.md CHANGELOG.md "$STAGE/$PACKAGE/"
cp docs/screenshot.png "$STAGE/$PACKAGE/docs/"
"$UV_CMD" run --locked --group release python scripts/release_inventory.py \
    --platform macos --stage "$STAGE/$PACKAGE"
ARCHIVE="$(cd "$RELEASE_DIR" && pwd)/$PACKAGE.zip"
(cd "$STAGE" && zip -qry "$ARCHIVE" "$PACKAGE")
"$UV_CMD" run --locked --group release python scripts/release_inventory.py \
    --platform macos --stage "$STAGE/$PACKAGE" --zip "$ARCHIVE"
echo "Hotovo: $ARCHIVE"
