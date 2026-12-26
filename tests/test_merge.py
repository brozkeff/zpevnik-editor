from __future__ import annotations

from zpevnik_editor.merge import (
    ConflictResolution,
    DuplicateResolution,
    build_merged_database,
    plan_merge,
)
from zpevnik_editor.models import Database, Playlist, PlaylistEntry, Song, SongKey


def test_merge_conflict_keep_both_and_playlist_remap() -> None:
    db_a = Database(
        songs=[
            Song(song_id="1", groupname="[supermusic]", title="Stejná", author="A", songtext="v1"),
            Song(
                song_id="2",
                groupname="[supermusic]",
                title="Konflikt",
                author="A",
                songtext="verze A",
            ),
        ],
        playlists=[
            Playlist(
                playlist_id="p1",
                title="Set",
                entries=[
                    PlaylistEntry("1", "supermusic"),
                    PlaylistEntry("2", "supermusic"),
                ],
            )
        ],
    )
    db_b = Database(
        songs=[
            Song(song_id="1", groupname="[supermusic]", title="Stejná", author="A", songtext="v1"),
            Song(
                song_id="2",
                groupname="[supermusic]",
                title="Konflikt",
                author="A",
                songtext="verze B",
            ),
            Song(song_id="3", groupname="[local]", title="Nová", author="B", songtext="nová píseň"),
        ],
        playlists=[
            Playlist(
                playlist_id="p1",
                title="Set",
                entries=[
                    PlaylistEntry("2", "supermusic"),
                    PlaylistEntry("3", "local"),
                ],
            )
        ],
    )

    plan = plan_merge(db_a, db_b)
    assert len(plan.identical_songs) == 1
    assert len(plan.conflicts) == 1
    assert len(plan.only_b_songs) == 1

    plan.conflicts[0].resolution = ConflictResolution.KEEP_BOTH
    merged = build_merged_database(plan)
    assert len(merged.songs) == 4
    keys = {s.key for s in merged.songs}
    assert SongKey("supermusic", "2") in keys
    assert SongKey("local", "2-copy") in keys
    pl_entries = {e.key for e in merged.playlists[0].entries}
    assert SongKey("local", "2-copy") in pl_entries
    assert SongKey("local", "3") in pl_entries


def test_cross_db_duplicate_merge_remaps_playlist() -> None:
    db_a = Database(
        songs=[
            Song(
                song_id="10",
                groupname="[supermusic]",
                title="042. Buráky",
                author="Michal Tučný",
                songtext="Když sever válčí s jihem a zem jde do války",
            )
        ],
        playlists=[Playlist("p1", "Country", [PlaylistEntry("10", "supermusic")])],
    )
    db_b = Database(
        songs=[
            Song(
                song_id="buraky",
                groupname="[local]",
                title="Buráky",
                author="Tučný Michal",
                songtext="Když sever válčí s jihem a zem jde do války",
            )
        ],
        playlists=[Playlist("p2", "Oheň", [PlaylistEntry("buraky", "local")])],
    )

    plan = plan_merge(db_a, db_b)
    assert len(plan.duplicates) == 1
    plan.duplicates[0].resolution = DuplicateResolution.MERGE_INTO_A

    merged = build_merged_database(plan)
    assert len(merged.songs) == 1
    assert merged.songs[0].key == SongKey("supermusic", "10")
    p2 = merged.find_playlist("p2")
    assert p2 is not None
    assert p2.entries == [PlaylistEntry("10", "supermusic")]
