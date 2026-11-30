<#
.SYNOPSIS
    Pre-launch check: the ONLY way to start the Teen Conversion. Fails closed.

.DESCRIPTION
    Default (no switch): CHECK ONLY. Never starts anything.
    -Record : after the offline audit, record the exact audited state
              (environment\audited-state.json): every file of every enabled MO2 mod
              (size + SHA-256; size + date for big archives), MO2's overwrite folder,
              the profile's load order and settings files, the game exe and plugins,
              which add-ons must be absent, Steam's update setting.
    -Launch : check, and ONLY if everything passes AND the first-launch approval file
              exists (decisions\first-launch-approved.txt, written by the player after
              Final gate B), back up the profile's saves (backups\saves-<time>, checked
              file by file; nothing is ever deleted), then start Fallout 4 through MO2.

    Blocks when:
      - Fallout 4 is already running
      - MO2's selected profile isn't the Teen profile, or profile saves/INIs are off
      - the profile INI doesn't have gore off and screen blood off (or another INI undoes it)
      - TeenPatch.esp isn't active
      - an add-on that must be absent (v1: Automatron, Far Harbor, Nuka-World) is present
      - Steam isn't set to "only update when I launch it"
      - ANYTHING differs from the recorded audited state (added, removed or changed file,
        game version, load order, settings)

.EXAMPLE
    .\Start-TeenFallout4.ps1                     # check only
.EXAMPLE
    .\Start-TeenFallout4.ps1 -Launch             # check, then play (after approval)
