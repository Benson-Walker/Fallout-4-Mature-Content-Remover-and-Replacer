<#
.SYNOPSIS
    Read-only inspection of Fallout 4 on Windows: version, store, DLC, Creations,
    existing mods, user data, mod managers, OS.

.DESCRIPTION
    Looks for the game in Steam, GOG, Epic, the Microsoft Store / Game Pass and the
    Bethesda registry key (or -GamePath). For every install it finds it reads the exe
    version, lists DLC and Creations plugins, anything that looks like an existing
    mod, the saves/INIs/plugins.txt, and the Steam update setting.

    It changes nothing. It writes two files: environment\inspection-<time>.json and .md.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\Inspect-Fallout4.ps1
.EXAMPLE
    .\Inspect-Fallout4.ps1 -GamePath 'D:\Games\Fallout 4' -Redact
#>
[CmdletBinding()]
param(
    [string]$GamePath,
    [switch]$NoHash,   # skip hashing Fallout4.exe
    [switch]$Redact    # replace your user name and profile path in the report
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Fo4Common.ps1"

function Get-OsInfo {
    $os = Get-CimInstance Win32_OperatingSystem
    $cv = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
    $gpus = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue |
              ForEach-Object { "$($_.Name) (driver $($_.DriverVersion))" })
    return [ordered]@{
        caption         = $os.Caption
        version         = $os.Version
        build           = $os.BuildNumber
        ubr             = Get-RegValue $cv 'UBR'
        display_version = Get-RegValue $cv 'DisplayVersion'
        architecture    = $os.OSArchitecture
        ram_gb          = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
        gpus            = $gpus
        powershell      = $PSVersionTable.PSVersion.ToString()
    }
}

function Get-TreeSize([string]$Path) {
    $sum = 0L; $n = 0
    foreach ($f in Get-ChildItem -LiteralPath $Path -Recurse -File -Force -ErrorAction SilentlyContinue) {
        $sum += $f.Length; $n++
    }
    return @($sum, $n)
}

