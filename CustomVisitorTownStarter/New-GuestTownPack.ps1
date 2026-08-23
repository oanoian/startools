[CmdletBinding()]
param(
    [Parameter()]
    [string]$ConfigPath,

    [Parameter()]
    [string]$OutputRoot,

    [Parameter()]
    [string]$UnpackedMapsPath,

    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
    $ConfigPath = Join-Path $scriptRoot 'guest-town.config.json'
}
if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
    $OutputRoot = Join-Path $scriptRoot 'generated'
}

function Write-Utf8File {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][string]$Content
    )

    $directory = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $directory)) {
        New-Item -ItemType Directory -Path $directory -Force | Out-Null
    }

    Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
}

function Get-SafeSlug {
    param([Parameter(Mandatory)][string]$Value)

    $slug = $Value -replace '[^A-Za-z0-9_]', ''
    if ([string]::IsNullOrWhiteSpace($slug)) {
        throw "'$Value' cannot be converted to a usable file and NPC ID. Set an explicit Slug made of letters, numbers, and underscores."
    }
    return $slug
}

function Get-Point {
    param(
        [Parameter(Mandatory)]$Value,
        [Parameter(Mandatory)][string]$Label
    )

    if ($null -eq $Value -or $null -eq $Value.X -or $null -eq $Value.Y) {
        throw "$Label needs integer X and Y values."
    }

    $x = 0
    $y = 0
    if (-not [int]::TryParse([string]$Value.X, [ref]$x) -or -not [int]::TryParse([string]$Value.Y, [ref]$y) -or $x -lt 0 -or $y -lt 0) {
        throw "$Label needs non-negative integer X and Y values."
    }

    return [ordered]@{ X = $x; Y = $y }
}

function Get-LocationId {
    param(
        [Parameter(Mandatory)][string]$Suffix
    )

    return "{{ModId}}_$Suffix"
}

if (-not (Test-Path -LiteralPath $ConfigPath -PathType Leaf)) {
    throw "Config file not found: $ConfigPath"
}

$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
foreach ($required in @('PackName', 'Author', 'UniqueId', 'Version', 'Description', 'ParentLocation', 'ParentEntranceTile', 'Village', 'Characters')) {
    $requiredValue = $config.$required
    if ($null -eq $requiredValue -or ($requiredValue -is [string] -and [string]::IsNullOrWhiteSpace($requiredValue))) {
        throw "guest-town.config.json is missing '$required'."
    }
}

if ($config.UniqueId -notmatch '^[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)+$') {
    throw "UniqueId '$($config.UniqueId)' must be in the normal Author.ModName form (letters/numbers separated by dots)."
}

$parentEntrance = Get-Point -Value $config.ParentEntranceTile -Label 'ParentEntranceTile'
$villageSlug = Get-SafeSlug -Value ([string]$config.Village.Slug)
$villageArrival = Get-Point -Value $config.Village.DefaultArrivalTile -Label 'Village.DefaultArrivalTile'
$villageReturn = Get-Point -Value $config.Village.ReturnTile -Label 'Village.ReturnTile'

$parentMapExtension = $null
if ($null -ne $config.ParentMapExtension) {
    $extensionSlug = Get-SafeSlug -Value ([string]$config.ParentMapExtension.Slug)
    $extensionBaseMap = if ([string]::IsNullOrWhiteSpace([string]$config.ParentMapExtension.BaseMap)) { [string]$config.ParentLocation } else { [string]$config.ParentMapExtension.BaseMap }
    $extensionArea = $config.ParentMapExtension.ToArea
    if ($null -eq $extensionArea) {
        throw 'ParentMapExtension.ToArea is required when ParentMapExtension is configured.'
    }
    $extensionX = 0
    $extensionY = 0
    $extensionWidth = 0
    $extensionHeight = 0
    if (-not [int]::TryParse([string]$extensionArea.X, [ref]$extensionX) -or -not [int]::TryParse([string]$extensionArea.Y, [ref]$extensionY) -or -not [int]::TryParse([string]$extensionArea.Width, [ref]$extensionWidth) -or -not [int]::TryParse([string]$extensionArea.Height, [ref]$extensionHeight) -or $extensionX -lt 0 -or $extensionY -lt 0 -or $extensionWidth -lt 1 -or $extensionHeight -lt 1) {
        throw 'ParentMapExtension.ToArea needs non-negative X/Y and positive Width/Height values.'
    }
    $parentMapExtension = [pscustomobject]@{
        Slug = $extensionSlug
        BaseMap = $extensionBaseMap
        ToArea = [ordered]@{ X = $extensionX; Y = $extensionY; Width = $extensionWidth; Height = $extensionHeight }
    }
}

