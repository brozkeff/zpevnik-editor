from __future__ import annotations

from datetime import datetime
from pathlib import Path

from zpevnik_editor.backups import BackupManager, compare_databases
from zpevnik_editor.models import Database, Song
from zpevnik_editor.xml_io import save_database


def test_backup_date_folder_timestamp_and_dedup(tmp_path: Path) -> None:
    exports_root = tmp_path / "exporty"
    mgr = BackupManager(exports_root=exports_root)

    src = tmp_path / "export.zpk.xml"
    db = Database(songs=[Song(song_id="1", groupname="[local]", title="Test", songtext="A")])
    save_database(db, src)

    ts = datetime(2026, 12, 26, 11, 15, 30)
    entry1, created1 = mgr.create_backup(src, reason="manual", note="první", now=ts)
    assert created1 is True
    assert entry1.relative_path == "2026-12-26/export_2026-12-26_11-15-30_manual.zpk.xml"
    assert (exports_root / entry1.relative_path).exists()

    entry2, created2 = mgr.create_backup(src, reason="manual", now=ts)
    assert created2 is False
    assert entry2.sha256 == entry1.sha256

    db2 = Database(songs=[Song(song_id="1", groupname="[local]", title="Test", songtext="B")])
    diff = compare_databases(db, db2)
    assert diff.changed_songs == 1
    assert diff.added_songs == 0
    assert diff.removed_songs == 0

    restored = tmp_path / "restored.zpk.xml"
    mgr.restore_to(entry1, restored)
    assert restored.exists()
