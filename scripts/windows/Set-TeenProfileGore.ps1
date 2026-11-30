<#
.SYNOPSIS
    Turn off combat gore and screen blood in the Teen profile's INI (never the original).

.DESCRIPTION
    Sets, in the MO2 profile's fallout4.ini:
        [General]       bDisableAllGore=1        (no dismemberment / combat blood)
        [ScreenSplatter] bBloodSplatterEnabled=0  (no blood on the screen)
        [General]       fChancesToPlayAlternateIntro=0  (the stat videos never play at startup)
    Refuses to edit anything under Documents\My Games\Fallout4 (your original INIs).
    Backs the file up next to itself first (fallout4.ini.bak-<time>). Safe to run again.
    Use -Undo to put the settings back to the game's defaults.

.EXAMPLE
    .\Set-TeenProfileGore.ps1 -ProfilePath 'D:\Modding\MO2\profiles\Teen Conversion'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ProfilePath,
    [switch]$Undo
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Fo4Common.ps1"

if (Test-GameRunning) { throw 'Fallout 4 is running. Close it first.' }

$profileFull = (Resolve-Path -LiteralPath $ProfilePath).Path.TrimEnd('\')
$original = (Get-UserDataDirs).MyGames.TrimEnd('\')
if ($profileFull.StartsWith($original, [StringComparison]::OrdinalIgnoreCase)) {
    throw "That is the original INI folder ($original). This script only edits an MO2 profile."
}
if (-not (Test-Path -LiteralPath (Join-Path $profileFull 'modlist.txt'))) {
    throw "No modlist.txt in $profileFull - that doesn't look like an MO2 profile folder."
}
$ini = Join-Path $profileFull 'fallout4.ini'
if (-not (Test-Path -LiteralPath $ini)) {
    throw "No fallout4.ini in the profile. Turn on profile-specific INIs in MO2 first (it copies them in)."
}

if ($Undo) { $want = @{ 'General|bDisableAllGore' = '0'; 'ScreenSplatter|bBloodSplatterEnabled' = '1' } }
else       { $want = @{ 'General|bDisableAllGore' = '1'; 'ScreenSplatter|bBloodSplatterEnabled' = '0'; 'General|fChancesToPlayAlternateIntro' = '0' } }

$lines = New-Object System.Collections.Generic.List[string]
foreach ($l in [IO.File]::ReadAllLines($ini)) { $lines.Add($l) }

function Set-IniValue([string]$Section, [string]$Key, [string]$Value) {
    $start = -1; $end = $lines.Count
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $t = $lines[$i].Trim()
        if ($t -match '^\[(.+)\]$') {
            if ($start -ge 0) { $end = $i; break }
            if ($Matches[1] -ieq $Section) { $start = $i }
        }
    }
    if ($start -lt 0) {
        if ($lines.Count -gt 0 -and $lines[$lines.Count - 1].Trim() -ne '') { $lines.Add('') }
        $lines.Add("[$Section]"); $lines.Add("$Key=$Value")
        return "added [$Section] $Key=$Value"
    }
    for ($i = $start + 1; $i -lt $end; $i++) {
        if ($lines[$i] -match "^\s*$([regex]::Escape($Key))\s*=\s*(.*)$") {
            $old = $Matches[1].Trim()
            if ($old -eq $Value) { return "already [$Section] $Key=$Value" }
            $lines[$i] = "$Key=$Value"
            return "changed [$Section] $Key $old -> $Value"
        }
    }
    $lines.Insert($end, "$Key=$Value")
    return "added $Key=$Value to [$Section]"
}

function Remove-IniValue([string]$Section, [string]$Key) {
    $cur = ''
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $t = $lines[$i].Trim()
        if ($t -match '^\[(.+)\]$') { $cur = $Matches[1]; continue }
        if ($cur -ieq $Section -and $t -match "^$([regex]::Escape($Key))\s*=") {
            $lines.RemoveAt($i)
            return "removed [$Section] $Key (back to the game's default)"
        }
    }
    return "[$Section] $Key not set"
}

$backup = "$ini.bak-$(Get-Stamp)"
Copy-Item -LiteralPath $ini -Destination $backup
$results = @()
foreach ($k in $want.Keys) {
    $parts = $k.Split('|')
    $results += Set-IniValue $parts[0] $parts[1] $want[$k]
}
if ($Undo) { $results += Remove-IniValue 'General' 'fChancesToPlayAlternateIntro' }
[IO.File]::WriteAllLines($ini, $lines, (New-Object Text.UTF8Encoding $false))

Write-Host "Profile INI: $ini"
Write-Host "Backup:      $backup"
$results | ForEach-Object { Write-Host "  $_" }
