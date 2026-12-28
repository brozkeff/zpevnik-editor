"""Kontrola souborů přibalených PyInstallerem, licencí a SPDX vydání."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZipFile

from release_data.spdx import write_sbom

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "scripts" / "release_data"
WORK = ROOT / "build" / "ZpevnikEditor"
PROJECT_SRC = ROOT / "src"
PYTHON = Path(sys.base_prefix).resolve()


def entries(filename, platform):
    """PyInstaller ukládá seznamy zdrojů jako literály Pythonu."""
    directory = WORK if platform == "windows" else WORK.with_name(f"{platform}_bundle")
    toc = ast.literal_eval((directory / filename).read_text(encoding="utf-8"))
    for section in toc:
        if isinstance(section, list):
            for entry in section:
                if isinstance(entry, tuple) and len(entry) == 3:
                    yield entry


def component(name, version, supplier, license_id, url, notices):
    return {"name": name, "version": version, "supplier": supplier, "license": license_id,
            "url": url, "notices": notices}


def reviewed_components(platform):
    """Další vydávané knihovny vyžadují přiřazení a licenční text z revize."""
    path = DATA / f"{platform}.toml"
    if not path.exists():
        return {}
    with path.open("rb") as stream:
        return tomllib.load(stream)["components"]


def classify(name, source, kind, platform, reviewed, windows_files):
    path = Path(source).absolute()
    normalized = name.replace("\\", "/")
    basename = normalized.rsplit("/", 1)[-1].lower()
    if basename in windows_files:
        key, expected, _ = windows_files[basename]
        if not path.resolve().is_relative_to(PYTHON):
            return None
        with path.open("rb") as stream:
            return key if hashlib.file_digest(stream, "sha256").hexdigest() == expected else None
    if name in reviewed:
        key, expected = reviewed[name]
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        return key if actual == expected else None
    if path.is_relative_to(PROJECT_SRC) or normalized == "zpevnik_editor/prirucka.html":
        return "project"
    if normalized == "base_library.zip" or kind == "PYZ":
        return "cpython"
    if any(part.lower() == "pyinstaller" for part in path.parts):
        return "pyinstaller"
    if kind == "PYMODULE" and name.startswith("pyimod"):
        return "pyinstaller"
    if kind == "PYMODULE" and name == "struct":
        return "cpython"
    if platform == "linux":
        if basename.startswith("_tkinter.") and path.parent == ROOT / "build" / "linux-tk":
            return "cpython"
        resolved = path.resolve()
        if (basename == "libtcl8.6.so" and resolved.is_relative_to("/usr/lib")) or (
            normalized.startswith("_tcl_data/")
            and resolved.is_relative_to("/usr/share/tcltk/tcl8.6")
        ):
            return "tcl"
        if (basename == "libtk8.6.so" and resolved.is_relative_to("/usr/lib")) or (
            normalized.startswith("_tk_data/")
            and resolved.is_relative_to("/usr/share/tcltk/tk8.6")
        ):
            return "tk"
    if path.resolve().is_relative_to(PYTHON):
        if kind == "PYMODULE" and "site-packages" not in path.parts:
            return "cpython"
        if basename in {"libpython3.15.so.1.0", "python315.dll", "python3.dll", "libpython3.15.dylib"}:
            return "cpython"
        if basename.startswith("_tkinter.") or basename == "_tkinter.pyd":
            return "cpython"
        if normalized.startswith(("_tcl_data/", "tcl9/")) or basename in {
            "libtcl9.0.so", "libtcl9.0.dylib", "tcl90.dll", "tcl9.0.dll",
        }:
            return "tcl"
        if normalized.startswith("_tk_data/") or basename in {
            "libtcl9tk9.0.so", "libtcl9tk9.0.dylib", "tcl9tk90.dll", "tk90.dll", "tk9.0.dll",
        }:
            return "tk"
    return None


def collect(stage, platform):
    pyinstaller = distribution("pyinstaller")
    components = {
        "cpython": component(
            "CPython", ".".join(map(str, sys.version_info[:3])), "Python Software Foundation",
            "PSF-2.0", "https://www.python.org/",
            [next(path for path in (PYTHON / "LICENSE.txt",
                                    PYTHON / "lib/python3.15/LICENSE.txt",
                                    PYTHON / "share/doc/python3.15/copyright")
                  if path.is_file())],
        ),
        "pyinstaller": component(
            "PyInstaller", pyinstaller.version, "PyInstaller contributors",
            "GPL-2.0-or-later WITH Bootloader-exception",
            "https://pyinstaller.org/en/stable/license.html",
            [pyinstaller.locate_file(path) for path in pyinstaller.files or ()
             if path.name == "COPYING.txt"],
        ),
    }
    reviewed = reviewed_components(platform)
    reviewed_files = {
        name: (key, digest)
        for key, entry in reviewed.items()
        for name, digest in entry["members"].items()
    }
    for key, entry in reviewed.items():
        components[key] = {**entry, "notices": [DATA / path for path in entry["notices"]]}
    windows_files = {}
    if platform == "windows":
        from release_data.windows import components as windows_components

        additions, windows_files = windows_components(PYTHON)
        components.update(additions)
    import tkinter

    interp = tkinter.Tcl()
    tcl_version = str(interp.call("info", "patchlevel"))
    # Tk musí mít skutečné grafické prostředí, na Linux CI jej poskytuje Xvfb.
    root = tkinter.Tk()
    try:
        tk_version = str(root.tk.call("package", "provide", "Tk"))
    finally:
        root.destroy()
    for key, name, version in (("tcl", "Tcl", tcl_version), ("tk", "Tk", tk_version)):
        license_file = DATA / "notices" / f"{name}-{version}.txt"
        if platform == "linux":
            if not version.startswith("8.6."):
                raise SystemExit(
                    f"Linuxové vydání vyžaduje systémové {name} 8.6, nalezeno {version}"
                )
            package = f"lib{key}8.6"
            version = subprocess.check_output(
                ["dpkg-query", "-W", "-f=${Version}", package], text=True,
            ).strip()
            license_file = Path("/usr/share/doc") / package / "copyright"
        components[key] = component(
            name, version, "Tcl Core Team", "TCL", f"https://github.com/tcltk/{key}",
            [license_file],
        )

    found = {"pyinstaller"}
    unknown = []
    filenames = ["PKG-00.toc", "PYZ-00.toc"]
    if platform == "macos":
        filenames.append("COLLECT-00.toc")
    for filename in filenames:
        for name, source, kind in entries(filename, platform):
            if kind in {"OPTION", "DEPENDENCY", "SYMLINK", "EXECUTABLE"}:
                continue
            key = classify(name, source, kind, platform, reviewed_files, windows_files)
            if key is None:
                unknown.append(f"{name} ({kind}, {source})")
            elif key != "project":
                found.add(key)
                basename = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
                if basename in windows_files:
                    found.update(windows_files[basename][2])
    if unknown:
        raise SystemExit("Bez ověřené licence nelze balíček vydat:\n" + "\n".join(sorted(unknown)))

    notices = stage / "third-party"
    notices.mkdir(exist_ok=True)
    records = []
    for key in sorted(found):
        info = components[key]
        paths = info["notices"]
        if not paths or any(not path.is_file() for path in paths):
            raise SystemExit(f"Chybí licenční text pro {info['name']} {info['version']}: {paths}")
        component_dir = notices / key
        component_dir.mkdir(exist_ok=True)
        for path in paths:
            shutil.copyfile(path, component_dir / path.name)
        fields = ("name", "version", "supplier", "license", "url")
        records.append({field: info[field] for field in fields})
    (notices / "components.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", required=True, choices=("linux", "macos", "windows"))
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    if not args.stage.is_dir():
        parser.error(f"Balíček není připravený: {args.stage}")
    if not args.zip:
        collect(args.stage, args.platform)
        return
    record = args.stage / "third-party" / "components.json"
    files = {
        path.relative_to(args.stage.parent).as_posix(): path
        for path in args.stage.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    with ZipFile(args.zip) as archive:
        members = [item.filename for item in archive.infolist() if not item.is_dir()]
        if len(members) != len(files) or set(members) != files.keys():
            raise SystemExit("Seznam souborů v ZIP neodpovídá připravenému balíčku")
        for entry, path in files.items():
            expected = str(path.readlink()).encode() if path.is_symlink() else path.read_bytes()
            if archive.read(entry) != expected:
                raise SystemExit(f"Obsah ZIP neodpovídá připravenému souboru: {entry}")
    with (ROOT / "pyproject.toml").open("rb") as project:
        version = tomllib.load(project)["project"]["version"]
    write_sbom(args.zip, version, args.platform, json.loads(record.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
