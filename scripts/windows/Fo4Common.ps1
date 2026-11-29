# Shared helpers for the Windows scripts. Dot-source it: . "$PSScriptRoot\Fo4Common.ps1"
# Everything here only READS the registry, the game folder and the user folders.
# Written for Windows PowerShell 5.1 (the one built into Windows). Keep this file ASCII.

$script:Fo4AppId      = '377160'
$script:ProjectRoot   = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$script:EnvDir        = Join-Path $script:ProjectRoot 'environment'
$script:BackupDir     = Join-Path $script:ProjectRoot 'backups'

$script:OfficialPlugins = [ordered]@{
    'fallout4.esm'               = 'Base game'
    'dlcrobot.esm'               = 'Automatron'
    'dlcworkshop01.esm'          = 'Wasteland Workshop'
    'dlccoast.esm'               = 'Far Harbor'
    'dlcworkshop02.esm'          = 'Contraptions Workshop'
    'dlcworkshop03.esm'          = 'Vault-Tec Workshop'
    'dlcnukaworld.esm'           = 'Nuka-World'
    'dlcultrahighresolution.esm' = 'High Resolution Texture Pack'
}

# Root files that usually mean a script extender, ENB, ReShade or another injector.
$script:RootModPatterns = @('^f4se_', '^enb', '^reshade', '^d3d11\.dll$', '^dxgi\.dll$',
                            '^d3d9\.dll$', '^dinput8\.dll$', '^opengl32\.dll$')

$script:AutoUpdate = @{
    '0' = 'Always keep this game updated'
    '1' = 'Only update this game when I launch it'
    '2' = 'High priority'
}

function Get-RegValue([string]$Path, [string]$Name) {
    try { return (Get-ItemProperty -LiteralPath $Path -Name $Name -ErrorAction Stop).$Name }
    catch { return $null }
}

function Get-Stamp { (Get-Date).ToString('yyyyMMdd-HHmmss') }

function Format-Size([double]$n) {
    foreach ($u in 'B', 'KB', 'MB', 'GB', 'TB') {
        if ($n -lt 1024 -or $u -eq 'TB') {
            if ($u -eq 'B') { return "$n B" }
            return ('{0:N1} {1}' -f $n, $u)
        }
        $n = $n / 1024
    }
}

function Read-Acf([string]$Path) {
    # Flat key -> value of a Steam .acf (first occurrence of each key wins).
    $h = @{}
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*"([^"]+)"\s+"([^"]*)"') {
            if (-not $h.ContainsKey($Matches[1])) { $h[$Matches[1]] = $Matches[2] }
        }
    }
    return $h
}

