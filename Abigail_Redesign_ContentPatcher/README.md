# Abigail Redesign Content Patcher pack

This folder is a staging Content Patcher pack for the Abigail overworld sprite replacement. It is **not installable yet** while `assets/Abigail.png` is absent. The missing file is deliberate: the build is fail-closed until all 40 generated frames are approved.

## What the completed build contains

- Content Patcher format `2.9.0`.
- One `Load` patch targeting only `Characters/Abigail`.
- One native-resolution `64x448` PNG at `assets/Abigail.png`.
- Generated frames `0-39`, each reduced from an approved `512x1024` image to exactly `16x32` logical pixels.
- Source frames `40-55`, preserved pixel-for-pixel from the first `64x448` sprite area in `shared/master_sheets/Abigail_Master_Sheet.png`.
- A `build-report.json` containing source, accepted-frame, logical-frame, placement, recomposition, tail-preservation, and final-output SHA-256 hashes.

## Deterministic frame placement

Frames use four columns. For frame `n`, the destination is:

```text
x = (n % 4) * 16
y = floor(n / 4) * 32
width = 16
height = 32
```

The default sampler reads the center of each `32x32` HD logical block. Before sampling, the assembler requires the center, top-left, and every pixel in that block to be identical. This means `Center` and `TopLeft` always produce the same logical frame; any anti-aliasing, partial block, or hidden mismatch rejects the build. Alpha is retained exactly, including legitimate semi-transparent effect pixels, and every frame must have both a transparent background and non-transparent sprite pixels.

## Build and validate

Run these commands from `C:\Users\lordr\Downloads\mods\gemini-queue` after all 40 frames are visually approved:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/assemble_abigail_mod.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/validate_abigail_mod.ps1
```

The isolated integration test uses the 40 nearest-neighbor source references as deterministic fixtures; it never touches the real accepted queue or mod asset:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_abigail_assembler.ps1
```

To prove that either valid sampling point produces the same pixels:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/validate_abigail_mod.ps1 -SamplePoint TopLeft
```

The assembler refuses to create a final PNG unless:

1. `queue-state.json` has exactly one job for every frame `0-39`;
2. every job is `approved`;
3. every controlled accepted file exists at `accepted/abigail/frame_XX.png`;
4. every accepted image is a real `512x1024` PNG made of exact `32x32` blocks;
5. alpha, recomposition, placement, and preserved-tail checks all pass; and
6. the scaffold still targets only `Characters/Abigail` with Content Patcher format `2.9.0`.

Only after `assets/Abigail.png` exists and the validator reports `"valid": true` should this folder be copied into Stardew Valley's `Mods` folder. It requires SMAPI and Content Patcher `2.9.0` or newer.
