# Sestavení aplikace pro Apple Silicon.
import os
from pathlib import Path

root = Path(SPECPATH).parent
analysis = Analysis(
    [str(root / "src/zpevnik_editor/__main__.py")],
    pathex=[str(root / "src")],
    datas=[
        (str(root / "src/zpevnik_editor/assets"), "zpevnik_editor/assets"),
        (str(root / "build/prirucka.html"), "zpevnik_editor"),
    ],
    excludes=["markdown"],
)
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="ZpevnikEditor",
    console=False,
    target_arch="arm64",
)
bundle = COLLECT(exe, analysis.binaries, analysis.datas, name="ZpevnikEditor")
app = BUNDLE(
    bundle,
    name="ZpevnikEditor.app",
    icon=str(root / "build/macos.icns"),
    bundle_identifier="cz.zpevnik.editor",
    version=os.environ["ZPEVNIK_BUILD_VERSION"],
)
