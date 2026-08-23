# Custom Visitor Town starter

This is a safe, config-driven Content Patcher starter for custom Stardew Valley NPCs, their homes, and a connected outdoor village. It starts with Artoria, Mash Kyrielight, and Eve, but you can add as many entries as you need in `guest-town.config.json`.

It does not overwrite Steam files and it does not generate fake blank maps. That is intentional: Stardew maps need the layers, tilesheets, and properties carried by an unpacked vanilla map.

## What it creates

Run from this folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\New-GuestTownPack.ps1
```

It generates a disabled-by-default Content Patcher pack under `generated\[CP] Guest Village`. The pack contains:

- `Data/Characters` entries for every configured NPC;
- a separate outdoor village location plus a `DecoratableLocation` home for each NPC;
- `Load` patches for each sprite, portrait, village map, and home map;
- an `EditMap` warp from the configured parent location (Town by default);
- an optional, separately gated Town-side TMX overlay for a visible map extension/entrance;
- `map-warp-plan.json` with every return/door warp to add in Tiled;
- a `config.json` gate, initially `false`, so missing maps or art never load by accident.

## Add or change people

Edit `guest-town.config.json`. Give each character a unique `Slug`; it becomes both the file stem and the stable internal NPC ID. Add new entries to `Characters`, then re-run the generator with `-Force`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\New-GuestTownPack.ps1 -Force
```

Do not change `UniqueId` after a release/save has been used. It forms the NPC and location IDs stored in save data.

## Build the maps correctly

The Steam resources are at:

`C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley\Content`

The actual maps are XNB files under `Content\Maps`. Unpack copies to TMX with an XNB tool, then start from a vanilla map instead of making a blank map. A sensible first pass is an outdoor map such as `Forest.tmx` for the village and an interior such as `HaleyHouse.tmx` for each house.

If your unpacked TMX maps are in one folder, the generator can copy baseline maps into the pack for you:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\New-GuestTownPack.ps1 -UnpackedMapsPath 'D:\StardewUnpacked\Maps' -Force
```

Open the copied maps in Tiled, draw the buildings/paths, then apply the planned map-property warps. `map-warp-plan.json` lists the exact five-part warp strings. For example:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Set-MapWarp.ps1 `
  -MapPath '.\generated\[CP] Guest Village\assets\maps\GuestVillage.tmx' `
  -Warp '10 23 Town 106 64'
```

Use `-Append` only if the map already has valid warps you deliberately want to retain. You must also put the door-to-home warps from `map-warp-plan.json` on the village map.

To make the new area visibly extend Town, create the small TMX overlay named in `map-warp-plan.json` under `ParentMapExtension`. It must be exactly the configured `ToArea` size. Once it is drawn, set both `EnableGuestVillage` and `EnableTownEntranceOverlay` to `true`. The overlay is separated from the main village map so a mapping error cannot damage the full Town map.

## Add artwork

Put the finished native assets in the generated pack:

- `assets\characters\<Slug>.png` — normal Stardew 16×32-per-frame NPC sheet;
- `assets\portraits\<Slug>.png` — normal Stardew portrait sheet.

The art is deliberately not generated here. This avoids loading inaccurate placeholders or a large AI collage as an in-game sprite.

## Validate and install when ready

Validate the bare scaffold anytime:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Test-GuestTownPack.ps1
```

Once every map and asset is present, run the strict check:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Test-GuestTownPack.ps1 -RequireAssets
```

Then change the generated `config.json` to `"EnableGuestVillage": true`, copy the generated `[CP] Guest Village` folder into Stardew Valley's `Mods` folder, and launch through SMAPI. Content Patcher must be installed first.

Current modding references: [Content Patcher author guide](https://github.com/Pathoschild/StardewMods/blob/develop/ContentPatcher/docs/author-guide.md), [location data](https://stardewvalleywiki.com/Modding:Location_data), and [map workflow](https://stardewvalleywiki.com/Modding:Maps).