function Inspect-Install($inst) {
    $g = $inst.GamePath
    $r = [ordered]@{ store = $inst.Store; source = $inst.Source; game_path = $g
                     exists = (Test-Path -LiteralPath $g) }
    if (-not $r.exists) { return $r }

    $exe = Join-Path $g 'Fallout4.exe'
    $r.exe_found = Test-Path -LiteralPath $exe
    if ($r.exe_found) {
        try {
            $item = Get-Item -LiteralPath $exe
            $vi = $item.VersionInfo
            $ver = '{0}.{1}.{2}.{3}' -f $vi.FileMajorPart, $vi.FileMinorPart, $vi.FileBuildPart, $vi.FilePrivatePart
            $hash = $null
            if (-not $NoHash) { $hash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() }
            $r.exe = [ordered]@{
                file_version    = $ver
                file_version_str = $vi.FileVersion
                product_version = $vi.ProductVersion
                generation      = Get-Generation $ver
                size            = $item.Length
                modified        = $item.LastWriteTime.ToString('s')
                sha256          = $hash
            }
        } catch {
            # Microsoft Store builds can refuse access to the exe.
            $r.exe = [ordered]@{ error = $_.Exception.Message }
        }
    }

    $ts = Get-TreeSize $g
    $r.folder_size = $ts[0]; $r.folder_size_h = Format-Size $ts[0]; $r.file_count = $ts[1]
    try {
        $drive = Get-PSDrive -Name ((Split-Path -Qualifier $g).TrimEnd(':')) -ErrorAction Stop
        $r.disk_free = $drive.Free; $r.disk_free_h = Format-Size $drive.Free
    } catch { }

    $rootFiles = @(Get-ChildItem -LiteralPath $g -File -Force -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object Name)
    $r.root_files = $rootFiles
    $r.root_mod_indicators = @($rootFiles | Where-Object { $n = $_; @($script:RootModPatterns | Where-Object { $n -match $_ }).Count -gt 0 })
    $ccc = Join-Path $g 'Fallout4.ccc'
    $r.fallout4_ccc = $null
    if (Test-Path -LiteralPath $ccc) { $r.fallout4_ccc = @(Get-Content -LiteralPath $ccc) }

    $data = Join-Path $g 'Data'
    if (Test-Path -LiteralPath $data) {
        $official = @(); $creations = @(); $unrec = @(); $archives = @(); $loose = @()
        foreach ($p in Get-ChildItem -LiteralPath $data -Force -ErrorAction SilentlyContinue | Sort-Object Name) {
            $low = $p.Name.ToLowerInvariant()
            if (-not $p.PSIsContainer -and $low -match '\.(esm|esp|esl)$') {
                $row = [ordered]@{ name = $p.Name; size = $p.Length; modified = $p.LastWriteTime.ToString('s') }
                if ($script:OfficialPlugins.Contains($low)) { $row.dlc = $script:OfficialPlugins[$low]; $official += $row }
                elseif ($low.StartsWith('cc')) { $creations += $row }
                else { $unrec += $row }
            } elseif (-not $p.PSIsContainer -and $low.EndsWith('.ba2')) {
                $archives += [ordered]@{ name = $p.Name; size = $p.Length }
            } elseif ($p.PSIsContainer) {
                $s = Get-TreeSize $p.FullName
                $loose += [ordered]@{ folder = $p.Name; files = $s[1]; size = $s[0] }
            }
        }
        $r.plugins = [ordered]@{ official = $official; creations = $creations; unrecognised = $unrec }
        $present = @($official | ForEach-Object { $_.name.ToLowerInvariant() })
        $dlc = [ordered]@{}
        foreach ($k in $script:OfficialPlugins.Keys) { $dlc[$script:OfficialPlugins[$k]] = ($present -contains $k) }
        $r.dlc = $dlc
        $r.archives = $archives
        $r.archive_count = $archives.Count
        $r.data_subfolders = $loose
    }

    if ($inst.SteamManifest) {
        $sm = $inst.SteamManifest
        $lu = $sm['LastUpdated']
        $luDate = $lu
        if ($lu -match '^\d+$') { $luDate = ([DateTimeOffset]::FromUnixTimeSeconds([int64]$lu)).LocalDateTime.ToString('s') }
        $au = $sm['AutoUpdateBehavior']
        $auText = 'unknown'
        if ($au -and $script:AutoUpdate.ContainsKey($au)) { $auText = $script:AutoUpdate[$au] }
        $r.steam = [ordered]@{
            buildid = $sm['buildid']; target_buildid = $sm['TargetBuildID']; last_updated = $luDate
            auto_update_behavior = $au; auto_update_meaning = "$auText (verify in Steam)"
            state_flags = $sm['StateFlags']; manifest = $inst.SteamManifestPath
        }
    }
    return $r
}

