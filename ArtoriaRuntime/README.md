# Artoria Schedule Runtime

This SMAPI companion fixes the vanilla existing-save limitation where a newly
spawned custom NPC has no schedule until the first overnight update. It also
catches Artoria up after a large debug-time jump.

Console commands:

- `artoria_status`: print her exact location, schedule key, and checkpoints;
- `artoria_repair`: reload her schedule and move her to the current checkpoint.

This mod requires the `Codex.ArtoriaSourceTest` Content Patcher pack.
