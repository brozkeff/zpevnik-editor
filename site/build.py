"""Sestavení statického webu pro místní náhled i GitHub Pages."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "site"
sys.path.insert(0, str(ROOT / "src"))

from zpevnik_editor.guide import render  # noqa: E402


def download(version: str, platform: str, label: str, detail: str, packages: Path | None) -> str:
    filename = f"zpevnik-editor-{version}-{platform}.zip"
    if packages is None:
        url = f"https://github.com/brozkeff/zpevnik-editor/releases/download/{version}/{filename}"
    else:
        source = packages / filename
        if not source.is_file():
            return unavailable(label, "Balíček zatím chybí")
        destination = OUTPUT / "downloads"
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination / filename)
        url = f"downloads/{filename}"
    return f'<a class="download" href="{url}"><strong>{label}</strong><span>{detail} →</span></a>'


def unavailable(label: str, detail: str) -> str:
    return (
        f'<div class="download unavailable" aria-disabled="true"><strong>{label}</strong>'
        f"<span>{detail}</span></div>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        help="Značka vydání (např. v1.0.0); pro místní náhled se použije verze projektu",
    )
    parser.add_argument("--packages-dir", type=Path, default=ROOT / "release")
    args = parser.parse_args()
    with (ROOT / "pyproject.toml").open("rb") as source:
        project_version = tomllib.load(source)["project"]["version"]
    version = args.version or f"v{project_version}"
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
        parser.error("Verze musí mít podobu v1.2.3")
    if args.version and version != f"v{project_version}":
        parser.error("Web vydání musí odpovídat značce projektu")

    OUTPUT.mkdir(parents=True, exist_ok=True)
    template = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    label = f"{version} · Zkušební vydání" if "-" in version else version
    template = template.replace("{{VERSION}}", label)
    packages = None if args.version else args.packages_dir
    template = template.replace(
        "{{WINDOWS_DOWNLOAD}}",
        download(version, "win64", "Windows", "Stáhnout ZIP · 64 bitů", packages),
    )
    template = template.replace(
        "{{LINUX_DOWNLOAD}}",
        download(version, "linux-x86_64", "Linux", "Stáhnout ZIP · x86-64", packages),
    )
    mac_download = unavailable("macOS", "Připravuje se")
    if (ROOT / "scripts" / "macos_bundle.spec").is_file():
        mac_download = download(
            version, "macos-arm64", "macOS", "Stáhnout ZIP · Apple Silicon", packages,
        )
    template = template.replace("{{MAC_DOWNLOAD}}", mac_download)
    repository = "https://github.com/brozkeff/zpevnik-editor"
    source_url = f"{repository}/archive/refs/tags/{version}.zip" if args.version else repository
    template = template.replace("{{SOURCE_URL}}", source_url)
    if args.version and "-" in version:
        template = template.replace(
            f'{repository}/releases/latest">Nejnovější vydání',
            f'{repository}/releases/tag/{version}">Poznámky k vydání',
        )
    source_action = "Stáhnout ZIP →" if args.version else "GitHub →"
    template = template.replace("{{SOURCE_ACTION}}", source_action)
    (OUTPUT / "index.html").write_text(template, encoding="utf-8")
    (OUTPUT / "prirucka.html").write_text(render(ROOT / "docs" / "user"), encoding="utf-8")
    for source, name in (
        (ROOT / "site" / "style.css", "style.css"),
        (ROOT / "src" / "zpevnik_editor" / "assets" / "app_icon.png", "logo.png"),
        (ROOT / "docs" / "screenshot.png", "screenshot.png"),
        (ROOT / "LICENSE.cs", "LICENSE.cs"),
    ):
        shutil.copyfile(source, OUTPUT / name)
    print(f"Web sestaven do {OUTPUT} ({version})")


if __name__ == "__main__":
    main()
