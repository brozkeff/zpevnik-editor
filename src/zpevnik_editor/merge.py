"""Tříúrovňový merge dvou XML databází (písně + playlisty + přemapování referencí)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from zpevnik_editor.dedup import DuplicateCandidate, find_cross_db_duplicates, normalize_title
from zpevnik_editor.models import Database, Playlist, PlaylistEntry, Song, SongKey


class ConflictResolution(str, Enum):
    KEEP_A = "keep_a"
    KEEP_B = "keep_b"
    KEEP_BOTH = "keep_both"  # B dostane nové [local] ID


class DuplicateResolution(str, Enum):
    KEEP_BOTH = "keep_both"
    MERGE_INTO_A = "merge_into_a"  # reference na B se přemapují na A
    MERGE_INTO_B = "merge_into_b"  # reference na A se přemapují na B


class PlaylistMergeMode(str, Enum):
    UNION_A_FIRST = "union_a_first"
    KEEP_A = "keep_a"
    KEEP_B = "keep_b"


@dataclass(slots=True)
class SongConflict:
    """Kolize dvou písní se shodným kompozitním klíčem `(source_type, ID)`."""

    key: SongKey
    song_a: Song
    song_b: Song
    diff_fields: list[str]
    resolution: ConflictResolution = ConflictResolution.KEEP_B
    manual_song: Song | None = None


@dataclass(slots=True)
class DuplicateDecision:
    """Kandidát na duplicitu mezi různými klíči s volbou uživatele."""

    candidate: DuplicateCandidate
    resolution: DuplicateResolution = DuplicateResolution.KEEP_BOTH


@dataclass(slots=True)
class PlaylistMergeItem:
    """Návrh sloučení jednoho playlistu."""

    playlist_id: str
    playlist_a: Playlist | None
    playlist_b: Playlist | None
    mode: PlaylistMergeMode = PlaylistMergeMode.UNION_A_FIRST
    include: bool = True

    @property
    def status(self) -> str:
        if self.playlist_a and self.playlist_b:
            same = (
                self.playlist_a.title == self.playlist_b.title
                and self.playlist_a.entries == self.playlist_b.entries
            )
            return "shodný" if same else "rozdílný"
        return "jen v A" if self.playlist_a else "jen v B"


@dataclass(slots=True)
class MergePlan:
    """Kompletní plán sloučení databází A a B připravený k úpravě v GUI."""

    db_a: Database
    db_b: Database
    identical_songs: list[Song] = field(default_factory=list)
    only_a_songs: list[Song] = field(default_factory=list)
    only_b_songs: list[Song] = field(default_factory=list)
    conflicts: list[SongConflict] = field(default_factory=list)
    duplicates: list[DuplicateDecision] = field(default_factory=list)
    playlists: list[PlaylistMergeItem] = field(default_factory=list)
    include_only_a: dict[SongKey, bool] = field(default_factory=dict)
    include_only_b: dict[SongKey, bool] = field(default_factory=dict)
    playlist_title_matches: list[tuple[Playlist, Playlist]] = field(default_factory=list)


def _generate_unique_local_id(base_id: str, existing_keys: set[SongKey]) -> str:
    clean_base = base_id.strip() or "song"
    candidate_id = f"{clean_base}-copy"
    counter = 2
    while SongKey("local", candidate_id) in existing_keys:
        candidate_id = f"{clean_base}-copy-{counter}"
        counter += 1
    return candidate_id


def plan_merge(
    db_a: Database,
    db_b: Database,
    duplicate_threshold: float = 0.78,
) -> MergePlan:
    """Vytvoří návrh sloučení dvou databází A a B bez úpravy vstupních objektů."""
    songs_a = db_a.song_index()
    songs_b = db_b.song_index()
    keys_a = set(songs_a)
    keys_b = set(songs_b)

    plan = MergePlan(db_a=db_a, db_b=db_b)

    for key in sorted(keys_a & keys_b):
        sa = songs_a[key]
        sb = songs_b[key]
        diffs = sa.diff_fields(sb)
        if not diffs:
            plan.identical_songs.append(sa)
        else:
            plan.conflicts.append(SongConflict(key=key, song_a=sa, song_b=sb, diff_fields=diffs))

    for key in sorted(keys_a - keys_b):
        plan.only_a_songs.append(songs_a[key])
        plan.include_only_a[key] = True

    for key in sorted(keys_b - keys_a):
        plan.only_b_songs.append(songs_b[key])
        plan.include_only_b[key] = True

    candidates = find_cross_db_duplicates(
        plan.only_a_songs,
        plan.only_b_songs,
        threshold=duplicate_threshold,
    )
    plan.duplicates = [DuplicateDecision(candidate=c) for c in candidates]

    pls_a = {p.playlist_id: p for p in db_a.playlists}
    pls_b = {p.playlist_id: p for p in db_b.playlists}
    for pid in sorted(set(pls_a) | set(pls_b)):
        plan.playlists.append(
            PlaylistMergeItem(
                playlist_id=pid,
                playlist_a=pls_a.get(pid),
                playlist_b=pls_b.get(pid),
            )
        )

    # Informativní kandidáti pro playlisty se stejným názvem, ale různým ID.
    norm_a = {normalize_title(p.title): p for p in db_a.playlists if p.playlist_id not in pls_b}
    for pb in db_b.playlists:
        if pb.playlist_id in pls_a:
            continue
        pa = norm_a.get(normalize_title(pb.title))
        if pa is not None:
            plan.playlist_title_matches.append((pa, pb))

    return plan


def build_merged_database(plan: MergePlan) -> Database:
    """Vykoná `MergePlan` a vrátí novou sloučenou `Database`."""
    merged_songs: list[Song] = []
    existing_keys: set[SongKey] = set()
    remap_a: dict[SongKey, SongKey] = {}
    remap_b: dict[SongKey, SongKey] = {}

    # 1. Shodné písně
    for song in plan.identical_songs:
        cloned = song.copy()
        merged_songs.append(cloned)
        existing_keys.add(cloned.key)

    # 2. Konflikty na shodném klíči
    for conflict in plan.conflicts:
        if conflict.manual_song is not None:
            chosen = conflict.manual_song.copy()
            merged_songs.append(chosen)
            existing_keys.add(chosen.key)
            remap_a[conflict.key] = chosen.key
            remap_b[conflict.key] = chosen.key
        elif conflict.resolution == ConflictResolution.KEEP_A:
            chosen = conflict.song_a.copy()
            merged_songs.append(chosen)
            existing_keys.add(chosen.key)
        elif conflict.resolution == ConflictResolution.KEEP_B:
            chosen = conflict.song_b.copy()
            merged_songs.append(chosen)
            existing_keys.add(chosen.key)
        else:  # KEEP_BOTH
            sa = conflict.song_a.copy()
            merged_songs.append(sa)
            existing_keys.add(sa.key)

            sb = conflict.song_b.copy()
            new_id = _generate_unique_local_id(
                sb.song_id,
                existing_keys | set(plan.db_a.song_index()) | set(plan.db_b.song_index()),
            )
            sb.groupname = "[local]"
            sb.song_id = new_id
            if not sb.title.endswith("(kopie B)"):
                sb.title = f"{sb.title} (kopie B)"
            merged_songs.append(sb)
            existing_keys.add(sb.key)
            remap_b[conflict.key] = sb.key

    # 3. Vyhodnocení křížových duplicit
    dropped_a: set[SongKey] = set()
    dropped_b: set[SongKey] = set()
    for decision in plan.duplicates:
        ka = decision.candidate.song_a.key
        kb = decision.candidate.song_b.key
        if decision.resolution == DuplicateResolution.MERGE_INTO_A and ka not in dropped_a:
            dropped_b.add(kb)
            remap_b[kb] = ka
        elif decision.resolution == DuplicateResolution.MERGE_INTO_B and kb not in dropped_b:
            dropped_a.add(ka)
            remap_a[ka] = kb

    # 4. Písně pouze v A / pouze v B
    for song in plan.only_a_songs:
        if song.key in dropped_a:
            continue
        if not plan.include_only_a.get(song.key, True):
            continue
        cloned = song.copy()
        if cloned.key not in existing_keys:
            merged_songs.append(cloned)
            existing_keys.add(cloned.key)

    for song in plan.only_b_songs:
        if song.key in dropped_b:
            continue
        if not plan.include_only_b.get(song.key, True):
            continue
        cloned = song.copy()
        if cloned.key not in existing_keys:
            merged_songs.append(cloned)
            existing_keys.add(cloned.key)

    # 5. Sloučení playlistů s přemapováním referencí
    def _remap_entries(
        entries: list[PlaylistEntry], remap: dict[SongKey, SongKey]
    ) -> list[PlaylistEntry]:
        out: list[PlaylistEntry] = []
        for entry in entries:
            target = remap.get(entry.key, entry.key)
            out.append(PlaylistEntry(song_id=target.song_id, source_type=target.source_type))
        return out

    merged_playlists: list[Playlist] = []
    for item in plan.playlists:
        if not item.include:
            continue
        pa = item.playlist_a
        pb = item.playlist_b
        if pa and pb:
            if item.mode == PlaylistMergeMode.KEEP_A:
                entries = _remap_entries(pa.entries, remap_a)
                title = pa.title
                extra = dict(pa.extra_tags)
            elif item.mode == PlaylistMergeMode.KEEP_B:
                entries = _remap_entries(pb.entries, remap_b)
                title = pb.title
                extra = dict(pb.extra_tags)
            else:
                seen: set[SongKey] = set()
                entries = []
                for entry in _remap_entries(pa.entries, remap_a) + _remap_entries(
                    pb.entries, remap_b
                ):
                    if entry.key not in seen:
                        seen.add(entry.key)
                        entries.append(entry)
                title = pb.title or pa.title
                extra = {**pa.extra_tags, **pb.extra_tags}
            merged_playlists.append(
                Playlist(
                    playlist_id=item.playlist_id, title=title, entries=entries, extra_tags=extra
                )
            )
        elif pa:
            merged_playlists.append(
                Playlist(
                    playlist_id=pa.playlist_id,
                    title=pa.title,
                    entries=_remap_entries(pa.entries, remap_a),
                    extra_tags=dict(pa.extra_tags),
                )
            )
        elif pb:
            merged_playlists.append(
                Playlist(
                    playlist_id=pb.playlist_id,
                    title=pb.title,
                    entries=_remap_entries(pb.entries, remap_b),
                    extra_tags=dict(pb.extra_tags),
                )
            )

    return Database(
        songs=merged_songs,
        playlists=merged_playlists,
        source_path=None,
        namespace=plan.db_a.namespace or plan.db_b.namespace,
        has_playlists_element=bool(merged_playlists)
        or plan.db_a.has_playlists_element
        or plan.db_b.has_playlists_element,
    )
