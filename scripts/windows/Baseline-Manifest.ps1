<#
.SYNOPSIS
    Record the state of the original game folder, and later check it hasn't changed.

.DESCRIPTION
    -Mode Create  writes environment\baseline-<time>.manifest.csv (a new file every time).
                  Every file gets size + modified time; every file except .ba2 gets a SHA-256.
                  -IncludeArchives hashes the .ba2 archives too (slow: tens of GB).
    -Mode Verify  compares the folder with the newest manifest (or -Manifest). Reads only.
                  Exit code 0 = unchanged, 1 = changes found.

.EXAMPLE
    .\Baseline-Manifest.ps1 -Mode Create -IncludeArchives
.EXAMPLE
    .\Baseline-Manifest.ps1 -Mode Verify
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidateSet('Create', 'Verify')][string]$Mode,
    [string]$GamePath,
    [switch]$IncludeArchives,
    [string]$Manifest
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Fo4Common.ps1"

$game = Select-SingleInstall $GamePath
$game = $game.TrimEnd('\')

function Get-GameFiles {
    Get-ChildItem -LiteralPath $game -Recurse -File -Force | Sort-Object FullName
}

function Get-Rel([string]$full) { $full.Substring($game.Length + 1).Replace('\', '/') }

if ($Mode -eq 'Create') {
    New-Item -ItemType Directory -Force -Path $script:EnvDir | Out-Null
    $out = Join-Path $script:EnvDir "baseline-$(Get-Stamp).manifest.csv"
    if (Test-Path -LiteralPath $out) { throw "$out already exists" }
    $files = @(Get-GameFiles)
    $rows = New-Object System.Collections.Generic.List[string]
    $rows.Add("#game_path,`"$game`"")
    $rows.Add('rel_path,size,mtime_utc_ticks,sha256')
    $i = 0
    foreach ($f in $files) {
        $i++
        if ($i % 50 -eq 0) { Write-Progress -Activity 'Hashing game files' -Status "$i / $($files.Count)" -PercentComplete (100 * $i / $files.Count) }
        $rel = Get-Rel $f.FullName
        $h = ''
        if ($IncludeArchives -or -not $rel.ToLowerInvariant().EndsWith('.ba2')) {
            $h = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        }
        $rows.Add(('"{0}",{1},{2},{3}' -f $rel.Replace('"', '""'), $f.Length, $f.LastWriteTimeUtc.Ticks, $h))
    }
    Write-Progress -Activity 'Hashing game files' -Completed
    [IO.File]::WriteAllLines($out, $rows, (New-Object Text.UTF8Encoding $false))
    Write-Host "$($files.Count) files recorded in $out"
    exit 0
}

# Verify
if (-not $Manifest) {
    $latest = Get-ChildItem -LiteralPath $script:EnvDir -Filter 'baseline-*.manifest.csv' -ErrorAction SilentlyContinue |
              Sort-Object Name | Select-Object -Last 1
    if (-not $latest) { throw 'No baseline manifest yet. Run -Mode Create first.' }
    $Manifest = $latest.FullName
}
$lines = Get-Content -LiteralPath $Manifest
if ($lines[0] -match '^#game_path,"(.*)"$' -and $Matches[1] -ne $game) {
    Write-Host "Note: manifest was taken of $($Matches[1]), checking $game"
}
$old = @{}
foreach ($row in ($lines | Select-Object -Skip 2 | ConvertFrom-Csv -Header rel_path, size, ticks, sha256)) {
    $old[$row.rel_path] = $row
}

$added = @(); $changed = @(); $touched = @(); $now = @{}
foreach ($f in Get-GameFiles) {
    $rel = Get-Rel $f.FullName
    $now[$rel] = $true
    if (-not $old.ContainsKey($rel)) { $added += $rel; continue }
    $o = $old[$rel]
    if ($o.sha256) {
        if ($f.Length -ne [int64]$o.size -or
            (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ne $o.sha256) {
            $changed += $rel
        } elseif ($f.LastWriteTimeUtc.Ticks -ne [int64]$o.ticks) {
            $touched += $rel
        }
    } elseif ($f.Length -ne [int64]$o.size -or $f.LastWriteTimeUtc.Ticks -ne [int64]$o.ticks) {
        $changed += "$rel  (size/time; not hashed in baseline)"
    }
}
$removed = @($old.Keys | Where-Object { -not $now.ContainsKey($_) } | Sort-Object)

Write-Host "Baseline: $(Split-Path -Leaf $Manifest)  ($($old.Count) files)"
foreach ($pair in @(@('ADDED', $added), @('REMOVED', $removed), @('CHANGED', $changed), @('Same content, new timestamp', $touched))) {
    $items = @($pair[1])
    Write-Host "$($pair[0]): $($items.Count)"
    $items | Select-Object -First 200 | ForEach-Object { Write-Host "  $_" }
    if ($items.Count -gt 200) { Write-Host "  ... $($items.Count - 200) more" }
}
if ($added.Count -or $removed.Count -or $changed.Count) {
    Write-Host 'RESULT: CHANGES FOUND' -ForegroundColor Red
    exit 1
}
Write-Host 'RESULT: UNCHANGED' -ForegroundColor Green
exit 0
