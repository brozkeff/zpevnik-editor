# Build skript pro PyInstaller --onefile EXE a distribuční ZIP (EUPL-1.2)
param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Pyproject = Get-Content -Raw -Path (Join-Path $RepoRoot "pyproject.toml")
if ($Pyproject -notmatch '(?m)^version\s*=\s*"([^"]+)"') {
    throw "Nepodařilo se zjistit verzi z pyproject.toml."
}
$ProjectVersion = $Matches[1]
if ($Version -and $Version -cne $ProjectVersion) {
    throw "Zadaná verze se liší od verze v pyproject.toml."
}
$Version = $ProjectVersion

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

$PackageName = "zpevnik-editor-v$Version-win64"
$StageDir = Join-Path $BuildDir $PackageName
if ($env:ZPEVNIK_STAGE_ONLY -eq "1" -and $env:ZPEVNIK_PACKAGE_ONLY -eq "1") {
    throw "Režimy ZPEVNIK_STAGE_ONLY a ZPEVNIK_PACKAGE_ONLY nelze kombinovat."
}
if ($env:ZPEVNIK_PACKAGE_ONLY -ne "1") {
    & $UvCmd run --locked --group release python "src/zpevnik_editor/guide.py"
    if ($LASTEXITCODE -ne 0) { throw "Příručku se nepodařilo sestavit." }

    Write-Host "==> Spouštím PyInstaller (--onefile, --windowed)..." -ForegroundColor Cyan
    & $UvCmd run --locked --group release pyinstaller `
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

    if (Test-Path $StageDir) {
        Remove-Item -Recurse -Force $StageDir
    }
    New-Item -ItemType Directory -Force -Path $StageDir | Out-Null
    $StageDocs = Join-Path $StageDir "docs"
    New-Item -ItemType Directory -Force -Path $StageDocs | Out-Null
    Copy-Item "docs/screenshot.png" $StageDocs

    Copy-Item "build/prirucka.html" $StageDir
    Copy-Item $ExePath (Join-Path $StageDir "ZpevnikEditor.exe")
    foreach ($doc in @("LICENSE", "LICENSE.cs", "COPYRIGHT", "README.md", "CHANGELOG.md")) {
        $SrcDoc = Join-Path $RepoRoot $doc
        Copy-Item $SrcDoc (Join-Path $StageDir $doc)
    }
}
if ($env:ZPEVNIK_STAGE_ONLY -eq "1") {
    Write-Host "Připraveno: $StageDir"
    exit 0
}
foreach ($doc in @("ZpevnikEditor.exe", "prirucka.html", "LICENSE", "LICENSE.cs", "COPYRIGHT", "README.md", "CHANGELOG.md")) {
    if (-not (Test-Path -PathType Leaf (Join-Path $StageDir $doc))) {
        throw "V připraveném balíčku chybí $doc"
    }
}
Write-Host "==> Balím distribuční ZIP..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
$ZipPath = Join-Path $ReleaseDir "$PackageName.zip"
if (Test-Path $ZipPath) {
    throw "ZIP již existuje: $ZipPath"
}
Compress-Archive -Path $StageDir -DestinationPath $ZipPath -CompressionLevel Optimal

Write-Host ""
Write-Host "Hotovo!" -ForegroundColor Green
Write-Host "  EXE: $(Join-Path $DistDir 'ZpevnikEditor.exe')"
Write-Host "  ZIP: $ZipPath"
