import base64
import re

import pytest

from zpevnik_editor import guide


def test_offline_guide():
    source = guide.ROOT / "docs/user"
    html = guide.render(source)
    for image in source.glob("*.png"):
        assert base64.b64encode(image.read_bytes()).decode() in html
    links = re.findall(r'href="#([^"]+)"', html)
    assert len(links) >= 8
    assert all(f'id="{link}"' in html for link in links)


def test_missing_image_stops_build(tmp_path):
    (tmp_path / "README.md").write_text("![Test](missing.png)", encoding="utf-8")
    (tmp_path / "guide.css").write_text("", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        guide.render(tmp_path)
