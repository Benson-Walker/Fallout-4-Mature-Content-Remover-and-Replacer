<#
.SYNOPSIS
    Convert game textures (.dds) to small PNGs for the image review (read-only on the game).

.DESCRIPTION
    Uses Microsoft's texconv.exe (DirectXTex, github.com/microsoft/DirectXTex/releases)
    to turn the chosen textures from an UNPACKED texture archive into PNGs of -Size
    pixels, keeping their folder layout under -Out. The contact sheets are then built
    from those PNGs by scripts/imagereview/contact_sheet.py.

    Choose the textures with -Match (a regex on the path) and/or -List (a file of
    texture paths, e.g. the diffuse textures of the gore materials). Normal/specular
    maps (_n, _s) are skipped unless -IncludeMaps.

    The PNGs can show mature material: they belong in spoilers\scans\, not for the player.

.EXAMPLE
    .\Export-ReviewImages.ps1 -TexturesRoot C:\Modding\work\textures -Match 'poster|magazine|billboard' -Out C:\Modding\work\review\posters -Texconv C:\Modding\Tools\texconv.exe
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$TexturesRoot,
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$Texconv,
    [string]$Match,
    [string]$List,
    [int]$Size = 256,
    [switch]$FullSize,   # keep the original size (for building, not reviewing)
    [switch]$IncludeMaps
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Texconv)) { throw "texconv.exe not found at $Texconv" }
if (-not $Match -and -not $List) { throw 'Give -Match and/or -List.' }
$root = (Resolve-Path -LiteralPath $TexturesRoot).Path.TrimEnd('\')
$outFull = [IO.Path]::GetFullPath($Out).TrimEnd('\')
if ($outFull.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) { throw '-Out must not be inside the unpacked textures.' }

$wanted = @{}
if ($List) {
    foreach ($line in Get-Content -LiteralPath $List) {
        $t = ($line -split '#')[0].Trim()
        if ($t) { $wanted[($t -replace '/', '\').TrimStart('\').ToLowerInvariant()] = $true }
    }
}

$files = Get-ChildItem -LiteralPath $root -Recurse -File -Filter '*.dds' | Where-Object {
    $rel = $_.FullName.Substring($root.Length + 1)
    $low = $rel.ToLowerInvariant()
    $isMap = $low -match '_(n|s|g|r|e|m|p|l)\.dds$'
    ($IncludeMaps -or -not $isMap) -and (
        ($Match -and $rel -match $Match) -or
        ($wanted.Count -and ($wanted.ContainsKey($low) -or $wanted.ContainsKey("textures\$low")))
    )
}

$ok = 0; $bad = 0
foreach ($f in $files) {
    $rel = $f.FullName.Substring($root.Length + 1)
    $dir = Join-Path $outFull (Split-Path -Parent $rel)
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $tcArgs = @('-nologo', '-y', '-ft', 'png', '-f', 'R8G8B8A8_UNORM')
    if (-not $FullSize) { $tcArgs += @('-w', $Size, '-h', $Size) }
    $tcArgs += @('-o', $dir, $f.FullName)
    & $Texconv @tcArgs | Out-Null
    if ($LASTEXITCODE -eq 0) { $ok++ } else { $bad++; Write-Warning "texconv failed: $rel" }
}
Write-Host "$ok textures converted, $bad failed -> $outFull"
