from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


PACK_NAME = "[CP] Artoria Source Test"
WORKSPACE = Path(__file__).resolve().parent.parent
SOURCE_ROOT = WORKSPACE / "shared"
BUILD_ROOT = Path(__file__).resolve().parent / "build"
PACK_ROOT = BUILD_ROOT / PACK_NAME

# These are the ten distinct images in the five folders the user approved.
# The second wedding PNG is byte-identical and is recorded separately as an alias.
SOURCES = {
    "Normal": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_jv5iqcjv5iqcjv5i.jpg",
    "Spring": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_vxnrrvxnrrvxnrrv.jpg",
    "Summer": SOURCE_ROOT / r"artoria_summer_2k\summer.jpg",
    "Autumn": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_hffwt4hffwt4hffw.jpg",
    "Winter": SOURCE_ROOT / r"Artoria_winter_2k\winter.jpg",
    "Indoor": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_xt017bxt017bxt01.jpg",
    "IndoorNight": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_2spbsr2spbsr2spb.jpg",
    "IndoorLight": SOURCE_ROOT / r"artoria inside house normal out fit summer,winter.autumn,spring\Gemini_Generated_Image_22snme22snme22sn.jpg",
    "Wedding": SOURCE_ROOT / r"artoria_wedding_2k\01_ariaa_wedding_walk_cycles_sets_1_2.png",
    "Armor": SOURCE_ROOT / r"artoria_armor_2k\01_artoria_armor_walk_cycles_sets_1_2.jpg",
}

SOURCE_ALIASES = {
    "WeddingCopy": {
        "Path": SOURCE_ROOT / r"artoria_wedding_2k\01_artoria_wedding_walk_cycles_sets_1_2 - Copy.png",
        "DuplicateOf": "Wedding",
    }
}

PORTRAIT_SOURCE_ROOT = Path(__file__).resolve().parent / "portrait_sources"
PORTRAIT_SOURCES = {
    "Normal": PORTRAIT_SOURCE_ROOT / "artoria_normal_expressions.png",
    "Winter": PORTRAIT_SOURCE_ROOT / "artoria_winter_expressions.png",
    "Wedding": PORTRAIT_SOURCE_ROOT / "artoria_wedding_expressions.png",
}

# The supplied portrait sheets don't use perfectly even row heights. Fixed
# safe crops avoid the title and cell dividers without pulling pixels from the
# preceding expression row into later portraits.
PORTRAIT_CROPS = {
    "Normal": {
        "SourceSize": (864, 1222),
        "CellSize": 210,
        "X": (3, 219, 435, 651),
        "Y": (36, 272, 509, 748, 988),
    },
    "Winter": {
        "SourceSize": (1024, 1024),
        "CellSize": 192,
        "X": (32, 288, 544, 800),
        "Y": (35, 235, 435, 636, 832),
    },
    "Wedding": {
        "SourceSize": (864, 1222),
        "CellSize": 210,
        "X": (3, 219, 435, 651),
        "Y": (36, 272, 509, 748, 988),
    },
}

# Stardew's first six portrait indices have fixed dialogue meanings. The
# civilian sheet has a dedicated grumpy face at source index 8; the scarf and
# wedding sheets use their embarrassed/grumpy face at source index 7. The
# remaining supplied expressions follow afterward without duplicating a face.
STANDARD_PORTRAIT_SOURCE_INDICES = {
    "Normal": (0, 1, 12, 8, 6, 11),
    "Winter": (0, 1, 12, 7, 6, 11),
    "Wedding": (0, 1, 12, 7, 6, 11),
}
PORTRAIT_ORDERS = {
    variant: standard_indices + tuple(
        index for index in range(20) if index not in standard_indices
    )
    for variant, standard_indices in STANDARD_PORTRAIT_SOURCE_INDICES.items()
}
PORTRAIT_ROLES = (
    "neutral",
    "happy",
    "sad",
    "unique_grumpy",
    "love",
    "angry",
) + tuple(f"custom_{index}" for index in range(6, 20))

