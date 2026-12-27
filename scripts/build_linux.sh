#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./scripts/unix_env.sh
VERSION=$("$UV_CMD" run --locked --group release python -c 'from zpevnik_editor import __version__; print(__version__)')
ARCH=$(uname -m)
PACKAGE="zpevnik-editor-v${VERSION}-linux-${ARCH}"
if [ "${ZPEVNIK_STAGE_ONLY:-0}" = 1 ] && [ "${ZPEVNIK_PACKAGE_ONLY:-0}" = 1 ]; then
    echo 'Režimy ZPEVNIK_STAGE_ONLY a ZPEVNIK_PACKAGE_ONLY nelze kombinovat.' >&2
    exit 1
fi
if [ "${ZPEVNIK_PACKAGE_ONLY:-0}" != 1 ]; then
    "$UV_CMD" run --locked --group release sh scripts/linux_tk.sh build/linux-tk
    export PYTHONPATH="$PWD/build/linux-tk:$PYTHONPATH"
    "$UV_CMD" run --locked --group release python -m zpevnik_editor.guide
    "$UV_CMD" run --locked --group release pyinstaller --noconfirm --clean \
        --distpath dist --workpath build scripts/linux_bundle.spec
    mkdir -p "build/$PACKAGE/docs"
    cp build/prirucka.html dist/ZpevnikEditor LICENSE LICENSE.cs COPYRIGHT README.md CHANGELOG.md "build/$PACKAGE/"
    cp docs/screenshot.png "build/$PACKAGE/docs/"
fi
if [ "${ZPEVNIK_STAGE_ONLY:-0}" = 1 ]; then
    echo "Připraveno: build/$PACKAGE"
    exit 0
fi
test -f "build/$PACKAGE/ZpevnikEditor"
for doc in prirucka.html LICENSE LICENSE.cs COPYRIGHT README.md CHANGELOG.md; do
    test -f "build/$PACKAGE/$doc"
done
RELEASE_DIR=${ZPEVNIK_RELEASE_DIR:-release}
mkdir -p "$RELEASE_DIR"
ARCHIVE="$(cd "$RELEASE_DIR" && pwd)/$PACKAGE.zip"
if [ -e "$ARCHIVE" ]; then
    echo "ZIP již existuje: $ARCHIVE" >&2
    exit 1
fi
(cd build && zip -qr "$ARCHIVE" "$PACKAGE")
echo "Hotovo: $ARCHIVE"
