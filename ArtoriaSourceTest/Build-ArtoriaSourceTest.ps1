[CmdletBinding()]
param(
    [switch]$Deploy,
    [string]$GamePath
)

$ErrorActionPreference = 'Stop'
$python = Get-Command py -ErrorAction SilentlyContinue
if (-not $python) {
    throw 'Python launcher (py.exe) is required to build the Artoria test textures.'
}

$arguments = @('-3', (Join-Path $PSScriptRoot 'build_artoria_sheets.py'))

if ($Deploy) {
    if (-not $GamePath) {
        $candidates = [System.Collections.Generic.List[string]]::new()
        $running = Get-Process -Name StardewModdingAPI -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($running -and $running.Path) {
            $candidates.Add((Split-Path -Parent $running.Path))
        }
        $candidates.Add('C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley')
        $candidates.Add('C:\Program Files\Steam\steamapps\common\Stardew Valley')
        $GamePath = $candidates |
            Select-Object -Unique |
            Where-Object {
                (Test-Path -LiteralPath (Join-Path $_ 'StardewModdingAPI.exe')) -and
                (Test-Path -LiteralPath (Join-Path $_ 'Mods'))
            } |
            Select-Object -First 1
        if (-not $GamePath) {
            throw 'Could not find the SMAPI game folder. Pass -GamePath with the folder containing StardewModdingAPI.exe.'
        }
    }
    $arguments += @('--game-path', $GamePath)
}

& $python.Source @arguments
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
