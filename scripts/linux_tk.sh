#!/bin/sh
# Build the matching CPython _tkinter against Linux's Xft-enabled Tcl/Tk 8.6.
set -eu

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 OUTPUT_DIR" >&2
    exit 2
fi
python=${PYTHON:-python}
version=$("$python" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')
if [ "$version" != 3.15.2 ]; then
    echo "Expected Python 3.15.2, got $version" >&2
    exit 1
fi
include=$("$python" -c 'import sysconfig; print(sysconfig.get_path("include"))')
suffix=$("$python" -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
if [ -z "${TCLTK_CFLAGS:-}" ]; then
    TCLTK_CFLAGS=$(pkg-config --cflags tk8.6)
fi
if [ -z "${TCLTK_LIBS:-}" ]; then
    TCLTK_LIBS=$(pkg-config --libs tk8.6)
fi
mkdir -p "$1"
out=$(cd "$1" && pwd)
tmp=$(mktemp -d)
cleanup() {
    rm -f "$tmp/source.tar.xz" "$tmp/_tkinter.c" "$tmp/tkinter.h" "$tmp/clinic/_tkinter.c.h"
    rmdir "$tmp/clinic" "$tmp"
}
trap cleanup EXIT HUP INT TERM
mkdir "$tmp/clinic"
curl -fsSL "https://www.python.org/ftp/python/$version/Python-$version.tar.xz" -o "$tmp/source.tar.xz"
echo "8b5536d280142ecf6cdfe15d12a21ba1c65e300bbf7b28a8d0cdb849575797de  $tmp/source.tar.xz" | sha256sum -c -
for file in _tkinter.c tkinter.h clinic/_tkinter.c.h; do
    tar -xOJf "$tmp/source.tar.xz" "Python-$version/Modules/$file" > "$tmp/$file"
done
# The compiler and pkg-config flags are intentionally split into arguments.
# shellcheck disable=SC2086
${CC:-cc} -shared -fPIC -O2 -I"$include" -I"$include/internal" $TCLTK_CFLAGS \
    "$tmp/_tkinter.c" $TCLTK_LIBS -o "$out/_tkinter$suffix"
