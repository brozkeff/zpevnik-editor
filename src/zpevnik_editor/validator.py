"""Validace databáze písní a playlistů."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from zpevnik_editor.dedup import normalize_title
from zpevnik_editor.models import XML_NAMESPACE, Database, SongKey

_YOUTUBE_RE = re.compile(r"^https?://(www\.)?(youtube\.com|youtu\.be|m\.youtube\.com)/", re.I)
_INT_RE = re.compile(r"^-?\d+$")
_INVALID_XML_CHAR_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F\uFFFE\uFFFF]")


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Jeden nález validace."""

    severity: Severity
    code: str
    message: str
    target_type: str = "db"  # "db" | "song" | "playlist"
    song_key: SongKey | None = None
    playlist_id: str | None = None


@dataclass(slots=True)
class ValidationReport:
    """Souhrn všech nálezů validace."""

    issues: list[ValidationIssue]

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == Severity.ERROR]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == Severity.WARNING]

    @property
    def infos(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == Severity.INFO]

    @property
    def is_valid(self) -> bool:
        return not self.errors


def validate_database(db: Database) -> ValidationReport:
    """Provede kompletní kontrolu databáze (chyby, varování, info)."""
    issues: list[ValidationIssue] = []

    if db.namespace and db.namespace != XML_NAMESPACE:
        issues.append(
            ValidationIssue(
                severity=Severity.WARNING,
                code="NAMESPACE_MISMATCH",
                message=f"Nestandardní namespace '{db.namespace}' (očekáváno '{XML_NAMESPACE}').",
            )
        )

    seen_keys: dict[SongKey, int] = {}
    id_to_sources: dict[str, set[str]] = defaultdict(set)
    norm_title_to_keys: dict[str, list[SongKey]] = defaultdict(list)

    for idx, song in enumerate(db.songs, start=1):
        key = song.key
        label = song.title.strip() or song.song_id or f"píseň #{idx}"

        if not song.song_id.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="MISSING_ID",
                    message=f"Píseň '{label}' nemá vyplněné ID.",
                    target_type="song",
                    song_key=key,
                )
            )
        if not song.title.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="MISSING_TITLE",
                    message=f"Píseň {key.format_label()} nemá vyplněný název (title).",
                    target_type="song",
                    song_key=key,
                )
            )
        if not song.groupname.strip() or not song.source_type:
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="MISSING_GROUPNAME",
                    message=f"Píseň '{label}' nemá platný zdroj (groupname).",
                    target_type="song",
                    song_key=key,
                )
            )

        if key in seen_keys:
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="DUPLICATE_SONG_KEY",
                    message=f"Duplicitní klíč písně {key.format_label()} ('{label}').",
                    target_type="song",
                    song_key=key,
                )
            )
        else:
            seen_keys[key] = idx

        if song.song_id.strip():
            id_to_sources[song.song_id].add(song.source_type)

        if song.step is not None and song.step != "" and not _INT_RE.match(song.step.strip()):
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="INVALID_STEP",
                    message=f"Píseň '{label}' má nečíselnou transpozici step='{song.step}'.",
                    target_type="song",
                    song_key=key,
                )
            )

        # Kontrola zakázaných XML 1.0 řídicích znaků
        for field_name, value in (
            ("ID", song.song_id),
            ("title", song.title),
            ("author", song.author),
            ("authorId", song.author_id),
            ("groupname", song.groupname),
            ("lang", song.lang),
            ("songtext", song.songtext),
            ("youtube", song.youtube or ""),
            ("step", song.step or ""),
        ):
            if _INVALID_XML_CHAR_RE.search(value):
                issues.append(
                    ValidationIssue(
                        severity=Severity.ERROR,
                        code="INVALID_XML_CHAR",
                        message=(
                            f"Píseň '{label}' obsahuje zakázaný XML znak v poli '{field_name}'."
                        ),
                        target_type="song",
                        song_key=key,
                    )
                )

        if not song.songtext.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="EMPTY_SONGTEXT",
                    message=f"Píseň '{label}' ({key.format_label()}) má prázdný text.",
                    target_type="song",
                    song_key=key,
                )
            )
        if not song.author.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="EMPTY_AUTHOR",
                    message=f"Píseň '{label}' ({key.format_label()}) nemá interpreta.",
                    target_type="song",
                    song_key=key,
                )
            )
        if not song.author_id.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="EMPTY_AUTHOR_ID",
                    message=f"Píseň '{label}' ({key.format_label()}) nemá vyplněné authorId.",
                    target_type="song",
                    song_key=key,
                )
            )
        if not song.lang.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="EMPTY_LANG",
                    message=f"Píseň '{label}' ({key.format_label()}) nemá vyplněný jazyk (lang).",
                    target_type="song",
                    song_key=key,
                )
            )
        if song.youtube and not _YOUTUBE_RE.match(song.youtube.strip()):
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="INVALID_YOUTUBE_URL",
                    message=f"Píseň '{label}' má nestandardní YouTube odkaz: {song.youtube}",
                    target_type="song",
                    song_key=key,
                )
            )
        if song.extra_tags:
            tags_str = ", ".join(sorted(song.extra_tags))
            issues.append(
                ValidationIssue(
                    severity=Severity.INFO,
                    code="EXTRA_SONG_TAGS",
                    message=f"Píseň '{label}' obsahuje neznámé tagy (zachovají se): {tags_str}",
                    target_type="song",
                    song_key=key,
                )
            )

        norm_t = normalize_title(song.title)
        if norm_t:
            norm_title_to_keys[norm_t].append(key)

    # Kolize samotného ID napříč zdroji (informativní)
    for song_id, sources in sorted(id_to_sources.items()):
        if len(sources) > 1:
            joined = ", ".join(sorted(sources))
            issues.append(
                ValidationIssue(
                    severity=Severity.INFO,
                    code="SHARED_ID_ACROSS_SOURCES",
                    message=f"ID '{song_id}' se vyskytuje ve více zdrojích: {joined}.",
                )
            )

    # Podobné/shodné názvy (informativní / varování)
    for norm_t, keys in sorted(norm_title_to_keys.items()):
        if len(keys) > 1:
            refs = ", ".join(k.format_label() for k in keys[:5])
            suffix = f" (+{len(keys) - 5} dalších)" if len(keys) > 5 else ""
            issues.append(
                ValidationIssue(
                    severity=Severity.INFO,
                    code="DUPLICATE_TITLE",
                    message=(
                        f"Stejný normalizovaný název '{norm_t}' u {len(keys)} písní: "
                        f"{refs}{suffix}."
                    ),
                )
            )

    # Kontrola playlistů a jejich referencí
    valid_song_keys = set(seen_keys)
    seen_playlists: set[str] = set()
    for pl in db.playlists:
        pl_label = pl.title or pl.playlist_id or "(bez názvu)"
        if not pl.playlist_id.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="MISSING_PLAYLIST_ID",
                    message=f"Playlist '{pl_label}' nemá vyplněné ID.",
                    target_type="playlist",
                    playlist_id=pl.playlist_id,
                )
            )
        if not pl.title.strip():
            issues.append(
                ValidationIssue(
                    severity=Severity.WARNING,
                    code="MISSING_PLAYLIST_TITLE",
                    message=f"Playlist '{pl.playlist_id}' nemá vyplněný název.",
                    target_type="playlist",
                    playlist_id=pl.playlist_id,
                )
            )
        if pl.playlist_id in seen_playlists:
            issues.append(
                ValidationIssue(
                    severity=Severity.ERROR,
                    code="DUPLICATE_PLAYLIST_ID",
                    message=f"Duplicitní ID playlistu '{pl.playlist_id}'.",
                    target_type="playlist",
                    playlist_id=pl.playlist_id,
                )
            )
        seen_playlists.add(pl.playlist_id)

        seen_in_pl: set[SongKey] = set()
        for entry in pl.entries:
            ekey = entry.key
            if ekey not in valid_song_keys:
                issues.append(
                    ValidationIssue(
                        severity=Severity.ERROR,
                        code="DANGLING_PLAYLIST_REF",
                        message=(
                            f"Playlist '{pl_label}' odkazuje na neexistující píseň "
                            f"{ekey.format_label()}."
                        ),
                        target_type="playlist",
                        playlist_id=pl.playlist_id,
                        song_key=ekey,
                    )
                )
            if ekey in seen_in_pl:
                issues.append(
                    ValidationIssue(
                        severity=Severity.WARNING,
                        code="DUPLICATE_IN_PLAYLIST",
                        message=(
                            f"Playlist '{pl_label}' obsahuje duplicitní píseň "
                            f"{ekey.format_label()}."
                        ),
                        target_type="playlist",
                        playlist_id=pl.playlist_id,
                        song_key=ekey,
                    )
                )
            seen_in_pl.add(ekey)

    return ValidationReport(issues=issues)
