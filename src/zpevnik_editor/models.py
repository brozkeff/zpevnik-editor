"""Datový model XML databáze Zpěvník / Zpěvník+."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

XML_NAMESPACE = "http://zpevnik.net/InetSongDb.xsd"

# Pořadí standardních elementů uvnitř <song>, shodné s originálním exportem.
STANDARD_SONG_TAGS = (
    "ID",
    "lang",
    "songtext",
    "author",
    "authorId",
    "groupname",
    "title",
    "youtube",
    "step",
)

REQUIRED_SONG_TAGS = (
    "ID",
    "lang",
    "songtext",
    "author",
    "authorId",
    "groupname",
    "title",
)

OPTIONAL_SONG_TAGS = ("youtube", "step")


def groupname_to_source_type(groupname: str) -> str:
    """Převede `groupname` (např. `[supermusic]`) na `source_type` (`supermusic`)."""
    return groupname.strip().strip("[]").strip()


def normalize_groupname(value: str) -> str:
    """Vrátí normalizované `groupname` v hranatých závorkách (např. `[local]`)."""
    source_type = groupname_to_source_type(value)
    return f"[{source_type}]" if source_type else ""


@dataclass(frozen=True, slots=True, order=True)
class SongKey:
    """Přirozený kompozitní klíč písně `(source_type, song_id)`."""

    source_type: str
    song_id: str

    def format_label(self) -> str:
        return f"[{self.source_type}] {self.song_id}"


@dataclass(slots=True)
class Song:
    """Jeden záznam `<song>` v databázi."""

    song_id: str
    lang: str = "cz"
    songtext: str = ""
    author: str = ""
    author_id: str = "?"
    groupname: str = "[local]"
    title: str = ""
    youtube: str | None = None
    step: str | None = None
    extra_tags: dict[str, str] = field(default_factory=dict)

    @property
    def source_type(self) -> str:
        return groupname_to_source_type(self.groupname)

    @property
    def key(self) -> SongKey:
        return SongKey(source_type=self.source_type, song_id=self.song_id)

    def copy(self) -> Song:
        return Song(
            song_id=self.song_id,
            lang=self.lang,
            songtext=self.songtext,
            author=self.author,
            author_id=self.author_id,
            groupname=self.groupname,
            title=self.title,
            youtube=self.youtube,
            step=self.step,
            extra_tags=dict(self.extra_tags),
        )

    def content_tuple(self) -> tuple[object, ...]:
        """Porovnatelná reprezentace všech polí písně."""
        return (
            self.song_id,
            self.lang,
            self.songtext,
            self.author,
            self.author_id,
            self.groupname,
            self.title,
            self.youtube,
            self.step,
            tuple(sorted(self.extra_tags.items())),
        )

    def diff_fields(self, other: Song) -> list[str]:
        """Vrátí názvy polí, ve kterých se dvě písně liší."""
        diffs: list[str] = []
        pairs = (
            ("ID", self.song_id, other.song_id),
            ("lang", self.lang, other.lang),
            ("songtext", self.songtext, other.songtext),
            ("author", self.author, other.author),
            ("authorId", self.author_id, other.author_id),
            ("groupname", self.groupname, other.groupname),
            ("title", self.title, other.title),
            ("youtube", self.youtube, other.youtube),
            ("step", self.step, other.step),
        )
        for name, left, right in pairs:
            if left != right:
                diffs.append(name)
        all_extra = sorted(set(self.extra_tags) | set(other.extra_tags))
        for tag in all_extra:
            if self.extra_tags.get(tag) != other.extra_tags.get(tag):
                diffs.append(tag)
        return diffs


@dataclass(frozen=True, slots=True)
class PlaylistEntry:
    """Reference `<playlist_song id='...' source_type='...' />`."""

    song_id: str
    source_type: str

    @property
    def key(self) -> SongKey:
        return SongKey(source_type=self.source_type, song_id=self.song_id)


@dataclass(slots=True)
class Playlist:
    """Jeden playlist `<playlist>`."""

    playlist_id: str
    title: str
    entries: list[PlaylistEntry] = field(default_factory=list)
    extra_tags: dict[str, str] = field(default_factory=dict)

    def copy(self) -> Playlist:
        return Playlist(
            playlist_id=self.playlist_id,
            title=self.title,
            entries=list(self.entries),
            extra_tags=dict(self.extra_tags),
        )


@dataclass(slots=True)
class Database:
    """Celá databáze `<InetSongDb>`."""

    songs: list[Song] = field(default_factory=list)
    playlists: list[Playlist] = field(default_factory=list)
    source_path: Path | None = None
    namespace: str = XML_NAMESPACE
    has_playlists_element: bool = True

    def song_index(self) -> dict[SongKey, Song]:
        """Mapa `SongKey -> Song` (při kolizi drží první výskyt)."""
        index: dict[SongKey, Song] = {}
        for song in self.songs:
            index.setdefault(song.key, song)
        return index

    def find_song(self, key: SongKey) -> Song | None:
        for song in self.songs:
            if song.key == key:
                return song
        return None

    def find_playlist(self, playlist_id: str) -> Playlist | None:
        for pl in self.playlists:
            if pl.playlist_id == playlist_id:
                return pl
        return None

    def playlists_referencing(self, key: SongKey) -> list[Playlist]:
        """Vrátí playlisty obsahující referenci na danou píseň."""
        return [pl for pl in self.playlists if any(e.key == key for e in pl.entries)]

    def remap_song_key(self, old_key: SongKey, new_key: SongKey) -> int:
        """Přepíše reference ve všech playlistech z `old_key` na `new_key`."""
        changed = 0
        for pl in self.playlists:
            new_entries: list[PlaylistEntry] = []
            seen: set[SongKey] = set()
            for entry in pl.entries:
                target = new_key if entry.key == old_key else entry.key
                if entry.key == old_key:
                    changed += 1
                if target not in seen:
                    seen.add(target)
                    new_entries.append(
                        PlaylistEntry(song_id=target.song_id, source_type=target.source_type)
                    )
            pl.entries = new_entries
        return changed

    def remove_song_references(self, key: SongKey) -> int:
        """Odstraní všechny reference na `key` z playlistů."""
        removed = 0
        for pl in self.playlists:
            before = len(pl.entries)
            pl.entries = [e for e in pl.entries if e.key != key]
            removed += before - len(pl.entries)
        return removed

    def known_sources(self) -> list[str]:
        """Seřazený seznam všech známých `groupname` v databázi."""
        sources = {s.groupname for s in self.songs if s.groupname}
        sources.add("[local]")
        return sorted(sources)

    def copy(self) -> Database:
        return Database(
            songs=[s.copy() for s in self.songs],
            playlists=[p.copy() for p in self.playlists],
            source_path=self.source_path,
            namespace=self.namespace,
            has_playlists_element=self.has_playlists_element,
        )
