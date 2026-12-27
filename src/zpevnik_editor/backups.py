"""Lokální verzování a zálohování XML v `exporty/YYYY-MM-DD/` s časovým razítkem."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from zpevnik_editor.models import Database
from zpevnik_editor.xml_io import load_database, save_database

_REASON_CLEAN_RE = re.compile(r"[^a-zA-Z0-9_-]+")


@dataclass(slots=True)
class BackupEntry:
    """Záznam jedné zálohy/verze v `exporty/manifest.json`."""

    filename: str
    relative_path: str
    created_at: str
    sha256: str
    size_bytes: int
    songs_count: int
    playlists_count: int
    reason: str
    note: str = ""
    source_path: str = ""


@dataclass(slots=True)
class DatabaseDiff:
    """Stručné porovnání dvou databází (např. záloha vs. aktuální stav)."""

    added_songs: int
    removed_songs: int
    changed_songs: int
    added_playlists: int
    removed_playlists: int
    changed_playlists: int
    sample_changes: list[str]


def compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sanitize_reason(reason: str) -> str:
    cleaned = _REASON_CLEAN_RE.sub("-", reason.strip().lower()).strip("-")
    return cleaned or "snapshot"


def _strip_zpk_suffix(name: str) -> str:
    if name.lower().endswith(".zpk.xml"):
        return name[: -len(".zpk.xml")]
    if name.lower().endswith(".xml"):
        return name[:-4]
    return name


def _write_json_atomic(path: Path, data: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".manifest.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def compare_databases(old_db: Database, new_db: Database, max_samples: int = 20) -> DatabaseDiff:
    """Porovná dvě databáze po kompozitních klíčích písní a ID playlistů."""
    old_songs = old_db.song_index()
    new_songs = new_db.song_index()
    old_keys = set(old_songs)
    new_keys = set(new_songs)

    added_keys = sorted(new_keys - old_keys)
    removed_keys = sorted(old_keys - new_keys)
    common_keys = sorted(old_keys & new_keys)

    changed_songs = 0
    samples: list[str] = []
    for key in added_keys:
        if len(samples) < max_samples:
            samples.append(f"+ píseň {key.format_label()} ({new_songs[key].title})")
    for key in removed_keys:
        if len(samples) < max_samples:
            samples.append(f"- píseň {key.format_label()} ({old_songs[key].title})")
    for key in common_keys:
        diffs = old_songs[key].diff_fields(new_songs[key])
        if diffs:
            changed_songs += 1
            if len(samples) < max_samples:
                joined = ", ".join(diffs)
                samples.append(f"~ píseň {key.format_label()} ({new_songs[key].title}): {joined}")

    old_pls = {p.playlist_id: p for p in old_db.playlists}
    new_pls = {p.playlist_id: p for p in new_db.playlists}
    added_pls = sorted(set(new_pls) - set(old_pls))
    removed_pls = sorted(set(old_pls) - set(new_pls))
    changed_pls = 0
    for pid in sorted(set(old_pls) & set(new_pls)):
        if old_pls[pid].title != new_pls[pid].title or old_pls[pid].entries != new_pls[pid].entries:
            changed_pls += 1
            if len(samples) < max_samples:
                samples.append(
                    f"~ playlist '{new_pls[pid].title}' "
                    f"({len(old_pls[pid].entries)} -> {len(new_pls[pid].entries)} písní)"
                )

    return DatabaseDiff(
        added_songs=len(added_keys),
        removed_songs=len(removed_keys),
        changed_songs=changed_songs,
        added_playlists=len(added_pls),
        removed_playlists=len(removed_pls),
        changed_playlists=changed_pls,
        sample_changes=samples,
    )


class BackupManager:
    """Spravuje zálohy a verze XML souborů uvnitř složky `exporty/`."""

    def __init__(self, exports_root: Path | str = Path("exporty")) -> None:
        self.exports_root = Path(exports_root)
        self.manifest_path = self.exports_root / "manifest.json"

    def _load_manifest(self) -> list[BackupEntry]:
        if not self.manifest_path.exists():
            return []
        try:
            raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        entries: list[BackupEntry] = []
        for item in raw:
            if isinstance(item, dict) and "relative_path" in item:
                entries.append(BackupEntry(**item))
        return entries

    def _save_manifest(self, entries: list[BackupEntry]) -> None:
        _write_json_atomic(self.manifest_path, [asdict(e) for e in entries])

    def list_backups(self) -> list[BackupEntry]:
        """Vrátí uložené zálohy seřazené od nejnovější po nejstarší."""
        entries = self._load_manifest()
        return sorted(entries, key=lambda e: e.created_at, reverse=True)

    def discover_export_files(self) -> list[Path]:
        """Najde všechny `.xml` soubory ve složce `exporty/` od nejnovějšího."""
        if not self.exports_root.exists():
            return []
        files = [p for p in self.exports_root.rglob("*.xml") if p.is_file()]
        return sorted(files, key=lambda p: (p.parent.name, p.name), reverse=True)

    def create_backup(
        self,
        source_file: Path | str,
        reason: str = "backup",
        note: str = "",
        base_name: str | None = None,
        now: datetime | None = None,
        deduplicate: bool = True,
    ) -> tuple[BackupEntry, bool]:
        """Vytvoří časově označenou kopii souboru v `exporty/YYYY-MM-DD/`.

        Vrací `(entry, created)`, kde `created=False` znamená, že shodný SHA-256
        už existuje v manifestu.
        """
        src = Path(source_file)
        sha256 = compute_sha256(src)
        entries = self._load_manifest()

        if deduplicate:
            for existing in entries:
                existing_path = self.exports_root / existing.relative_path
                if existing.sha256 == sha256 and existing_path.exists():
                    return existing, False

        ts = now or datetime.now()
        date_dir = self.exports_root / ts.strftime("%Y-%m-%d")
        date_dir.mkdir(parents=True, exist_ok=True)

        stem = _sanitize_reason(base_name or _strip_zpk_suffix(src.name))
        reason_slug = _sanitize_reason(reason)
        filename = f"{stem}_{ts.strftime('%Y-%m-%d_%H-%M-%S')}_{reason_slug}.zpk.xml"
        target = date_dir / filename
        counter = 1
        while target.exists():
            filename = f"{stem}_{ts.strftime('%Y-%m-%d_%H-%M-%S')}_{reason_slug}_{counter}.zpk.xml"
            target = date_dir / filename
            counter += 1

        shutil.copy2(src, target)
        db = load_database(target)

        entry = BackupEntry(
            filename=filename,
            relative_path=target.relative_to(self.exports_root).as_posix(),
            created_at=ts.isoformat(timespec="seconds"),
            sha256=sha256,
            size_bytes=target.stat().st_size,
            songs_count=len(db.songs),
            playlists_count=len(db.playlists),
            reason=reason,
            note=note,
            source_path=str(src),
        )
        entries.append(entry)
        self._save_manifest(entries)
        return entry, True

    def create_snapshot_from_db(
        self,
        db: Database,
        reason: str = "snapshot",
        note: str = "",
        base_name: str = "export",
        now: datetime | None = None,
    ) -> tuple[BackupEntry, bool]:
        """Uloží aktuální stav `Database` v paměti jako zálohu do `exporty/YYYY-MM-DD/`."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_file = Path(tmp_dir) / f"{base_name}.zpk.xml"
            save_database(db, tmp_file)
            return self.create_backup(
                tmp_file,
                reason=reason,
                note=note,
                base_name=base_name,
                now=now,
                deduplicate=True,
            )

    def resolve_path(self, entry: BackupEntry) -> Path:
        return self.exports_root / entry.relative_path

    def restore_to(self, entry: BackupEntry, destination: Path | str) -> Path:
        """Obnoví zvolenou zálohu do cílové cesty (před přepsáním zálohuje cíl)."""
        src = self.resolve_path(entry)
        if not src.exists():
            raise FileNotFoundError(f"Záloha neexistuje: {src}")
        dst = Path(destination)
        if dst.exists():
            self.create_backup(
                dst, reason="before-restore", note=f"Před obnovou z {entry.filename}"
            )
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return dst
