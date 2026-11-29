<#
.SYNOPSIS
    Back up the Teen Patch, the other Teen mods and the Teen profile before a build session.

.DESCRIPTION
    Copies these MO2 folders (whichever exist) to backups\teen-mods-<time>\ and checks
    every copied file against its original (SHA-256, MANIFEST.sha256):
      mods\Teen Patch          (TeenPatch.esp)
      mods\Teen Voice Mutes
      mods\Teen Gore Blanks
      profiles\Teen Conversion (load order, profile INIs, saves)
    Nothing is overwritten or deleted. Run it before each FO4Edit / build session; to
    restore, copy a folder back from the backup (after backing up the current one).

.EXAMPLE
    .\Backup-TeenMods.ps1
#>
[CmdletBinding()]
param(
    [string]$MO2Path = 'C:\Modding\MO2',
    [string]$ProfileName = 'Teen Conversion'
)

$ErrorActionPreference = 'Stop'
$folders = @(
    (Join-Path $MO2Path 'mods\Teen Patch'),
    (Join-Path $MO2Path 'mods\Teen Voice Mutes'),
    (Join-Path $MO2Path 'mods\Teen Gore Blanks'),
    (Join-Path $MO2Path "profiles\$ProfileName")
) | Where-Object { Test-Path -LiteralPath $_ }

if (-not $folders) { throw "None of the Teen mod folders exist under $MO2Path yet." }
& "$PSScriptRoot\Backup-Fallout4UserData.ps1" -SkipUserData -Label 'teen-mods' -ExtraPath $folders
exit $LASTEXITCODE
