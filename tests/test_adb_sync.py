from __future__ import annotations

import subprocess
from pathlib import Path

from zpevnik_editor.adb_sync import (
    DEFAULT_PACKAGE,
    DEFAULT_WSA_ENDPOINT,
    AdbClient,
    remote_export_path,
)


def _fake_runner_factory() -> tuple[list[list[str]], AdbClient]:
    calls: list[list[str]] = []

    def runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    return calls, AdbClient(adb_path="adb", runner=runner)


def test_remote_export_path() -> None:
    assert (
        remote_export_path("eu.karelhovorka.zpevnik.plus")
        == "/sdcard/Android/data/eu.karelhovorka.zpevnik.plus/files/export.zpk.xml"
    )
    assert (
        remote_export_path("eu.karelhovorka.zpevnik")
        == "/sdcard/Android/data/eu.karelhovorka.zpevnik/files/export.zpk.xml"
    )


def test_push_and_pull_commands(tmp_path: Path) -> None:
    src = tmp_path / "export.zpk.xml"
    src.write_text("<InetSongDb/>", encoding="utf-8")

    calls, client = _fake_runner_factory()
    res_push = client.push_xml(src)
    assert all(r.ok for r in res_push)
    assert calls[0] == ["adb", "connect", DEFAULT_WSA_ENDPOINT]
    assert calls[1] == [
        "adb",
        "-s",
        DEFAULT_WSA_ENDPOINT,
        "push",
        str(src),
        remote_export_path(DEFAULT_PACKAGE),
    ]

    dest = tmp_path / "sub" / "pulled.zpk.xml"
    calls.clear()
    res_pull = client.pull_xml(dest, package="eu.karelhovorka.zpevnik")
    assert all(r.ok for r in res_pull)
    assert dest.parent.exists()
    assert calls[1] == [
        "adb",
        "-s",
        DEFAULT_WSA_ENDPOINT,
        "pull",
        remote_export_path("eu.karelhovorka.zpevnik"),
        str(dest),
    ]


def test_push_missing_file_returns_error(tmp_path: Path) -> None:
    calls, client = _fake_runner_factory()
    res = client.push_xml(tmp_path / "neexistuje.xml")
    assert not res[0].ok
    assert calls == []
