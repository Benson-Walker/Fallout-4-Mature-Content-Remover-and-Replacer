<#
.SYNOPSIS
    Copy Fallout 4's saves, INIs and load order into backups\, and check the copy.

.DESCRIPTION
    Copies Documents\My Games\Fallout4 and %LOCALAPPDATA%\Fallout4 (plus any -ExtraPath
    folders, e.g. an MO2 profile) to backups\<Label>-<time>\. Never overwrites or deletes
    anything. Writes MANIFEST.sha256 (sha256sum format) and checks every copied file
    against its original.

.EXAMPLE
    .\Backup-Fallout4UserData.ps1
.EXAMPLE
    .\Backup-Fallout4UserData.ps1 -Label profile-S3 -ExtraPath 'D:\Modding\MO2\profiles\Teen Conversion'
#>
[CmdletBinding()]
param(
    [string[]]$ExtraPath = @(),
    [string]$Label = 'userdata',
    [switch]$SkipUserData   # only back up the -ExtraPath folders
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Fo4Common.ps1"

if (Test-GameRunning) { throw 'Fallout 4 is running. Close it first so saves are not copied half-written.' }

$sources = [ordered]@{}
if (-not $SkipUserData) {
    $u = Get-UserDataDirs
    if (Test-Path -LiteralPath $u.MyGames) { $sources['MyGames_Fallout4'] = $u.MyGames }
    if (Test-Path -LiteralPath $u.LocalAppData) { $sources['LocalAppData_Fallout4'] = $u.LocalAppData }
    if ($u.DocsInOneDrive) { Write-Warning 'Documents is inside OneDrive. If files are "online-only", the copy downloads them first.' }
}
foreach ($x in $ExtraPath) {
    if (-not (Test-Path -LiteralPath $x -PathType Container)) { throw "Not a folder: $x" }
    $full = (Resolve-Path -LiteralPath $x).Path
    $sources["extra_$(Split-Path -Leaf $full)"] = $full
}
if ($sources.Count -eq 0) { throw 'Nothing found to back up.' }

$safe = ($Label -replace '[^A-Za-z0-9_-]', '')
if (-not $safe) { $safe = 'userdata' }
$dest = Join-Path $script:BackupDir "$safe-$(Get-Stamp)"
if (Test-Path -LiteralPath $dest) { throw "$dest already exists" }
New-Item -ItemType Directory -Path $dest | Out-Null

$manifest = New-Object System.Collections.Generic.List[string]
$bad = @()
foreach ($name in $sources.Keys) {
    $src = $sources[$name].TrimEnd('\')
    $to = Join-Path $dest $name
    Write-Host "Copying $src -> $to"
    Copy-Item -LiteralPath $src -Destination $to -Recurse
    foreach ($f in Get-ChildItem -LiteralPath $src -Recurse -File -Force | Sort-Object FullName) {
        $rel = $f.FullName.Substring($src.Length + 1)
        $copy = Join-Path $to $rel
        $h1 = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        $h2 = $null
        if (Test-Path -LiteralPath $copy) { $h2 = (Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash.ToLowerInvariant() }
        if ($h1 -ne $h2) { $bad += $rel }
        $manifest.Add("$h1  $name/$($rel.Replace('\', '/'))")
    }
}
$enc = New-Object Text.UTF8Encoding $false
[IO.File]::WriteAllLines((Join-Path $dest 'MANIFEST.sha256'), $manifest, $enc)
[IO.File]::WriteAllLines((Join-Path $dest 'SOURCES.txt'), [string[]]@($sources.Keys | ForEach-Object { "$_`t$($sources[$_])" }), $enc)

Write-Host "$($manifest.Count) files backed up to $dest"
if ($bad.Count) {
    Write-Host 'MISMATCH (copy differs from original):' -ForegroundColor Red
    $bad | ForEach-Object { Write-Host "  $_" }
    exit 1
}
Write-Host 'Verified: every copied file matches its original.' -ForegroundColor Green
