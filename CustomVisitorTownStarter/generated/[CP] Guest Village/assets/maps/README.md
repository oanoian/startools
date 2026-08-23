This pack intentionally does not create blank TMX maps. Stardew maps must begin as unpacked vanilla maps because they carry required layers, tilesheets, properties, and tile metadata.

1. Unpack the Steam game's Content\\Maps XNB files to TMX/PNG using an XNB tool.
2. Re-run New-GuestTownPack.ps1 with -UnpackedMapsPath pointing at the folder containing those TMX files.
3. Open the copied maps in Tiled, draw the village and homes, and write the exact return warps listed in ..\\map-warp-plan.json.
4. Put each NPC's door warp on the village map, then add the visual entrance at the configured tile on the parent map.
5. Add sprites and portraits, set config.json EnableGuestVillage to true, and validate before copying the pack to the game Mods folder.