function Get-SteamRoots {
    $roots = New-Object System.Collections.Generic.List[string]
    $vals = @()
    $vals += Get-RegValue 'HKCU:\Software\Valve\Steam' 'SteamPath'
    $vals += Get-RegValue 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' 'InstallPath'
    $vals += Get-RegValue 'HKLM:\SOFTWARE\Valve\Steam' 'InstallPath'
    foreach ($v in $vals) {
        if ($v) {
            $full = [IO.Path]::GetFullPath(($v -replace '/', '\'))
            if ((Test-Path -LiteralPath (Join-Path $full 'steamapps')) -and -not ($roots -contains $full)) {
                $roots.Add($full)
            }
        }
    }
    return $roots.ToArray()
}

function Get-SteamLibraries([string]$Root) {
    $libs = New-Object System.Collections.Generic.List[string]
    $libs.Add($Root)
    foreach ($vdf in @((Join-Path $Root 'steamapps\libraryfolders.vdf'), (Join-Path $Root 'config\libraryfolders.vdf'))) {
        if (Test-Path -LiteralPath $vdf) {
            $text = Get-Content -LiteralPath $vdf -Raw
            foreach ($m in [regex]::Matches($text, '"path"\s+"([^"]*)"')) {
                $p = $m.Groups[1].Value -replace '\\\\', '\'
                if ((Test-Path -LiteralPath $p) -and -not ($libs -contains $p)) { $libs.Add($p) }
            }
        }
    }
    return $libs.ToArray()
}

function Find-Fallout4Installs([string]$GamePath) {
    # Every Fallout 4 install we can see, from every store we know how to look in.
    $found = New-Object System.Collections.Generic.List[object]

    foreach ($root in Get-SteamRoots) {
        foreach ($lib in Get-SteamLibraries $root) {
            $acf = Join-Path $lib "steamapps\appmanifest_$($script:Fo4AppId).acf"
            if (Test-Path -LiteralPath $acf) {
                $info = Read-Acf $acf
                $dir = 'Fallout 4'
                if ($info.ContainsKey('installdir')) { $dir = $info['installdir'] }
                $found.Add([pscustomobject]@{
                    Store = 'Steam'; GamePath = (Join-Path $lib "steamapps\common\$dir")
                    Source = "Steam library $lib"; SteamManifest = $info; SteamManifestPath = $acf })
            }
        }
    }

    $beth = Get-RegValue 'HKLM:\SOFTWARE\WOW6432Node\Bethesda Softworks\Fallout4' 'Installed Path'
    if ($beth) {
        $found.Add([pscustomobject]@{ Store = 'Unknown (Bethesda registry key)'; GamePath = $beth.TrimEnd('\')
            Source = 'HKLM Bethesda Softworks\Fallout4'; SteamManifest = $null; SteamManifestPath = $null })
    }

    if (Test-Path 'HKLM:\SOFTWARE\WOW6432Node\GOG.com\Games') {
        foreach ($k in Get-ChildItem 'HKLM:\SOFTWARE\WOW6432Node\GOG.com\Games' -ErrorAction SilentlyContinue) {
            $name = Get-RegValue $k.PSPath 'gameName'
            $path = Get-RegValue $k.PSPath 'path'
            if ($name -like 'Fallout 4*' -and $path) {
                $found.Add([pscustomobject]@{ Store = 'GOG'; GamePath = $path.TrimEnd('\')
                    Source = "GOG registry ($name)"; SteamManifest = $null; SteamManifestPath = $null })
            }
        }
    }

    $epic = Join-Path $env:ProgramData 'Epic\EpicGamesLauncher\Data\Manifests'
    if (Test-Path -LiteralPath $epic) {
        foreach ($item in Get-ChildItem -LiteralPath $epic -Filter '*.item' -ErrorAction SilentlyContinue) {
            try {
                $j = Get-Content -LiteralPath $item.FullName -Raw | ConvertFrom-Json
                if ($j.DisplayName -like 'Fallout 4*') {
                    $found.Add([pscustomobject]@{ Store = 'Epic'; GamePath = $j.InstallLocation
                        Source = "Epic manifest $($item.Name)"; SteamManifest = $null; SteamManifestPath = $null })
                }
            } catch { }
        }
    }

    try {
        foreach ($pkg in Get-AppxPackage -Name '*Fallout4*' -ErrorAction SilentlyContinue) {
            $found.Add([pscustomobject]@{ Store = 'Microsoft Store / Game Pass'; GamePath = $pkg.InstallLocation
                Source = "Appx package $($pkg.Name) $($pkg.Version)"; SteamManifest = $null; SteamManifestPath = $null })
        }
    } catch { }
    foreach ($d in Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue) {
        $xg = Join-Path $d.Root 'XboxGames\Fallout 4\Content'
        if (Test-Path -LiteralPath $xg) {
            $found.Add([pscustomobject]@{ Store = 'Microsoft Store / Game Pass'; GamePath = $xg
                Source = 'XboxGames folder'; SteamManifest = $null; SteamManifestPath = $null })
        }
    }

    if ($GamePath) {
        $found.Add([pscustomobject]@{ Store = 'Manual (-GamePath)'; GamePath = $GamePath.TrimEnd('\')
            Source = 'command line'; SteamManifest = $null; SteamManifestPath = $null })
    }

    # De-duplicate by path; keep the first (most specific) store label.
    $seen = @{}
    $out = New-Object System.Collections.Generic.List[object]
    foreach ($f in $found) {
        if (-not $f.GamePath) { continue }
        $key = $f.GamePath.ToLowerInvariant()
        if (-not $seen.ContainsKey($key)) { $seen[$key] = $true; $out.Add($f) }
    }
    return $out.ToArray()
}

function Get-Generation([string]$Version) {
    try { $v = [version]$Version } catch { return 'Unknown: check' }
    if ($v.Major -eq 1 -and $v.Minor -eq 10 -and $v.Build -eq 163) { return 'Old-Gen (1.10.163)' }
    if ($v.Major -eq 1 -and $v.Minor -eq 10 -and $v.Build -ge 980) { return 'Next-Gen (1.10.98x)' }
    if ($v.Major -eq 1 -and $v.Minor -ge 11) { return 'Anniversary-era (1.11.x)' }
    if ($v -lt [version]'1.10.163.0') { return 'Older than final Old-Gen: update or downgrade decision needed' }
    return 'Unknown: check'
}

function Get-UserDataDirs {
    $docs = [Environment]::GetFolderPath('MyDocuments')
    return [pscustomobject]@{
        MyGames      = Join-Path $docs 'My Games\Fallout4'
        LocalAppData = Join-Path $env:LOCALAPPDATA 'Fallout4'
        DocsInOneDrive = ($docs -match 'OneDrive')
    }
}

function Test-GameRunning {
    return [bool](Get-Process -Name 'Fallout4' -ErrorAction SilentlyContinue)
}

function Select-SingleInstall([string]$GamePath) {
    if ($GamePath) { return (Resolve-Path -LiteralPath $GamePath).Path }
    $all = @(Find-Fallout4Installs | Where-Object { Test-Path -LiteralPath (Join-Path $_.GamePath 'Fallout4.exe') })
    if ($all.Count -ne 1) { throw "Found $($all.Count) Fallout 4 installs; pass -GamePath." }
    return $all[0].GamePath
}