$characters = @($config.Characters)
if ($characters.Count -eq 0) {
    throw 'Add at least one character to Characters.'
}

$seenSlugs = @{}
$characterModels = @()
foreach ($character in $characters) {
    if ([string]::IsNullOrWhiteSpace([string]$character.Name)) {
        throw 'Every character needs a Name.'
    }

    $slugInput = if ([string]::IsNullOrWhiteSpace([string]$character.Slug)) { [string]$character.Name } else { [string]$character.Slug }
    $slug = Get-SafeSlug -Value $slugInput
    $key = $slug.ToLowerInvariant()
    if ($seenSlugs.ContainsKey($key)) {
        throw "Character slug '$slug' is duplicated."
    }
    $seenSlugs[$key] = $true

    $gender = if ([string]::IsNullOrWhiteSpace([string]$character.Gender)) { 'Undefined' } else { [string]$character.Gender }
    if ($gender -notin @('Female', 'Male', 'Undefined')) {
        throw "Character '$($character.Name)' has invalid Gender '$gender'. Use Female, Male, or Undefined."
    }

    $age = if ([string]::IsNullOrWhiteSpace([string]$character.Age)) { 'Adult' } else { [string]$character.Age }
    if ($age -notin @('Child', 'Teen', 'Adult')) {
        throw "Character '$($character.Name)' has invalid Age '$age'. Use Child, Teen, or Adult."
    }

    $birthSeason = if ([string]::IsNullOrWhiteSpace([string]$character.BirthSeason)) { 'spring' } else { [string]$character.BirthSeason }
    if ($birthSeason -notin @('spring', 'summer', 'fall', 'winter')) {
        throw "Character '$($character.Name)' has invalid BirthSeason '$birthSeason'."
    }

    $birthDay = 0
    if (-not [int]::TryParse([string]$character.BirthDay, [ref]$birthDay) -or $birthDay -lt 1 -or $birthDay -gt 28) {
        throw "Character '$($character.Name)' needs BirthDay between 1 and 28."
    }

    $homeTile = Get-Point -Value $character.HomeTile -Label "Characters[$slug].HomeTile"
    $homeReturn = Get-Point -Value $character.HomeReturnTile -Label "Characters[$slug].HomeReturnTile"
    $villageDoor = Get-Point -Value $character.VillageDoorTile -Label "Characters[$slug].VillageDoorTile"
    $homeBaseMap = if ([string]::IsNullOrWhiteSpace([string]$character.HomeBaseMap)) { 'HaleyHouse' } else { [string]$character.HomeBaseMap }
    $homeDisplayName = if ([string]::IsNullOrWhiteSpace([string]$character.HomeDisplayName)) { "$($character.Name)'s Residence" } else { [string]$character.HomeDisplayName }

    $characterModels += [pscustomobject]@{
        Name = [string]$character.Name
        Slug = $slug
        Gender = $gender
        Age = $age
        BirthSeason = $birthSeason
        BirthDay = $birthDay
        HomeTile = $homeTile
        HomeReturnTile = $homeReturn
        VillageDoorTile = $villageDoor
        HomeBaseMap = $homeBaseMap
        HomeDisplayName = $homeDisplayName
        Romanceable = [bool]$character.Romanceable
    }
}

