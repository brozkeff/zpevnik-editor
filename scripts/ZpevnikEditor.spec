# -*- mode: python ; coding: utf-8 -*-
import fnmatch
from pathlib import Path

root = Path(SPECPATH).parent
a = Analysis(
    [str(root / "src/zpevnik_editor/__main__.py")],
    pathex=[str(root / "src")],
    binaries=[],
    datas=[
        (str(root / "src/zpevnik_editor/assets"), "zpevnik_editor/assets"),
        (str(root / "build/prirucka.html"), "zpevnik_editor"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["markdown"],
    noarchive=False,
)

# These DLLs belong to Windows or the separately installed VC++ runtime.
host_dlls = ("api-ms-win-*.dll", "ext-ms-win-*.dll", "ucrtbase.dll", "vcruntime140*.dll")
a.binaries = [
    entry for entry in a.binaries
    if not any(fnmatch.fnmatch(Path(entry[0]).name.lower(), pattern) for pattern in host_dlls)
]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ZpevnikEditor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(root / "src/zpevnik_editor/assets/app_icon.ico"),
)
