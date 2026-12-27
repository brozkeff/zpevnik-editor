# Sestavení jednosouborové linuxové distribuce.
from pathlib import Path

root = Path(SPECPATH).parent
analysis = Analysis(
    [str(root / "src/zpevnik_editor/__main__.py")],
    pathex=[str(root / "build/linux-tk"), str(root / "src")],
    datas=[
        (str(root / "src/zpevnik_editor/assets"), "zpevnik_editor/assets"),
        (str(root / "build/prirucka.html"), "zpevnik_editor"),
    ],
    excludes=["markdown"],
)
# Knihovny X11, Xft a fontconfig dodává grafické prostředí hostitele.
analysis.exclude_system_libraries(["libtcl8.6.so*", "libtk8.6.so*"])
exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="ZpevnikEditor",
    console=False,
)
