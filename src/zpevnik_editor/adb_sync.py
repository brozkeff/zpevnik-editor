"""Synchronizace `export.zpk.xml` s WSA emulátorem nebo Android zařízením přes ADB."""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

DEFAULT_WSA_ENDPOINT = "127.0.0.1:58526"
DEFAULT_PACKAGE = "eu.karelhovorka.zpevnik.plus"
KNOWN_PACKAGES = (
    "eu.karelhovorka.zpevnik.plus",
    "eu.karelhovorka.zpevnik",
)


def remote_export_path(package: str = DEFAULT_PACKAGE) -> str:
    """Vrátí cílovou cestu souboru `export.zpk.xml` uvnitř Android zařízení/WSA."""
    pkg = package.strip() or DEFAULT_PACKAGE
    return f"/sdcard/Android/data/{pkg}/files/export.zpk.xml"


def find_adb_executable() -> str | None:
    """Vyhledá ADB v PATH a v běžných umístěních Android SDK."""
    in_path = shutil.which("adb")
    if in_path:
        return in_path

    if os.name != "nt":
        roots = [
            Path(os.environ[key])
            for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT")
            if os.environ.get(key)
        ]
        roots.extend((Path.home() / "Library/Android/sdk", Path.home() / "Android/Sdk"))
        for root in roots:
            adb = root / "platform-tools/adb"
            if adb.is_file() and os.access(adb, os.X_OK):
                return str(adb)
        return None

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates: list[Path] = [
        Path(r"C:\platform-tools\adb.exe"),
        Path(r"C:\adb\adb.exe"),
    ]
    if local_app_data:
        lad = Path(local_app_data)
        candidates.append(lad / "Microsoft" / "WinGet" / "Links" / "adb.exe")
        candidates.append(lad / "Android" / "Sdk" / "platform-tools" / "adb.exe")
        winget_pkgs = lad / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.exists():
            candidates.extend(winget_pkgs.glob("Google.PlatformTools_*/platform-tools/adb.exe"))

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


@dataclass(frozen=True, slots=True)
class AdbResult:
    """Výsledek jednoho ADB příkazu."""

    command: list[str]
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    @property
    def combined_output(self) -> str:
        parts = [p.strip() for p in (self.stdout, self.stderr) if p.strip()]
        return "\n".join(parts)


RunnerFn = Callable[[list[str]], subprocess.CompletedProcess[str]]


def _default_runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )


class AdbClient:
    """Tenký wrapper nad `adb` pro nahrání a stažení `export.zpk.xml`."""

    def __init__(
        self,
        adb_path: str | None = None,
        runner: RunnerFn | None = None,
    ) -> None:
        self.adb_path = adb_path or find_adb_executable() or "adb"
        self._runner = runner or _default_runner

    def _run(self, args: list[str]) -> AdbResult:
        cmd = [self.adb_path, *args]
        try:
            proc = self._runner(cmd)
        except FileNotFoundError:
            return AdbResult(
                command=cmd,
                returncode=127,
                stdout="",
                stderr=f"Soubor adb nebyl nalezen: {self.adb_path}",
            )
        except subprocess.TimeoutExpired:
            return AdbResult(
                command=cmd,
                returncode=124,
                stdout="",
                stderr="Příkaz adb vypršel (timeout 30 s).",
            )
        except OSError as exc:
            return AdbResult(
                command=cmd,
                returncode=1,
                stdout="",
                stderr=str(exc),
            )
        return AdbResult(
            command=cmd,
            returncode=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
        )

    def connect(self, endpoint: str = DEFAULT_WSA_ENDPOINT) -> AdbResult:
        return self._run(["connect", endpoint.strip()])

    def devices(self) -> AdbResult:
        return self._run(["devices"])

    def _target_args(self, endpoint: str) -> list[str]:
        ep = endpoint.strip()
        return ["-s", ep] if ep else []

    def push_xml(
        self,
        local_path: Path | str,
        package: str = DEFAULT_PACKAGE,
        endpoint: str = DEFAULT_WSA_ENDPOINT,
        auto_connect: bool = True,
    ) -> list[AdbResult]:
        """Nahraje lokální XML soubor do složky aplikace v emulátoru/zařízení."""
        src = Path(local_path)
        if not src.is_file():
            return [
                AdbResult(
                    command=["push", str(src)],
                    returncode=2,
                    stdout="",
                    stderr=f"Lokální soubor neexistuje: {src}",
                )
            ]

        results: list[AdbResult] = []
        if auto_connect and endpoint.strip():
            results.append(self.connect(endpoint))

        remote = remote_export_path(package)
        results.append(self._run([*self._target_args(endpoint), "push", str(src), remote]))
        return results

    def pull_xml(
        self,
        local_dest: Path | str,
        package: str = DEFAULT_PACKAGE,
        endpoint: str = DEFAULT_WSA_ENDPOINT,
        auto_connect: bool = True,
    ) -> list[AdbResult]:
        """Stáhne `export.zpk.xml` z emulátoru/zařízení do lokální cesty."""
        dst = Path(local_dest)
        dst.parent.mkdir(parents=True, exist_ok=True)

        results: list[AdbResult] = []
        if auto_connect and endpoint.strip():
            results.append(self.connect(endpoint))

        remote = remote_export_path(package)
        results.append(self._run([*self._target_args(endpoint), "pull", remote, str(dst)]))
        return results