$packDirectoryName = "[CP] $($config.PackName)"
$outputRootFull = [System.IO.Path]::GetFullPath($OutputRoot)
$packPath = [System.IO.Path]::GetFullPath((Join-Path $outputRootFull $packDirectoryName))
$outputRootPrefix = $outputRootFull.TrimEnd([System.IO.Path]::DirectorySeparatorChar, [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
if (-not $packPath.StartsWith($outputRootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to generate outside OutputRoot. OutputRoot='$outputRootFull', target='$packPath'."
}
if (Test-Path -LiteralPath $packPath) {
    if (-not $Force) {
        throw "Output already exists: $packPath. Re-run with -Force after reviewing it, or choose a different -OutputRoot."
    }
    Remove-Item -LiteralPath $packPath -Recurse -Force
}

foreach ($directory in @(
    $packPath,
    (Join-Path $packPath 'assets'),
    (Join-Path $packPath 'assets\characters'),
    (Join-Path $packPath 'assets\portraits'),
    (Join-Path $packPath 'assets\maps'),
    (Join-Path $packPath 'assets\notes')
)) {
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
}

$manifest = [ordered]@{
    Name = [string]$config.PackName
    Author = [string]$config.Author
    Version = [string]$config.Version
    Description = [string]$config.Description
    UniqueID = [string]$config.UniqueId
    MinimumApiVersion = '4.4.0'
    UpdateKeys = @()
    ContentPackFor = [ordered]@{ UniqueID = 'Pathoschild.ContentPatcher'; MinimumVersion = '2.9.0' }
}

$villageLocationId = Get-LocationId -Suffix $villageSlug
$locationEntries = [ordered]@{}
$locationEntries[$villageLocationId] = [ordered]@{
    DisplayName = [string]$config.Village.DisplayName
    DefaultArrivalTile = $villageArrival
    CreateOnLoad = [ordered]@{
        MapPath = "Maps/$villageLocationId"
        Type = 'StardewValley.GameLocation'
    }
    CanPlantHere = $false
    CanHaveGreenRainSpawns = $false
}

$characterEntries = [ordered]@{}
$mapLoadChanges = @(
    [ordered]@{
        Action = 'Load'
        Target = "Maps/$villageLocationId"
        FromFile = "assets/maps/$villageSlug.tmx"
        When = [ordered]@{ EnableGuestVillage = 'true' }
    }
)
$assetLoadChanges = @()
$mapPlan = [ordered]@{
    Village = [ordered]@{
        SourceMap = [string]$config.Village.BaseMap
        OutputMap = "assets/maps/$villageSlug.tmx"
        LocationId = $villageLocationId
        RequiredReturnWarp = "$($villageReturn.X) $($villageReturn.Y) $($config.ParentLocation) $($parentEntrance.X) $($parentEntrance.Y)"
    }
    Homes = @()
}
if ($null -ne $parentMapExtension) {
    $mapPlan.ParentMapExtension = [ordered]@{
        SourceMap = $parentMapExtension.BaseMap
        OutputMap = "assets/maps/$($parentMapExtension.Slug).tmx"
        ToArea = $parentMapExtension.ToArea
        Notes = "Create only a $($parentMapExtension.ToArea.Width)x$($parentMapExtension.ToArea.Height) TMX overlay. It draws the visible Town-side entrance; the separate EditMap warp still creates the actual destination."
    }
}

foreach ($character in $characterModels) {
    $npcId = Get-LocationId -Suffix $character.Slug
    $homeLocationId = Get-LocationId -Suffix ("Home_" + $character.Slug)
    $homeMapFile = "Home_$($character.Slug).tmx"

    $locationEntries[$homeLocationId] = [ordered]@{
        DisplayName = $character.HomeDisplayName
        DefaultArrivalTile = $character.HomeReturnTile
        CreateOnLoad = [ordered]@{
            MapPath = "Maps/$homeLocationId"
            Type = 'StardewValley.Locations.DecoratableLocation'
        }
        CanPlantHere = $false
        CanHaveGreenRainSpawns = $false
    }

    $characterEntries[$npcId] = [ordered]@{
        DisplayName = $character.Name
        Gender = $character.Gender
        Age = $character.Age
        Manner = 'Polite'
        SocialAnxiety = 'Neutral'
        Optimism = 'Positive'
        BirthSeason = $character.BirthSeason
        BirthDay = $character.BirthDay
        HomeRegion = 'Town'
        CanSocialize = $true
        CanBeRomanced = $character.Romanceable
        CanReceiveGifts = $false
        CanGreetNearbyCharacters = $true
        CanVisitIsland = $false
        Calendar = 'AlwaysShown'
        SocialTab = 'UnknownUntilMet'
        IntroductionsQuest = $true
        ItemDeliveryQuests = $false
        PerfectionScore = $false
        Home = @(
            [ordered]@{
                Id = 'Home'
                Location = $homeLocationId
                Tile = $character.HomeTile
                Direction = 'down'
            }
        )
        TextureName = $npcId
        Size = [ordered]@{ X = 16; Y = 32 }
    }

    $mapLoadChanges += [ordered]@{
        Action = 'Load'
        Target = "Maps/$homeLocationId"
        FromFile = "assets/maps/$homeMapFile"
        When = [ordered]@{ EnableGuestVillage = 'true' }
    }
    $assetLoadChanges += @(
        [ordered]@{
            Action = 'Load'
            Target = "Characters/$npcId"
            FromFile = "assets/characters/$($character.Slug).png"
            When = [ordered]@{ EnableGuestVillage = 'true' }
        },
        [ordered]@{
            Action = 'Load'
            Target = "Portraits/$npcId"
            FromFile = "assets/portraits/$($character.Slug).png"
            When = [ordered]@{ EnableGuestVillage = 'true' }
        }
    )
    $mapPlan.Homes += [ordered]@{
        Character = $character.Name
        NpcId = $npcId
        SourceMap = $character.HomeBaseMap
        OutputMap = "assets/maps/$homeMapFile"
        LocationId = $homeLocationId
        RequiredReturnWarp = "$($character.HomeReturnTile.X) $($character.HomeReturnTile.Y) $villageLocationId $($character.VillageDoorTile.X) $($character.VillageDoorTile.Y)"
        RequiredVillageDoorWarp = "$($character.VillageDoorTile.X) $($character.VillageDoorTile.Y) $homeLocationId $($character.HomeReturnTile.X) $($character.HomeReturnTile.Y)"
    }
}

$changes = @()
$changes += $mapLoadChanges
$changes += $assetLoadChanges
$changes += [ordered]@{
    Action = 'EditData'
    Target = 'Data/Locations'
    Entries = $locationEntries
    When = [ordered]@{ EnableGuestVillage = 'true' }
}
$changes += [ordered]@{
    Action = 'EditData'
    Target = 'Data/Characters'
    Entries = $characterEntries
    When = [ordered]@{ EnableGuestVillage = 'true' }
}
$changes += [ordered]@{
    Action = 'EditMap'
    Target = "Maps/$($config.ParentLocation)"
    AddWarps = @("$($parentEntrance.X) $($parentEntrance.Y) $villageLocationId $($villageArrival.X) $($villageArrival.Y)")
    When = [ordered]@{ EnableGuestVillage = 'true' }
}
if ($null -ne $parentMapExtension) {
    $changes += [ordered]@{
        Action = 'EditMap'
        Target = "Maps/$($config.ParentLocation)"
        FromFile = "assets/maps/$($parentMapExtension.Slug).tmx"
        ToArea = $parentMapExtension.ToArea
        When = [ordered]@{ EnableGuestVillage = 'true'; EnableTownEntranceOverlay = 'true' }
    }
}

$content = [ordered]@{
    Format = '2.9.0'
    ConfigSchema = [ordered]@{
        EnableGuestVillage = [ordered]@{
            AllowValues = 'true, false'
            Default = $false
        }
        EnableTownEntranceOverlay = [ordered]@{
            AllowValues = 'true, false'
            Default = $false
        }
    }
    Changes = $changes
}

$modConfig = [ordered]@{ EnableGuestVillage = $false; EnableTownEntranceOverlay = $false }

Write-Utf8File -Path (Join-Path $packPath 'manifest.json') -Content (($manifest | ConvertTo-Json -Depth 100) + [Environment]::NewLine)
Write-Utf8File -Path (Join-Path $packPath 'content.json') -Content (($content | ConvertTo-Json -Depth 100) + [Environment]::NewLine)
Write-Utf8File -Path (Join-Path $packPath 'config.json') -Content (($modConfig | ConvertTo-Json -Depth 10) + [Environment]::NewLine)
Write-Utf8File -Path (Join-Path $packPath 'map-warp-plan.json') -Content (($mapPlan | ConvertTo-Json -Depth 50) + [Environment]::NewLine)

foreach ($character in $characterModels) {
    $spriteNote = @"
Place $($character.Name)'s completed Stardew NPC sprite sheet here as $($character.Slug).png.

Required native sprite format: 16x32 pixels per frame. Do not use an AI collage or an HD canvas directly. Keep the sheet transparent and use the normal Stardew frame layout.
"@
    $portraitNote = @"
Place $($character.Name)'s completed portrait sheet here as $($character.Slug).png.

Use a native Stardew portrait sheet with transparency where needed. This starter does not invent or ship character art.
"@
    Write-Utf8File -Path (Join-Path $packPath ("assets\\characters\\$($character.Slug).TODO.txt")) -Content $spriteNote.Trim() 
    Write-Utf8File -Path (Join-Path $packPath ("assets\\portraits\\$($character.Slug).TODO.txt")) -Content $portraitNote.Trim()
}

$mapNotes = @"
This pack intentionally does not create blank TMX maps. Stardew maps must begin as unpacked vanilla maps because they carry required layers, tilesheets, properties, and tile metadata.

1. Unpack the Steam game's Content\\Maps XNB files to TMX/PNG using an XNB tool.
2. Re-run New-GuestTownPack.ps1 with -UnpackedMapsPath pointing at the folder containing those TMX files.
3. Open the copied maps in Tiled, draw the village and homes, and write the exact return warps listed in ..\\map-warp-plan.json.
4. Put each NPC's door warp on the village map, then add the visual entrance at the configured tile on the parent map.
5. Add sprites and portraits, set config.json EnableGuestVillage to true, and validate before copying the pack to the game Mods folder.
"@
Write-Utf8File -Path (Join-Path $packPath 'assets\maps\README.md') -Content $mapNotes.Trim()

if (-not [string]::IsNullOrWhiteSpace($UnpackedMapsPath)) {
    if (-not (Test-Path -LiteralPath $UnpackedMapsPath -PathType Container)) {
        throw "Unpacked map folder not found: $UnpackedMapsPath"
    }

    $copyPlan = @(
        [pscustomobject]@{ Source = "$($config.Village.BaseMap).tmx"; Destination = "$villageSlug.tmx" }
    )
    foreach ($character in $characterModels) {
        $copyPlan += [pscustomobject]@{ Source = "$($character.HomeBaseMap).tmx"; Destination = "Home_$($character.Slug).tmx" }
    }

    foreach ($map in $copyPlan) {
        $source = Join-Path $UnpackedMapsPath $map.Source
        $destination = Join-Path $packPath ("assets\\maps\\$($map.Destination)")
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            Copy-Item -LiteralPath $source -Destination $destination -Force
            Write-Host "Copied base map: $($map.Source) -> $($map.Destination)"
        }
        else {
            Write-Warning "Map template not copied because it was not found: $source"
        }
    }
}

Write-Host ''
Write-Host "Created disabled-by-default Content Patcher pack: $packPath" -ForegroundColor Green
Write-Host 'Next: add/edit the TMX maps and art, update config.json to true, then run Test-GuestTownPack.ps1 -RequireAssets.'
