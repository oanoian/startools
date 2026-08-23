[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$MapPath,

    [Parameter(Mandatory)]
    [string[]]$Warp,

    [switch]$Append
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $MapPath -PathType Leaf)) {
    throw "TMX map not found: $MapPath"
}

foreach ($entry in $Warp) {
    $parts = @($entry -split '\s+' | Where-Object { $_ })
    if ($parts.Count -ne 5) {
        throw "Each warp must have five values: sourceX sourceY destinationLocation destinationX destinationY. Invalid value: '$entry'"
    }
    foreach ($index in @(0, 1, 3, 4)) {
        $number = 0
        if (-not [int]::TryParse($parts[$index], [ref]$number) -or $number -lt 0) {
            throw "Warp coordinate '$($parts[$index])' is not a non-negative integer in '$entry'."
        }
    }
}

[xml]$map = Get-Content -LiteralPath $MapPath -Raw
if ($null -eq $map.map) {
    throw "'$MapPath' is not a TMX map with a root <map> element."
}

$properties = $map.map.properties
if ($null -eq $properties) {
    $properties = $map.CreateElement('properties')
    $map.map.PrependChild($properties) | Out-Null
}

$warpProperty = @($properties.property | Where-Object { $_.name -eq 'Warp' }) | Select-Object -First 1
$newValue = $Warp -join ' '
if ($Append -and $null -ne $warpProperty -and -not [string]::IsNullOrWhiteSpace($warpProperty.value)) {
    $newValue = "$($warpProperty.value.Trim()) $newValue"
}

if ($null -eq $warpProperty) {
    $warpProperty = $map.CreateElement('property')
    $warpProperty.SetAttribute('name', 'Warp')
    $properties.AppendChild($warpProperty) | Out-Null
}
$warpProperty.SetAttribute('value', $newValue)

$settings = New-Object System.Xml.XmlWriterSettings
$settings.Indent = $true
$settings.Encoding = New-Object System.Text.UTF8Encoding($false)
$writer = [System.Xml.XmlWriter]::Create($MapPath, $settings)
try {
    $map.Save($writer)
}
finally {
    $writer.Dispose()
}

Write-Host "Updated Warp map property in $MapPath" -ForegroundColor Green
