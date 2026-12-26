@echo off
setlocal
cd /d "%~dp0"

set "UV_CMD=uv"
where uv >nul 2>&1
if errorlevel 1 (
    if exist "%USERPROFILE%\.local\bin\uv.exe" (
        set "UV_CMD=%USERPROFILE%\.local\bin\uv.exe"
    ) else (
        echo [CHYBA] Nastroj uv nebyl nalezen v PATH ani v "%USERPROFILE%\.local\bin\uv.exe".
        echo Nainstalujte uv: https://docs.astral.sh/uv/
        pause
        exit /b 1
    )
)

set "PYTHONPATH=%~dp0src"
"%UV_CMD%" run python -m zpevnik_editor
if errorlevel 1 (
    echo.
    echo [CHYBA] Aplikace skoncila s chybou (kod %errorlevel%).
    pause
    exit /b %errorlevel%
)
