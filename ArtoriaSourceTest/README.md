# Artoria Pendragon NPC

Version 2.3.0 includes stable, shared-scale movement-frame alignment and the
separate `Artoria Schedule Runtime` SMAPI companion.
It initializes Artoria's schedule when she is first added to an existing save
and catches her up after large debug-time jumps. Use `artoria_status` in the
SMAPI console to print her exact location and loaded checkpoints.

This Content Patcher pack adds **Artoria** as her own Stardew Valley NPC. It no longer replaces Abigail.

The pack uses the approved Artoria sprite folders and the three supplied expression sheets. No source image is modified. The build records canonical source files and SHA-256 hashes in `source-manifest.json`.

## What changes in game

Artoria is registered in `Data/Characters` with:

- internal NPC name: `Codex.ArtoriaSourceTest_Artoria` (the visible name remains Artoria);
- display name: `Artoria`;
- birthday: Summer 20;
- home region: Town;
- social tab entry after meeting;
- gift tastes;
- expanded daily and heart-level dialogue;
- a public schedule through Pierre's shop, the forest, beach, mine, mountain, bus stop, town, and saloon;
- 2-heart, 4-heart, and 6-heart Artoria events.

For now, Artoria uses Pierre's shop as her safe vanilla home point so she can be loaded and found immediately without a fragile custom-map entrance. A dedicated Artoria house/map can be added next once the standalone NPC is verified in-game.

## Where to find her

On a normal day, start by checking:

- 9:00 AM: Pierre's General Store (`SeedShop`);
- late morning through afternoon: Cindersap Forest (`Forest`) on most days;
- Monday late afternoon: Beach (`Beach`) around 4:00 PM;
- Thursday afternoon: the Mines entrance (`Mine`) around noon;
- Friday evening: Stardrop Saloon;
- night: Pierre's General Store.

Forest is now her most reliable everyday location. Monday is the beach route, and Thursday is the mine patrol route.

## Heart events

Artoria has a three-event chain:

- 2 hearts: Forest, 10:30 AM-6:00 PM, sunny weather;
- 4 hearts: Beach, Monday 4:00 PM-9:00 PM, sunny weather, after the forest event;
- 6 hearts: Mine entrance, Thursday from noon onward, after the beach event.

No Artoria event can trigger below 2 hearts. The later events are chained so they cannot fire out of order.

## Outfit behavior

`config.json` defaults to `Automatic`:

- indoors before 6:00 PM: `IndoorLight`;
- indoors from 6:00 PM onward: `IndoorNight`;
- outdoors in spring: `Spring`;
- outdoors in summer: `Summer`;
- outdoors in fall: `Autumn`;
- outdoors in winter: `Winter`;
- island attire: `Summer`.

Set `Variant` to `Normal`, `Spring`, `Summer`, `Autumn`, `Winter`, `Indoor`, `IndoorNight`, `IndoorLight`, `Wedding`, or `Armor` to lock one outfit everywhere, then restart SMAPI.

## Portrait mapping

Each supplied expression sheet is converted deterministically into a 256x320 Stardew portrait sheet containing twenty 64x64 frames. No AI redraw is used.

The game's standard dialogue meanings are mapped explicitly:

- `$0`: neutral;
- `$1` / `$h`: happy;
- `$2` / `$s`: sad;
- `$3` / `$u`: unique/grumpy;
- `$4` / `$l`: love;
- `$5` / `$a`: angry.

The normal expression sheet is used for civilian and indoor outfits, the scarf sheet is used for Winter and Armor, and the wedding-dress sheet is used for Wedding. The remaining supplied expressions are retained as custom portrait indices 6-19. See `portrait-map.json` and `portrait-comparison.png`.

## Current limits

The source sprites provide 16 authored movement frames per outfit. Stardew NPC sheets need 56 frames, so frames 16-55 are explicit direction-aware fallbacks for action poses until unique action art is supplied.

Marriage is intentionally disabled in this pass. Artoria now has heart/love-style events, but full marriage still needs spouse room, spouse patio, marriage dialogue, festival support, and wedding behavior.

## Build and install

Build without installing:

```powershell
powershell -ExecutionPolicy Bypass -File .\Build-ArtoriaSourceTest.ps1
```

Build and deploy to the detected running/standard Steam install:

```powershell
powershell -ExecutionPolicy Bypass -File .\Build-ArtoriaSourceTest.ps1 -Deploy
```

For another install location, provide the folder containing `StardewModdingAPI.exe`:

```powershell
powershell -ExecutionPolicy Bypass -File .\Build-ArtoriaSourceTest.ps1 -Deploy -GamePath "D:\SteamLibrary\steamapps\common\Stardew Valley"
```
