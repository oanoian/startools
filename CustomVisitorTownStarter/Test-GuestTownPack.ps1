[CmdletBinding()]
param(
    [Parameter()]
    [string]$PackPath,

    [switch]$RequireAssets
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($PackPath)) {
    $PackPath = Join-Path $scriptRoot 'generated\[CP] Guest Village'
}

$failures = New-Object System.Collections.Generic.List[string]
$warnings = New-Object System.Collections.Generic.List[string]

function Require-File {
    param([string]$Path, [string]$Label)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        $failures.Add("Missing ${Label}: $Path")
        return $false
    }
    return $true
}

if (-not (Test-Path -LiteralPath $PackPath -PathType Container)) {
    throw "Pack folder not found: $PackPath"
}

$manifestPath = Join-Path $PackPath 'manifest.json'
$contentPath = Join-Path $PackPath 'content.json'
$mapPlanPath = Join-Path $PackPath 'map-warp-plan.json'

if ((Require-File -Path $manifestPath -Label 'manifest.json') -and (Require-File -Path $contentPath -Label 'content.json') -and (Require-File -Path $mapPlanPath -Label 'map-warp-plan.json')) {
    try { $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json } catch { $failures.Add("manifest.json is invalid JSON: $($_.Exception.Message)") }
    try { $content = Get-Content -LiteralPath $contentPath -Raw | ConvertFrom-Json } catch { $failures.Add("content.json is invalid JSON: $($_.Exception.Message)") }
    try { $mapPlan = Get-Content -LiteralPath $mapPlanPath -Raw | ConvertFrom-Json } catch { $failures.Add("map-warp-plan.json is invalid JSON: $($_.Exception.Message)") }

    if ($null -ne $manifest -and [string]::IsNullOrWhiteSpace([string]$manifest.UniqueID)) {
        $failures.Add('manifest.json does not contain UniqueID.')
    }
    if ($null -ne $content -and [string]$content.Format -ne '2.9.0') {
        $failures.Add("content.json Format must be 2.9.0, got '$($content.Format)'.")
    }

    if ($null -ne $content) {
        $targets = @($content.Changes | ForEach-Object { $_.Target })
        if ($targets -notcontains 'Data/Locations') { $failures.Add('content.json is missing the Data/Locations patch.') }
        if ($targets -notcontains 'Data/Characters') { $failures.Add('content.json is missing the Data/Characters patch.') }
    }

    if ($null -ne $mapPlan) {
        $mapFiles = @($mapPlan.Village.OutputMap) + @($mapPlan.Homes | ForEach-Object { $_.OutputMap })
        if ($null -ne $mapPlan.ParentMapExtension) {
            $mapFiles += @($mapPlan.ParentMapExtension.OutputMap)
        }
        foreach ($relativeMap in $mapFiles) {
            $mapPath = Join-Path $PackPath $relativeMap
            if (-not (Test-Path -LiteralPath $mapPath -PathType Leaf)) {
                $message = "Map still needs a copied/edited TMX file: $relativeMap"
                if ($RequireAssets) { $failures.Add($message) } else { $warnings.Add($message) }
            }
        }
    }

    if ($null -ne $content) {
        foreach ($change in @($content.Changes | Where-Object { $_.Action -eq 'Load' -and $_.Target -like 'Characters/*' })) {
            $assetPath = Join-Path $PackPath $change.FromFile
            if (-not (Test-Path -LiteralPath $assetPath -PathType Leaf)) {
                $message = "Sprite still needs artwork: $($change.FromFile)"
                if ($RequireAssets) { $failures.Add($message) } else { $warnings.Add($message) }
            }
        }
        foreach ($change in @($content.Changes | Where-Object { $_.Action -eq 'Load' -and $_.Target -like 'Portraits/*' })) {
            $assetPath = Join-Path $PackPath $change.FromFile
            if (-not (Test-Path -LiteralPath $assetPath -PathType Leaf)) {
                $message = "Portrait still needs artwork: $($change.FromFile)"
                if ($RequireAssets) { $failures.Add($message) } else { $warnings.Add($message) }
            }
        }
    }
}

$gamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley'
$contentPatcherPath = Join-Path $gamePath 'Mods\ContentPatcher'
if (-not (Test-Path -LiteralPath $contentPatcherPath -PathType Container)) {
    $warnings.Add('Content Patcher is not installed in the Steam game Mods folder yet. The starter is still safe because it is not copied there.')
}

foreach ($warning in $warnings) {
    Write-Host "WARNING: $warning" -ForegroundColor Yellow
}
if ($failures.Count -gt 0) {
    foreach ($failure in $failures) {
        Write-Host "FAIL: $failure" -ForegroundColor Red
    }
    exit 1
}

Write-Host "PASS: structural validation succeeded for $PackPath" -ForegroundColor Green
if (-not $RequireAssets) {
    Write-Host 'The generated pack remains intentionally disabled until you supply maps and art, then set config.json EnableGuestVillage to true.'
}
