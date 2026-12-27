"""Sestavení samostatné příručky a její umístění v balíčku PyInstaller."""

from __future__ import annotations

import base64
import mimetypes
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "build" / "prirucka.html"


def render(source: Path) -> str:
    from markdown import Markdown

    md = Markdown(extensions=["toc"], extension_configs={"toc": {"toc_depth": "2"}})
    body = ET.fromstring(
        "<main>" + md.convert((source / "README.md").read_text("utf-8")) + "</main>"
    )
    for image in body.iter("img"):
        path = (source / image.attrib["src"]).resolve()
        mime = mimetypes.guess_type(path.name)[0]
        if not path.is_relative_to(source.resolve()) or not mime or not mime.startswith("image/"):
            raise ValueError(f"Neplatný obrázek v příručce: {path}")
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        image.set("src", f"data:{mime};base64,{data}")
    css = (source / "guide.css").read_text("utf-8")
    return f"""<!doctype html>
<html lang="cs"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Editor Zpěvník · Uživatelská příručka</title><style>{css}</style></head>
<body id="zacatek"><nav aria-label="Obsah"><a href="#zacatek">Editor Zpěvník</a>
{getattr(md, "toc", "")}</nav>
{ET.tostring(body, encoding="unicode", method="html")}</body></html>"""


def guide_path() -> Path:
    if getattr(sys, "frozen", False):
        bundled = Path(__file__).with_name("prirucka.html")
        # Prohlížeč může soubor načíst až po ukončení aplikace.
        path = Path.home() / ".cache" / "zpevnik-editor" / bundled.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bundled.read_bytes())
        return path
    html = render(ROOT / "docs" / "user")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html, encoding="utf-8")
    return OUTPUT


if __name__ == "__main__":
    print(guide_path())
