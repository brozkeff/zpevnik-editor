from __future__ import annotations

from zpevnik_editor.models import Database, Playlist, PlaylistEntry, Song
from zpevnik_editor.validator import Severity, validate_database


def test_same_id_different_source_is_not_error() -> None:
    db = Database(
        songs=[
            Song(
                song_id="555",
                groupname="[supermusic]",
                title="A",
                author="X",
                author_id="1",
                songtext="t",
            ),
            Song(
                song_id="555",
                groupname="[kytarove_nebe]",
                title="B",
                author="Y",
                author_id="2",
                songtext="t2",
            ),
        ]
    )
    report = validate_database(db)
    assert report.is_valid
    assert any(
        i.code == "SHARED_ID_ACROSS_SOURCES" and i.severity == Severity.INFO for i in report.issues
    )


def test_detects_duplicate_composite_key_and_dangling_ref() -> None:
    db = Database(
        songs=[
            Song(
                song_id="1", groupname="[local]", title="A", author="X", author_id="?", songtext=""
            ),
            Song(
                song_id="1",
                groupname="[local]",
                title="A2",
                author="X",
                author_id="?",
                songtext="t",
                step="xyz",
            ),
        ],
        playlists=[
            Playlist(
                playlist_id="pl1",
                title="Test",
                entries=[
                    PlaylistEntry(song_id="1", source_type="local"),
                    PlaylistEntry(song_id="1", source_type="local"),
                    PlaylistEntry(song_id="missing", source_type="supermusic"),
                ],
            )
        ],
    )
    report = validate_database(db)
    error_codes = {i.code for i in report.errors}
    warn_codes = {i.code for i in report.warnings}
    assert "DUPLICATE_SONG_KEY" in error_codes
    assert "INVALID_STEP" in error_codes
    assert "DANGLING_PLAYLIST_REF" in error_codes
    assert "EMPTY_SONGTEXT" in warn_codes
    assert "DUPLICATE_IN_PLAYLIST" in warn_codes