#>
[CmdletBinding()]
param(
    [switch]$Record,
    [switch]$Launch,
    [string]$MO2Path = 'C:\Modding\MO2',
    [string]$ProfileName = 'Teen Conversion',
    [string]$ExecutableTitle = 'Fallout 4',
    [string[]]$AbsentPlugins = @('DLCRobot.esm', 'DLCCoast.esm', 'DLCNukaWorld.esm', 'DLCUltraHighResolution.esm'),
    [string]$GamePath
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Fo4Common.ps1"

$StateFile    = Join-Path $script:EnvDir 'audited-state.json'
$ApprovalFile = Join-Path $script:ProjectRoot 'decisions\first-launch-approved.txt'
$SmallFile    = 4MB      # files up to this size are hashed; bigger ones: size + date
$problems = New-Object System.Collections.Generic.List[string]

function Fail([string]$msg) { $problems.Add($msg) }

function Hash([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }

function Read-IniValue([string]$path, [string]$section, [string]$key) {
    if (-not (Test-Path -LiteralPath $path)) { return $null }
    $cur = ''
    $val = $null
    foreach ($line in [IO.File]::ReadAllLines($path)) {
        $t = $line.Trim()
        if ($t -match '^\[(.+)\]$') { $cur = $Matches[1]; continue }
        if ($cur -ieq $section -and $t -match "^$([regex]::Escape($key))\s*=\s*(.*)$") { $val = $Matches[1].Trim() }
    }
    return $val
}

function Get-EnabledMods([string]$modlist) {
    $names = @()
    foreach ($line in [IO.File]::ReadAllLines($modlist)) {
        if ($line.StartsWith('+')) { $names += $line.Substring(1) }
    }
    return $names
}

function Add-FolderState($state, [string]$prefix, [string]$folder) {
    if (-not (Test-Path -LiteralPath $folder)) { return }
    $root = (Resolve-Path -LiteralPath $folder).Path.TrimEnd('\')
    foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File -Force | Sort-Object FullName) {
        $rel = $f.FullName.Substring($root.Length + 1)
        if ($f.Name -ieq 'meta.ini') { continue }          # MO2's own notes about the mod
        if ($f.Length -le $SmallFile) { $v = "$($f.Length)|$(Hash $f.FullName)" }
        else { $v = "$($f.Length)|t$($f.LastWriteTimeUtc.Ticks)" }
        $state["$prefix$rel"] = $v
    }
}

function Get-CurrentState {
    $state = [ordered]@{}
    $game = Select-SingleInstall $GamePath
    $exe = Join-Path $game 'Fallout4.exe'
    $vi = (Get-Item -LiteralPath $exe).VersionInfo
    $state['game:exe.version'] = '{0}.{1}.{2}.{3}' -f $vi.FileMajorPart, $vi.FileMinorPart, $vi.FileBuildPart, $vi.FilePrivatePart
    $state['game:exe.sha256'] = Hash $exe
    foreach ($p in Get-ChildItem -LiteralPath (Join-Path $game 'Data') -File | Where-Object { $_.Extension -match '^\.(esm|esp|esl)$' } | Sort-Object Name) {
        $state["game:plugin:$($p.Name)"] = "$($p.Length)|$(Hash $p.FullName)"
    }
    $inst = @(Find-Fallout4Installs | Where-Object { $_.GamePath -ieq $game -and $_.SteamManifest })
    if ($inst.Count -gt 0) { $state['steam:AutoUpdateBehavior'] = [string]$inst[0].SteamManifest['AutoUpdateBehavior'] }

    $prof = Join-Path $MO2Path "profiles\$ProfileName"
    foreach ($n in 'modlist.txt', 'plugins.txt', 'loadorder.txt', 'settings.ini', 'fallout4.ini', 'fallout4prefs.ini', 'fallout4custom.ini') {
        $p = Join-Path $prof $n
        if (Test-Path -LiteralPath $p) { $state["profile:$n"] = Hash $p }
    }
    $modlist = Join-Path $prof 'modlist.txt'
    if (Test-Path -LiteralPath $modlist) {
        foreach ($m in Get-EnabledMods $modlist) { Add-FolderState $state "mod:${m}:" (Join-Path $MO2Path "mods\$m") }
    }
    Add-FolderState $state 'overwrite:' (Join-Path $MO2Path 'overwrite')
    return $state
}

function Test-Semantics {
    if (Test-GameRunning) { Fail 'Fallout 4 is already running.' }
    $moIni = Join-Path $MO2Path 'ModOrganizer.ini'
    if (-not (Test-Path -LiteralPath $moIni)) { Fail "MO2 not found at $MO2Path"; return }
    $sel = Read-IniValue $moIni 'General' 'selected_profile'
    if ($sel) { $sel = $sel -replace '^@ByteArray\((.*)\)$', '$1' }
    if ($sel -ne $ProfileName) { Fail "MO2's selected profile is '$sel', not '$ProfileName'." }

    $prof = Join-Path $MO2Path "profiles\$ProfileName"
    $set = Join-Path $prof 'settings.ini'
    foreach ($k in 'LocalSaves', 'LocalSettings') {
        if ((Read-IniValue $set 'General' $k) -ne 'true') { Fail "Profile setting $k is not on (profile-specific saves/INIs)." }
    }
    $ini = Join-Path $prof 'fallout4.ini'
    if ((Read-IniValue $ini 'General' 'bDisableAllGore') -ne '1') { Fail 'Gore is not switched off in the profile INI (bDisableAllGore=1).' }
    if ((Read-IniValue $ini 'ScreenSplatter' 'bBloodSplatterEnabled') -ne '0') { Fail 'Screen blood is not switched off in the profile INI.' }
    $alt = Read-IniValue $ini 'General' 'fChancesToPlayAlternateIntro'
    if ($alt -eq $null -or [double]$alt -ne 0) { Fail 'The stat videos can still play at startup (fChancesToPlayAlternateIntro must be 0).' }
    foreach ($other in 'fallout4custom.ini', 'fallout4prefs.ini') {
        $p = Join-Path $prof $other
        $g = Read-IniValue $p 'General' 'bDisableAllGore'
        $b = Read-IniValue $p 'ScreenSplatter' 'bBloodSplatterEnabled'
        if ($g -ne $null -and $g -ne '1') { Fail "$other turns gore back on." }
        if ($b -ne $null -and $b -ne '0') { Fail "$other turns screen blood back on." }
    }
    $plugins = Join-Path $prof 'plugins.txt'
    if (-not (Test-Path -LiteralPath $plugins) -or -not (Select-String -LiteralPath $plugins -SimpleMatch '*TeenPatch.esp' -Quiet)) {
        Fail 'TeenPatch.esp is not active in the profile.'
    }
    $game = Select-SingleInstall $GamePath
    foreach ($a in $AbsentPlugins) {
        if (Test-Path -LiteralPath (Join-Path $game "Data\$a")) { Fail "$a is installed, but this version must not have it." }
    }
    $inst = @(Find-Fallout4Installs | Where-Object { $_.GamePath -ieq $game -and $_.SteamManifest })
    if ($inst.Count -gt 0 -and [string]$inst[0].SteamManifest['AutoUpdateBehavior'] -ne '1') {
        Fail 'Steam is not set to "Only update this game when I launch it".'
    }
}

# ---------------- main ----------------

if ($Record) {
    Test-Semantics
    if ($problems.Count) {
        Write-Host 'NOT recorded - fix these first:' -ForegroundColor Red
        $problems | ForEach-Object { Write-Host "  - $_" }
        exit 1
    }
    $state = Get-CurrentState
    New-Item -ItemType Directory -Force -Path $script:EnvDir | Out-Null
    if (Test-Path -LiteralPath $StateFile) {
        Copy-Item -LiteralPath $StateFile -Destination "$StateFile.$(Get-Stamp).bak"
    }
    $state['recorded'] = (Get-Date).ToString('s')
    [IO.File]::WriteAllText($StateFile, ($state | ConvertTo-Json -Depth 3), (New-Object Text.UTF8Encoding $false))
    Write-Host "Audited state recorded: $($state.Count) entries -> $StateFile" -ForegroundColor Green
    exit 0
}

Test-Semantics
if (-not (Test-Path -LiteralPath $StateFile)) {
    Fail 'No audited state recorded yet (run -Record after the offline audit).'
} else {
    $saved = @{}
    (Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $saved[$_.Name] = [string]$_.Value }
    $now = Get-CurrentState
    foreach ($k in $now.Keys) {
        if (-not $saved.ContainsKey($k)) { Fail "New since the audit: $k" }
        elseif ($saved[$k] -ne [string]$now[$k]) { Fail "Changed since the audit: $k" }
    }
    foreach ($k in $saved.Keys) {
        if ($k -ne 'recorded' -and -not $now.Contains($k)) { Fail "Missing since the audit: $k" }
    }
}

$log = Join-Path $script:EnvDir "prelaunch-$(Get-Stamp).txt"
if ($problems.Count) {
    Write-Host ''
    Write-Host '  BLOCKED - do not play. Nothing was started.' -ForegroundColor Red
    $problems | Select-Object -First 50 | ForEach-Object { Write-Host "  - $_" }
    if ($problems.Count -gt 50) { Write-Host "  ... $($problems.Count - 50) more (see the log)" }
    [IO.File]::WriteAllLines($log, [string[]]@('BLOCKED') + $problems.ToArray())
    exit 1
}

Write-Host ''
Write-Host '  ALL CHECKS PASSED - this is the audited Teen Conversion.' -ForegroundColor Green
[IO.File]::WriteAllLines($log, [string[]]@('PASSED'))

if ($Launch) {
    if (-not (Test-Path -LiteralPath $ApprovalFile) -or -not (Select-String -LiteralPath $ApprovalFile -Pattern '^approved' -Quiet)) {
        Write-Host '  Not starting: no first-launch approval yet (decisions\first-launch-approved.txt).' -ForegroundColor Yellow
        exit 2
    }
    $saves = Join-Path $MO2Path "profiles\$ProfileName\saves"
    if (Test-Path -LiteralPath $saves) {
        $dest = Join-Path $script:BackupDir "saves-$(Get-Stamp)"
        Copy-Item -LiteralPath $saves -Destination $dest -Recurse
        $all = @(Get-ChildItem -LiteralPath $saves -Recurse -File)
        $bad = 0
        foreach ($f in $all) {
            $c = Join-Path $dest $f.FullName.Substring($saves.Length + 1)
            if (-not (Test-Path -LiteralPath $c) -or (Hash $c) -ne (Hash $f.FullName)) { $bad++ }
        }
        if ($bad) {
            Write-Host "  Not starting: the save backup didn't verify ($bad files). Your saves are untouched." -ForegroundColor Red
            exit 3
        }
        Write-Host "  Saves backed up: $($all.Count) files -> $dest"
        $total = 0L
        foreach ($d in Get-ChildItem -LiteralPath $script:BackupDir -Directory -Filter 'saves-*') {
            foreach ($f in Get-ChildItem -LiteralPath $d.FullName -Recurse -File) { $total += $f.Length }
        }
        if ($total -gt 5GB) {
            Write-Host "  Note: save backups now take $(Format-Size $total). Old ones can be moved elsewhere." -ForegroundColor Yellow
        }
    }
    Write-Host "  Starting Fallout 4 through MO2 ($ProfileName)..."
    Start-Process -FilePath (Join-Path $MO2Path 'ModOrganizer.exe') -ArgumentList @('-p', "`"$ProfileName`"", "`"moshortcut://:$ExecutableTitle`"")
} else {
    Write-Host '  Check only - nothing started.'
}
exit 0
