# Build skript pro PyInstaller --onefile EXE a distribuční ZIP (EUPL-1.2)
param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

if (-not $Version) {
    $pyproject = Get-Content -Raw -Path (Join-Path $RepoRoot "pyproject.toml")
    if ($pyproject -match 'version\s*=\s*"([^"]+)"') {
        $Version = $Matches[1]
    } else {
        throw "Nepodařilo se zjistit verzi z pyproject.toml"
    }
}

$UvCmd = "uv"
if (-not (Get-Command $UvCmd -ErrorAction SilentlyContinue)) {
    $Candidate = Join-Path $env:USERPROFILE ".local\bin\uv.exe"
    if (Test-Path $Candidate) {
        $UvCmd = $Candidate
    } else {
        throw "Nástroj uv nebyl nalezen."
    }
}

$DistDir = Join-Path $RepoRoot "dist"
$ReleaseDir = Join-Path $RepoRoot "release"
$BuildDir = Join-Path $RepoRoot "build"
$IconPath = Join-Path $RepoRoot "src\zpevnik_editor\assets\app_icon.ico"
$AssetsSrc = Join-Path $RepoRoot "src\zpevnik_editor\assets"

& $UvCmd run python "src/zpevnik_editor/guide.py"
if ($LASTEXITCODE -ne 0) { throw "Příručku se nepodařilo sestavit." }

Write-Host "==> Spouštím PyInstaller (--onefile, --windowed)..." -ForegroundColor Cyan
& $UvCmd run --with pyinstaller pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "ZpevnikEditor" `
    --icon "$IconPath" `
    --paths "src" `
    --add-data "$AssetsSrc;zpevnik_editor\assets" `
    --add-data "build/prirucka.html;zpevnik_editor" `
    --exclude-module markdown `
    --distpath "$DistDir" `
    --workpath "$BuildDir" `
    "src/zpevnik_editor/__main__.py"

if ($LASTEXITCODE -ne 0) { throw "PyInstaller selhal." }
$ExePath = Join-Path $DistDir "ZpevnikEditor.exe"
if (-not (Test-Path $ExePath)) {
    throw "Kompilace selhala: nebyl nalezen $ExePath"
}

Write-Host "==> Balím distribuční ZIP..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
$PackageName = "zpevnik-editor-v$Version-win64"
$StageDir = Join-Path $BuildDir $PackageName
if (Test-Path $StageDir) {
    Remove-Item -Recurse -Force $StageDir
}
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

Copy-Item "build/prirucka.html" $StageDir
Copy-Item $ExePath (Join-Path $StageDir "ZpevnikEditor.exe")
foreach ($doc in @("LICENSE", "README.md", "CHANGELOG.md")) {
    $SrcDoc = Join-Path $RepoRoot $doc
    if (Test-Path $SrcDoc) {
        Copy-Item $SrcDoc (Join-Path $StageDir $doc)
    }
}

$ZipPath = Join-Path $ReleaseDir "$PackageName.zip"
if (Test-Path $ZipPath) {
    Remove-Item -Force $ZipPath
}
Compress-Archive -Path $StageDir -DestinationPath $ZipPath -CompressionLevel Optimal

Write-Host ""
Write-Host "Hotovo!" -ForegroundColor Green
Write-Host "  EXE: $ExePath"
Write-Host "  ZIP: $ZipPath"