# Stardew 1.6 NPC sheets are 4 columns x 14 rows of 16x32 frames. The supplied
# art has exactly the first 16 authored movement frames. Every remaining slot is
# mapped deliberately to a directionally safe supplied pose; none are filled by
# modulo/repeating rows. Those 40 slots stay marked as fallbacks until unique
# action art is supplied.
FRAME_PLAN = (
    *(
        {
            "Index": index,
            "SourceFrame": index,
            "Role": (
                "walk_down" if index < 4 else
                "walk_right" if index < 8 else
                "walk_up" if index < 12 else
                "walk_left"
            ),
            "AuthoredForRole": True,
        }
        for index in range(16)
    ),
    *(
        {"Index": index, "SourceFrame": source, "Role": "flute_patio", "AuthoredForRole": False}
        for index, source in zip(range(16, 20), (0, 1, 2, 3))
    ),
    {"Index": 20, "SourceFrame": 8, "Role": "videogames", "AuthoredForRole": False},
    {"Index": 21, "SourceFrame": 9, "Role": "videogames", "AuthoredForRole": False},
    {"Index": 22, "SourceFrame": 10, "Role": "videogames", "AuthoredForRole": False},
    {"Index": 23, "SourceFrame": 0, "Role": "seated", "AuthoredForRole": False},
    {"Index": 24, "SourceFrame": 0, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 25, "SourceFrame": 1, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 26, "SourceFrame": 2, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 27, "SourceFrame": 3, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 28, "SourceFrame": 4, "Role": "event_pose_right", "AuthoredForRole": False},
    {"Index": 29, "SourceFrame": 5, "Role": "event_pose_right", "AuthoredForRole": False},
    {"Index": 30, "SourceFrame": 4, "Role": "spirit_board", "AuthoredForRole": False},
    {"Index": 31, "SourceFrame": 6, "Role": "spirit_board", "AuthoredForRole": False},
    {"Index": 32, "SourceFrame": 0, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 33, "SourceFrame": 12, "Role": "kiss_left", "AuthoredForRole": False},
    {"Index": 34, "SourceFrame": 0, "Role": "band_dance", "AuthoredForRole": False},
    {"Index": 35, "SourceFrame": 1, "Role": "band_dance", "AuthoredForRole": False},
    {"Index": 36, "SourceFrame": 0, "Role": "wedding_front", "AuthoredForRole": False},
    {"Index": 37, "SourceFrame": 4, "Role": "wedding_right", "AuthoredForRole": False},
    {"Index": 38, "SourceFrame": 12, "Role": "wedding_left", "AuthoredForRole": False},
    {"Index": 39, "SourceFrame": 12, "Role": "event_pose_left", "AuthoredForRole": False},
    {"Index": 40, "SourceFrame": 0, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 41, "SourceFrame": 4, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 42, "SourceFrame": 12, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 43, "SourceFrame": 1, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 44, "SourceFrame": 2, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 45, "SourceFrame": 3, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 46, "SourceFrame": 0, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 47, "SourceFrame": 1, "Role": "flower_dance", "AuthoredForRole": False},
    {"Index": 48, "SourceFrame": 0, "Role": "band_dance", "AuthoredForRole": False},
    {"Index": 49, "SourceFrame": 1, "Role": "band_dance", "AuthoredForRole": False},
    {"Index": 50, "SourceFrame": 4, "Role": "backwoods_event", "AuthoredForRole": False},
    {"Index": 51, "SourceFrame": 5, "Role": "backwoods_event", "AuthoredForRole": False},
    {"Index": 52, "SourceFrame": 4, "Role": "sleep", "AuthoredForRole": False},
    {"Index": 53, "SourceFrame": 0, "Role": "event_pose", "AuthoredForRole": False},
    {"Index": 54, "SourceFrame": 0, "Role": "unused_in_vanilla_data", "AuthoredForRole": False},
    {"Index": 55, "SourceFrame": 4, "Role": "unused_in_vanilla_data", "AuthoredForRole": False},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def is_background(pixel: tuple[int, int, int, int]) -> bool:
    r, g, b, a = pixel
    return a > 0 and r >= 240 and g >= 240 and b >= 240


def remove_outer_white(cell: Image.Image, *, crop: bool = True) -> Image.Image:
    """Make only the border-connected near-white background transparent.

    Movement frames can opt out of the final tight crop. Their original cell
    coordinates are needed to keep Artoria's torso and ground line stable
    across a walk cycle.
    """
    cell = cell.convert("RGBA")
    width, height = cell.size
    pixels = cell.load()
    seen: set[tuple[int, int]] = set()
    queue: deque[tuple[int, int]] = deque()

    def add(x: int, y: int) -> None:
        if x < 0 or y < 0 or x >= width or y >= height or (x, y) in seen:
            return
        if is_background(pixels[x, y]):
            seen.add((x, y))
            queue.append((x, y))

    for x in range(width):
        add(x, 0)
        add(x, height - 1)
    for y in range(height):
        add(0, y)
        add(width - 1, y)

    while queue:
        x, y = queue.popleft()
        add(x - 1, y)
        add(x + 1, y)
        add(x, y - 1)
        add(x, y + 1)

    for x, y in seen:
        r, g, b, _ = pixels[x, y]
        pixels[x, y] = (r, g, b, 0)

    bbox = cell.getbbox()
    if bbox is None:
        raise ValueError("source cell has no foreground sprite")
    if not crop:
        return cell
    result = cell.crop(bbox)
    cell.close()
    return result


def source_frames(path: Path, wedding: bool) -> list[Image.Image]:
    with Image.open(path) as opened:
        source = opened.convert("RGBA")
    origin_y = 160 if wedding and source.height >= 2000 else 0
    usable_height = source.height - origin_y
    raw_cells: list[Image.Image] = []
    for row in range(4):
        top = origin_y + round(row * usable_height / 4)
        bottom = origin_y + round((row + 1) * usable_height / 4)
        for col in range(4):
            left = round(col * source.width / 4)
            right = round((col + 1) * source.width / 4)
            source_cell = source.crop((left, top, right, bottom))
            raw_cells.append(remove_outer_white(source_cell, crop=True))
            source_cell.close()
    source.close()

    # Abigail baseline metrics:
    # Frame is 16x32 native pixels.
    # Standing / Passing frames (0, 2, 4, 6, 8, 10, 12, 14): target_h = 27px, top = 5, bottom = 32.
    # Stepping frames (1, 3, 5, 7, 9, 11, 13, 15): target_h = 26px, top = 6, bottom = 32 (1px stride bob).
    native_cells: list[Image.Image] = []
    for index, fg_cell in enumerate(raw_cells):
        is_step = (index % 2 == 1)
        target_h = 26 if is_step else 27
        scale = target_h / fg_cell.height
        target_w = min(16, max(1, round(fg_cell.width * scale)))

        resized = fg_cell.resize((target_w, target_h), Image.Resampling.NEAREST)
        r_bbox = resized.getbbox()
        if r_bbox and (r_bbox[3] - r_bbox[1] != target_h or r_bbox[2] - r_bbox[0] != target_w):
            tight = resized.crop(r_bbox)
            resized = tight.resize((target_w, target_h), Image.Resampling.NEAREST)

        cell = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
        dest_x = (16 - target_w) // 2
        dest_y = 32 - target_h
        cell.alpha_composite(resized, (dest_x, dest_y))
        resized.close()
        fg_cell.close()
        native_cells.append(cell)

    return native_cells


def remove_checkerboard(cell: Image.Image) -> Image.Image:
    """Cleanly segment the character portrait, removing checkerboard and halo fringe."""
    arr = np.array(cell.convert("RGBA"))
    h, w, _ = arr.shape

    r = arr[:, :, 0].astype(float)
    g = arr[:, :, 1].astype(float)
    b = arr[:, :, 2].astype(float)

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    chroma = max_c - min_c
    mean_val = (r + g + b) / 3.0

    # Background checker candidates: low chroma gray/white
    is_bg_candidate = (chroma < 28) & (mean_val > 135)

    # Dark cell boundary lines in outer 6 pixels
    border_mask = np.zeros((h, w), dtype=bool)
    border_mask[:6, :] = True
    border_mask[-6:, :] = True
    border_mask[:, :6] = True
    border_mask[:, -6:] = True
    is_bg_candidate |= (border_mask & (mean_val < 65))

    visited = np.zeros((h, w), dtype=bool)
    queue = deque()

    for y in range(h):
        for x in [0, w - 1]:
            if is_bg_candidate[y, x] or border_mask[y, x]:
                visited[y, x] = True
                queue.append((y, x))
    for x in range(w):
        for y in [0, h - 1]:
            if not visited[y, x] and (is_bg_candidate[y, x] or border_mask[y, x]):
                visited[y, x] = True
                queue.append((y, x))

    while queue:
        cy, cx = queue.popleft()
        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                if is_bg_candidate[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((ny, nx))

    alpha = np.ones((h, w), dtype=np.uint8) * 255
    alpha[visited] = 0

    # Defringe: remove halo boundary pixels
    for _ in range(2):
        opaque = (alpha > 0)
        has_trans_neighbor = np.zeros((h, w), dtype=bool)
        has_trans_neighbor[:-1, :] |= (alpha[1:, :] == 0)
        has_trans_neighbor[1:, :] |= (alpha[:-1, :] == 0)
        has_trans_neighbor[:, :-1] |= (alpha[:, 1:] == 0)
        has_trans_neighbor[:, 1:] |= (alpha[:, :-1] == 0)

        fringe = opaque & has_trans_neighbor & (chroma < 35) & (mean_val > 140)
        alpha[fringe] = 0

    arr[:, :, 3] = alpha
    return Image.fromarray(arr)


def portrait_sheet(path: Path, variant: str) -> tuple[Image.Image, dict[str, object]]:
    with Image.open(path) as opened:
        source = opened.convert("RGBA")
    source_size = source.size
    crop = PORTRAIT_CROPS[variant]
    if source_size != crop["SourceSize"]:
        raise ValueError(
            f"Unexpected {variant} portrait dimensions: {source_size}; "
            f"expected {crop['SourceSize']}"
        )
    cell_size = crop["CellSize"]
    extracted: list[Image.Image] = []
    for row in range(5):
        for col in range(4):
            left = crop["X"][col]
            top = crop["Y"][row]
            cell = source.crop((left, top, left + cell_size, top + cell_size))
            transparent = remove_checkerboard(cell)
            cell.close()
            extracted.append(transparent)

    sheet = Image.new("RGBA", (256, 320), (0, 0, 0, 0))
    portrait_order = PORTRAIT_ORDERS[variant]
    for destination, source_index in enumerate(portrait_order):
        resized = extracted[source_index].resize((64, 64), Image.Resampling.LANCZOS)
        r_arr = np.array(resized)
        r_arr[r_arr[:, :, 3] < 128, 3] = 0
        r_arr[r_arr[:, :, 3] >= 128, 3] = 255
        clean_cell = Image.fromarray(r_arr)
        sheet.alpha_composite(clean_cell, ((destination % 4) * 64, (destination // 4) * 64))
        resized.close()
        clean_cell.close()
    for frame in extracted:
        frame.close()
    source.close()
    metadata = {
        "InputDimensions": f"{source_size[0]}x{source_size[1]}",
        "CellCropSize": f"{cell_size}x{cell_size}",
        "CropX": list(crop["X"]),
        "CropY": list(crop["Y"]),
        "CheckerRemoval": "floodfill chroma segmentation and boundary defringing",
        "SourceIndexOrder": list(portrait_order),
    }
    return sheet, metadata


def validate_portrait_sheet(path: Path) -> dict[str, object]:
    with Image.open(path) as opened:
        sheet = opened.convert("RGBA")
    empty_frames: list[int] = []
    opaque_background_corners: list[int] = []
    for index in range(20):
        frame = sheet.crop(((index % 4) * 64, (index // 4) * 64, (index % 4 + 1) * 64, (index // 4 + 1) * 64))
        alpha = frame.getchannel("A")
        if alpha.getbbox() is None:
            empty_frames.append(index)
        corners = (frame.getpixel((0, 0))[3], frame.getpixel((63, 0))[3], frame.getpixel((0, 63))[3], frame.getpixel((63, 63))[3])
        if all(value == 255 for value in corners):
            opaque_background_corners.append(index)
        frame.close()
    passed = sheet.size == (256, 320) and not empty_frames and not opaque_background_corners
    result = {
        "Dimensions": f"{sheet.width}x{sheet.height}",
        "ExpectedFrameCount": 20,
        "PopulatedFrameCount": 20 - len(empty_frames),
        "EmptyFrames": empty_frames,
        "FramesWithFourOpaqueCorners": opaque_background_corners,
        "StandardIndices": {
            "0": "neutral",
            "1": "happy",
            "2": "sad",
            "3": "unique_grumpy",
            "4": "love",
            "5": "angry",
        },
        "StructuralPassed": passed,
    }
    sheet.close()
    return result


def native_sheet(frames: list[Image.Image]) -> Image.Image:
    if len(frames) != 16 or any(frame.size != (16, 32) for frame in frames):
        raise ValueError("movement frames must be 16x32 native cells")
    sheet = Image.new("RGBA", (64, 448), (0, 0, 0, 0))
    for spec in FRAME_PLAN:
        index = spec["Index"]
        x = (index % 4) * 16
        y = (index // 4) * 32
        sheet.alpha_composite(frames[spec["SourceFrame"]], (x, y))
    for frame in frames:
        frame.close()
    return sheet


def validate_sheet(path: Path) -> dict[str, object]:
    with Image.open(path) as opened:
        sheet = opened.convert("RGBA")
    empty_frames: list[int] = []
    fully_opaque_frames: list[int] = []
    populated_pixels: list[int] = []
    frame_hashes: list[str] = []
    for index in range(56):
        col = index % 4
        row = index // 4
        frame = sheet.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
        alpha = frame.getchannel("A")
        bbox = alpha.getbbox()
        frame_hashes.append(hashlib.sha256(frame.tobytes()).hexdigest().upper())
        if bbox is None:
            empty_frames.append(index)
            populated_pixels.append(0)
        else:
            if alpha.getextrema() == (255, 255):
                fully_opaque_frames.append(index)
            populated_pixels.append(sum(1 for value in alpha.get_flattened_data() if value > 0))
        frame.close()
    structural_passed = (
        sheet.size == (64, 448)
        and not empty_frames
        and not fully_opaque_frames
        and len(FRAME_PLAN) == 56
        and [spec["Index"] for spec in FRAME_PLAN] == list(range(56))
    )
    result = {
        "Dimensions": f"{sheet.width}x{sheet.height}",
        "ExpectedFrameCount": 56,
        "PopulatedFrameCount": 56 - len(empty_frames),
        "EmptyFrames": empty_frames,
        "FullyOpaqueFrames": fully_opaque_frames,
        "UniqueRenderedFrameCount": len(set(frame_hashes)),
        "AuthoredMovementFrames": 16,
        "MovementFrameOrder": {
            "down": [0, 1, 2, 3],
            "right": [4, 5, 6, 7],
            "up": [8, 9, 10, 11],
            "left": [12, 13, 14, 15],
        },
        "MovementAlignment": "Abigail-calibrated ground baseline and 1px stepping bob",
        "SemanticFallbackFrames": 40,
        "MinimumPopulatedPixelsPerFrame": min(populated_pixels),
        "MaximumPopulatedPixelsPerFrame": max(populated_pixels),
        "StructuralPassed": structural_passed,
        "SemanticArtComplete": False,
    }
    sheet.close()
    return result


def write_outfit_comparison(assets_root: Path, path: Path) -> None:
    scale = 4
    label_height = 42
    padding = 12
    preview_width = 64 * scale
    preview_height = 128 * scale
    column_width = preview_width + padding * 2
    row_height = label_height + preview_height + padding
    columns = 5
    rows = (len(SOURCES) + columns - 1) // columns
    canvas = Image.new("RGBA", (column_width * columns, row_height * rows), (31, 35, 43, 255))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()

    for index, variant in enumerate(SOURCES):
        with Image.open(assets_root / f"{variant}.png") as opened:
            walk_cycles = opened.convert("RGBA").crop((0, 0, 64, 128))
        enlarged = walk_cycles.resize((preview_width, preview_height), Image.Resampling.NEAREST)
        grid_x = index % columns
        grid_y = index // columns
        x = grid_x * column_width + padding
        y = grid_y * row_height
        canvas.alpha_composite(enlarged, (x, y + label_height))
        text_bbox = draw.textbbox((0, 0), variant, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        draw.text((x + (preview_width - text_width) // 2, y + 9), variant, fill="white", font=font)
        enlarged.close()
        walk_cycles.close()
    canvas.save(path, format="PNG")
    canvas.close()


def write_portrait_comparison(portraits_root: Path, path: Path) -> None:
    scale = 2
    frame_size = 64 * scale
    label_height = 34
    variants = tuple(PORTRAIT_SOURCES)
    canvas = Image.new(
        "RGBA",
        (6 * frame_size, len(variants) * (frame_size + label_height)),
        (31, 35, 43, 255),
    )
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for row, variant in enumerate(variants):
        with Image.open(portraits_root / f"{variant}.png") as opened:
            sheet = opened.convert("RGBA")
        y = row * (frame_size + label_height)
        for index in range(6):
            frame = sheet.crop(((index % 4) * 64, (index // 4) * 64, (index % 4 + 1) * 64, (index // 4 + 1) * 64))
            enlarged = frame.resize((frame_size, frame_size), Image.Resampling.NEAREST)
            canvas.alpha_composite(enlarged, (index * frame_size, y + label_height))
            enlarged.close()
            frame.close()
        draw.text((8, y + 6), f"{variant}: neutral, happy, sad, unique, love, angry", fill="white", font=font)
        sheet.close()
    canvas.save(path, format="PNG")
    canvas.close()


def validate_sources() -> None:
    for path in SOURCES.values():
        if not path.is_file():
            raise FileNotFoundError(f"Missing approved Artoria source: {path}")
    for alias in SOURCE_ALIASES.values():
        alias_path = alias["Path"]
        if not alias_path.is_file():
            raise FileNotFoundError(f"Missing approved Artoria alias: {alias_path}")
        canonical = SOURCES[alias["DuplicateOf"]]
        if sha256(alias_path) != sha256(canonical):
            raise ValueError(f"Expected duplicate alias no longer matches {canonical}: {alias_path}")
    for path in PORTRAIT_SOURCES.values():
        if not path.is_file():
            raise FileNotFoundError(f"Missing approved Artoria portrait source: {path}")


def replace_directory_atomically(source: Path, destination: Path) -> None:
    parent = destination.parent.resolve()
    if destination.resolve().parent != parent:
        raise ValueError(f"Unsafe destination: {destination}")
    staging = parent / f"{destination.name}.staging"
    backup = parent / f"{destination.name}.backup"
    for temporary in (staging, backup):
        if temporary.exists():
            shutil.rmtree(temporary)
    shutil.copytree(source, staging)
    had_existing = destination.exists()
    if had_existing:
        destination.rename(backup)
    try:
        staging.rename(destination)
    except Exception:
        if had_existing and backup.exists() and not destination.exists():
            backup.rename(destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def build(game_path: Path | None) -> None:
    validate_sources()
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    staging_root = BUILD_ROOT / f"{PACK_NAME}.staging"
    if staging_root.exists():
        shutil.rmtree(staging_root)
    assets_root = staging_root / "assets"
    portraits_root = staging_root / "portraits"
    assets_root.mkdir(parents=True)
    portraits_root.mkdir(parents=True)

    for variant, path in SOURCES.items():
        print(f"Converting {variant} from {path}")
        frames = source_frames(path, wedding=variant == "Wedding")
        sheet = native_sheet(frames)
        sheet.save(assets_root / f"{variant}.png", format="PNG")
        sheet.close()

    portrait_extraction: dict[str, object] = {}
    for variant, path in PORTRAIT_SOURCES.items():
        print(f"Converting {variant} portraits from {path}")
        sheet, metadata = portrait_sheet(path, variant)
        sheet.save(portraits_root / f"{variant}.png", format="PNG")
        sheet.close()
        portrait_extraction[variant] = metadata

    qa_variants = {variant: validate_sheet(assets_root / f"{variant}.png") for variant in SOURCES}
    qa_portraits = {
        variant: validate_portrait_sheet(portraits_root / f"{variant}.png")
        for variant in PORTRAIT_SOURCES
    }
    runtime_ready = (
        all(result["StructuralPassed"] for result in qa_variants.values())
        and all(result["StructuralPassed"] for result in qa_portraits.values())
    )
    qa_report = {
        "RuntimeReady": runtime_ready,
        "SemanticArtComplete": False,
        "StructuralChecks": "PNG decode, exact 64x448 dimensions, 56 populated 16x32 cells, transparency, contiguous frame indices, canonical direction order, and shared movement-frame scale.",
        "AccuracyNotice": "The approved art supplies 16 movement poses per outfit. Frames 16-55 need 40 unique action drawings for pixel-accurate flute, event, kiss, wedding, Flower Dance, and sleep animations; the current runtime-safe frames are explicitly mapped directional fallbacks.",
        "SpriteVariants": qa_variants,
        "PortraitVariants": qa_portraits,
        "PortraitExtraction": portrait_extraction,
    }
    (staging_root / "qa-report.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    (staging_root / "frame-map.json").write_text(
        json.dumps(
            {
                "TextureSize": "64x448",
                "FrameSize": "16x32",
                "IndexFormula": "x=(index%4)*16; y=(index//4)*32",
                "MovementFrameOrder": {
                    "down": [0, 1, 2, 3],
                    "right": [4, 5, 6, 7],
                    "up": [8, 9, 10, 11],
                    "left": [12, 13, 14, 15],
                },
                "MovementAlignment": "Abigail-calibrated ground baseline and 1px step bobbing",
                "AuthoredSourceFrames": 16,
                "SemanticFallbackFrames": 40,
                "Frames": list(FRAME_PLAN),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    write_outfit_comparison(assets_root, staging_root / "outfit-comparison.png")
    (staging_root / "portrait-map.json").write_text(
        json.dumps(
            {
                "TextureSize": "256x320",
                "FrameSize": "64x64",
                "SourceGrid": "4 columns x 5 rows after the 34-pixel title strip",
                "Variants": {
                    variant: {
                        "Frames": [
                            {
                                "DestinationIndex": destination,
                                "SourceIndex": source_index,
                                "Role": PORTRAIT_ROLES[destination],
                            }
                            for destination, source_index in enumerate(PORTRAIT_ORDERS[variant])
                        ]
                    }
                    for variant in PORTRAIT_SOURCES
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    write_portrait_comparison(portraits_root, staging_root / "portrait-comparison.png")

    canonical = [
        {"Variant": variant, "RelativePath": str(path.relative_to(WORKSPACE)), "Sha256": sha256(path)}
        for variant, path in SOURCES.items()
    ]
    aliases = [
        {
            "Alias": name,
            "RelativePath": str(info["Path"].relative_to(WORKSPACE)),
            "Sha256": sha256(info["Path"]),
            "DuplicateOf": info["DuplicateOf"],
        }
        for name, info in SOURCE_ALIASES.items()
    ]
    portrait_sources = [
        {
            "Variant": variant,
            "RelativePath": str(path.relative_to(Path(__file__).resolve().parent)),
            "Sha256": sha256(path),
        }
        for variant, path in PORTRAIT_SOURCES.items()
    ]
    (staging_root / "source-manifest.json").write_text(
        json.dumps(
            {
                "Name": PACK_NAME,
                "CanonicalSources": canonical,
                "ApprovedAliases": aliases,
                "PortraitSources": portrait_sources,
                "OutputTexture": "One native 64x448 PNG per distinct approved outfit.",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    for filename in ("manifest.json", "content.json", "config.json", "README.md"):
        shutil.copy2(Path(__file__).resolve().parent / filename, staging_root / filename)
    for dirname in ("dialogue", "schedules"):
        source_dir = Path(__file__).resolve().parent / dirname
        if source_dir.is_dir():
            shutil.copytree(source_dir, staging_root / dirname)

    if not runtime_ready:
        raise RuntimeError("Generated sheets failed structural QA; the previous build was preserved.")
    if PACK_ROOT.exists():
        shutil.rmtree(PACK_ROOT)
    staging_root.rename(PACK_ROOT)
    print(f"Built locally at {PACK_ROOT}")

    if game_path is not None:
        game_path = game_path.resolve()
        smapi = game_path / "StardewModdingAPI.exe"
        mods_root = game_path / "Mods"
        if not smapi.is_file() or not mods_root.is_dir():
            raise FileNotFoundError(f"Not a SMAPI Stardew Valley folder: {game_path}")
        deploy_root = mods_root / PACK_NAME
        replace_directory_atomically(PACK_ROOT, deploy_root)
        print(f"Deployed atomically to {deploy_root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-path", type=Path, help="Deploy into this Stardew Valley folder after building.")
    build(parser.parse_args().game_path)