function Inspect-UserData {
    $u = Get-UserDataDirs
    $o = [ordered]@{ my_games = $u.MyGames; local_appdata = $u.LocalAppData; documents_in_onedrive = $u.DocsInOneDrive }
    if (Test-Path -LiteralPath $u.MyGames) {
        $inis = @(); $iniLines = @()
        foreach ($p in Get-ChildItem -LiteralPath $u.MyGames -Filter '*.ini' -File -ErrorAction SilentlyContinue) {
            $inis += [ordered]@{ name = $p.Name; size = $p.Length
                                 sha256 = (Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash.ToLowerInvariant() }
            foreach ($line in Get-Content -LiteralPath $p.FullName) {
                if ($line -match '^\s*(bInvalidateOlderFiles|sResourceDataDirsFinal|sLocalSavePath|sResourceIndexFileList|sResourceStartUpArchiveList|bEnableFileSelection)\s*=') {
                    $iniLines += "$($p.Name): $($line.Trim())"
                }
            }
        }
        $o.inis = $inis
        $o.ini_modding_settings = $iniLines
        $saves = Join-Path $u.MyGames 'Saves'
        if (Test-Path -LiteralPath $saves) {
            $fos = @(Get-ChildItem -LiteralPath $saves -Filter '*.fos' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime)
            $all = @(Get-ChildItem -LiteralPath $saves -File -Recurse -ErrorAction SilentlyContinue)
            $total = 0L; foreach ($f in $all) { $total += $f.Length }
            $newest = $null; $newestTime = $null
            if ($fos.Count -gt 0) { $newest = $fos[-1].Name; $newestTime = $fos[-1].LastWriteTime.ToString('s') }
            $o.saves = [ordered]@{ count = $fos.Count; total_size_h = (Format-Size $total)
                                   newest = $newest; newest_modified = $newestTime }
        }
    }
    if (Test-Path -LiteralPath $u.LocalAppData) {
        $pt = Join-Path $u.LocalAppData 'plugins.txt'
        $dl = Join-Path $u.LocalAppData 'DLCList.txt'
        if (Test-Path -LiteralPath $pt) { $o.plugins_txt = @(Get-Content -LiteralPath $pt) }
        if (Test-Path -LiteralPath $dl) { $o.dlclist_txt = @(Get-Content -LiteralPath $dl) }
    }
    return $o
}

function Get-ModManagers {
    $hits = [ordered]@{}
    $vortex = Join-Path $env:APPDATA 'Vortex'
    if (Test-Path -LiteralPath $vortex) { $hits['Vortex'] = $vortex }
    $mo2 = Join-Path $env:LOCALAPPDATA 'ModOrganizer'
    if (Test-Path -LiteralPath $mo2) {
        $hits['MO2 global instances'] = @(Get-ChildItem -LiteralPath $mo2 -Directory -ErrorAction SilentlyContinue | ForEach-Object Name) -join ', '
    }
    $nxm = Get-RegValue 'HKCU:\Software\Classes\nxm\shell\open\command' '(default)'
    if ($nxm) { $hits['nxm:// link handler'] = $nxm }
    return $hits
}

function ConvertTo-Report($rep) {
    $L = New-Object System.Collections.Generic.List[string]
    $L.Add("# Fallout 4 inspection - $($rep.generated)"); $L.Add('')
    $o = $rep.os
    $L.Add("- OS: $($o.caption) $($o.display_version) (build $($o.build).$($o.ubr), $($o.architecture))")
    $L.Add("- RAM: $($o.ram_gb) GB; GPU: $($o.gpus -join '; ')")
    $L.Add("- Steam roots: $(if ($rep.steam_roots) { $rep.steam_roots -join ', ' } else { 'none found' })")
    $L.Add("- Mod managers seen: $(if ($rep.mod_managers.Count) { ($rep.mod_managers.Keys | ForEach-Object { "$_ ($($rep.mod_managers[$_]))" }) -join '; ' } else { 'none' })")
    $L.Add("- Game running during inspection: $($rep.game_running)")
    $u = $rep.user_data
    if ($u.documents_in_onedrive) { $L.Add('- **Documents is inside OneDrive**: saves and INIs are cloud-synced. Keep the mod setup and its saves outside OneDrive.') }
    $L.Add('')
    if ($rep.installs.Count -eq 0) { $L.Add('**No Fallout 4 install found.** Re-run with -GamePath.') }
    $i = 0
    foreach ($r in $rep.installs) {
        $i++
        $L.Add("## Install ${i}: $($r.store)"); $L.Add('')
        $L.Add("- Path: ``$($r.game_path)``  (found via $($r.source))")
        if (-not $r.exists) { $L.Add('- **Folder missing**'); $L.Add(''); continue }
        if (-not $r.exe_found) { $L.Add('- **Fallout4.exe not found here**') }
        if ($r.exe) {
            if ($r.exe.error) { $L.Add("- Fallout4.exe could not be read: $($r.exe.error)") }
            else {
                $L.Add("- Fallout4.exe: **$($r.exe.file_version)** - $($r.exe.generation)")
                $L.Add("- Exe SHA-256: ``$($r.exe.sha256)``")
            }
        }
        $L.Add("- Folder: $($r.folder_size_h) in $($r.file_count) files; free on that drive: $($r.disk_free_h)")
        if ($r.steam) {
            $L.Add("- Steam build $($r.steam.buildid) (target $($r.steam.target_buildid)), updated $($r.steam.last_updated)")
            $L.Add("- Auto-update: $($r.steam.auto_update_meaning)")
        }
        $L.Add(''); $L.Add('### DLC'); $L.Add('')
        if ($r.dlc) { foreach ($k in $r.dlc.Keys) { $L.Add("- [$(if ($r.dlc[$k]) { 'x' } else { ' ' })] $k") } }
        $cc = @(); if ($r.plugins) { $cc = @($r.plugins.creations) }
        $L.Add(''); $L.Add("### Creations / CC plugins ($($cc.Count))"); $L.Add('')
        if ($cc.Count) { foreach ($p in $cc) { $L.Add("- $($p.name)") } } else { $L.Add('- none') }
        $cccCount = 'not present'
        if ($r.fallout4_ccc) { $cccCount = "$(@($r.fallout4_ccc | Where-Object { $_.Trim() }).Count) entries" }
        $L.Add(''); $L.Add("- Fallout4.ccc: $cccCount")
        $L.Add(''); $L.Add('### Possible existing mods'); $L.Add('')
        $warn = @()
        if ($r.plugins) { foreach ($p in $r.plugins.unrecognised) { $warn += "- Plugin not recognised as official: ``$($p.name)``" } }
        foreach ($n in $r.root_mod_indicators) { $warn += "- Root file that usually belongs to a mod/injector: ``$n``" }
        foreach ($d in $r.data_subfolders) { if ($d.folder -ne 'Video') { $warn += "- Loose folder in Data: ``$($d.folder)`` ($($d.files) files)" } }
        foreach ($line in $u.ini_modding_settings) { $warn += "- INI setting: ``$line``" }
        if ($warn.Count) { foreach ($w in $warn) { $L.Add($w) } } else { $L.Add('- none seen') }
        $L.Add('')
    }
    $L.Add('## User data'); $L.Add('')
    $L.Add("- My Games: ``$($u.my_games)``")
    if ($u.saves) { $L.Add("- Saves: $($u.saves.count) (.fos), $($u.saves.total_size_h), newest $($u.saves.newest) at $($u.saves.newest_modified)") }
    $L.Add("- INIs: $(if ($u.inis) { ($u.inis | ForEach-Object { $_.name }) -join ', ' } else { 'none' })")
    $L.Add("- plugins.txt: $(if ($u.plugins_txt) { $u.plugins_txt -join ' | ' } else { 'none' })")
    return ($L -join "`r`n") + "`r`n"
}

$installs = @(Find-Fallout4Installs $GamePath)
$rep = [ordered]@{
    generated    = (Get-Date).ToString('s')
    script       = 'Inspect-Fallout4.ps1'
    os           = Get-OsInfo
    steam_roots  = @(Get-SteamRoots)
    mod_managers = Get-ModManagers
    game_running = Test-GameRunning
    installs     = @($installs | ForEach-Object { Inspect-Install $_ })
    user_data    = Inspect-UserData
}

$json = $rep | ConvertTo-Json -Depth 8
$md = ConvertTo-Report $rep
if ($Redact) {
    foreach ($s in @($env:USERPROFILE, $env:USERNAME)) {
        if ($s) { $json = $json.Replace($s, '<redacted>').Replace(($s -replace '\\', '\\'), '<redacted>'); $md = $md.Replace($s, '<redacted>') }
    }
}
New-Item -ItemType Directory -Force -Path $script:EnvDir | Out-Null
$base = Join-Path $script:EnvDir "inspection-$(Get-Stamp)"
[IO.File]::WriteAllText("$base.json", $json, (New-Object Text.UTF8Encoding $false))
[IO.File]::WriteAllText("$base.md", $md, (New-Object Text.UTF8Encoding $false))
Write-Host $md
Write-Host "Written: $base.json and $base.md"
