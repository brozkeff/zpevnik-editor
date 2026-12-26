from __future__ import annotations

from pathlib import Path

from zpevnik_editor.models import Database, Playlist, PlaylistEntry, Song
from zpevnik_editor.xml_io import (
    load_database,
    parse_xml_text,
    save_database,
    serialize_database,
)


def test_roundtrip_cdata_and_extra_tags() -> None:
    db = Database(
        songs=[
            Song(
                song_id="123",
                lang="cz",
                songtext="  [A]První řádek\nD ]]> konec\n   D    A",
                author="Autor & Co",
                author_id="abc/123",
                groupname="[local]",
                title="Testovací píseň",
                youtube="https://www.youtube.com/embed/abc",
                step="-2",
                extra_tags={"capo": "3"},
            )
        ],
        playlists=[
            Playlist(
                playlist_id="moje-hity",
                title="Moje & hity '1'",
                entries=[PlaylistEntry(song_id="123", source_type="local")],
            )
        ],
    )

    xml = serialize_database(db)
    assert "<![CDATA[" in xml
    assert "]]]]><![CDATA[>" in xml
    assert "<capo><![CDATA[3]]></capo>" in xml
    assert "source_type='local'" in xml

    parsed = parse_xml_text(xml)
    assert len(parsed.songs) == 1
    song = parsed.songs[0]
    assert song.songtext == "  [A]První řádek\nD ]]> konec\n   D    A"
    assert song.step == "-2"
    assert song.youtube == "https://www.youtube.com/embed/abc"
    assert song.extra_tags == {"capo": "3"}
    assert parsed.playlists[0].entries == [PlaylistEntry(song_id="123", source_type="local")]


def test_atomic_save_and_reload(tmp_path: Path) -> None:
    out = tmp_path / "export.zpk.xml"
    db = Database(
        songs=[Song(song_id="1", title="Píseň", groupname="[local]", songtext="Text")],
        playlists=[],
    )
    save_database(db, out)
    reloaded = load_database(out)
    assert len(reloaded.songs) == 1
    assert reloaded.songs[0].title == "Píseň"


def test_real_exports_roundtrip_if_present() -> None:
    sample = Path("exporty/2026-12-26/export.zpk.xml")
    if not sample.exists():
        return
    db = load_database(sample)
    assert len(db.songs) >= 1400
    assert len(db.playlists) >= 1
    reparsed = parse_xml_text(serialize_database(db))
    assert len(reparsed.songs) == len(db.songs)
    assert len(reparsed.playlists) == len(db.playlists)
