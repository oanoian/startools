"""
Stardew Valley Character Create & Animation Studio Pro
------------------------------------------------------
All-in-one professional authoring suite for custom Stardew Valley NPCs and animations.
Features a crisp, modern White UI theme, clean typography, XML project serialization,
movement simulation, visual timeline editing, frame retouching, and 1-click mod deployment.
"""

from __future__ import annotations
import sys
import os
import json
import math
import zipfile
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import deque
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageEnhance, ImageOps

# Import dedicated Character Creation engine
sys.path.insert(0, str(Path(__file__).resolve().parent))
from CharacterCreateSoftware import CharacterProject, CharacterIdentity, prettify_xml

# Workspace Paths
WORKSPACE_DIR = Path(r"c:\Users\lordr\Downloads\mods")
CP_ASSETS_DIR = WORKSPACE_DIR / "ArtoriaSourceTest" / "build" / "[CP] Artoria Source Test" / "assets"
CP_PORTRAITS_DIR = WORKSPACE_DIR / "ArtoriaSourceTest" / "build" / "[CP] Artoria Source Test" / "portraits"
SMAPI_ASSETS_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley\Mods\[CP] Artoria Source Test\assets")
SMAPI_PORTRAITS_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley\Mods\[CP] Artoria Source Test\portraits")
DEFAULT_MODS_DIR = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley\Mods")
VANILLA_ABIGAIL_PATH = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stardew Valley\Content (unpacked)\Characters\Abigail.png")
SHARED_ABIGAIL_PATH = WORKSPACE_DIR / "shared" / "master_sheets" / "Abigail_Master_Sheet.png"

BUILTIN_SEQUENCES = {
    "Walk Down (South)": [0, 1, 2, 3],
    "Walk Right (East)": [4, 5, 6, 7],
    "Walk Up (North)": [8, 9, 10, 11],
    "Walk Left (West)": [12, 13, 14, 15],
    "Flute / Patio Music (16-19)": [16, 17, 18, 19],
    "Seated / Gaming (20-23)": [20, 21, 22, 23],
    "Event Poses (24-29)": [24, 25, 26, 27, 28, 29],
    "Spirit Board (30-31)": [30, 31],
    "Kissing Animation (33)": [33, 12],
    "Band Dance (34-35)": [34, 35, 34, 35],
    "Wedding Form (36-39)": [36, 37, 38, 39],
    "Flower Dance (40-47)": [40, 41, 42, 43, 44, 45, 46, 47],
    "Sleep Pose (52)": [52],
    "Full 16-Frame Walk Cycle": list(range(16)),
    "Complete 56-Frame Inspection": list(range(56)),
}

FRAME_ROLES = {
    0: "Down Idle", 1: "Down Step L", 2: "Down Pass", 3: "Down Step R",
    4: "Right Idle", 5: "Right Step L", 6: "Right Pass", 7: "Right Step R",
    8: "Up Idle", 9: "Up Step L", 10: "Up Pass", 11: "Up Step R",
    12: "Left Idle", 13: "Left Step L", 14: "Left Pass", 15: "Left Step R",
    16: "Flute 1", 17: "Flute 2", 18: "Flute 3", 19: "Flute 4",
    20: "Game Up", 21: "Game Step", 22: "Game Pass", 23: "Seated",
    30: "Spirit 1", 31: "Spirit 2", 33: "Kiss Left",
    36: "Wedding Front", 37: "Wedding Right", 38: "Wedding Left", 39: "Wedding Left 2",
    40: "Flower Dance 1", 41: "Flower Dance 2", 42: "Flower Dance 3", 43: "Flower Dance 4",
    52: "Sleep",
}

TERRAIN_THEMES = {
    "Crisp White Studio": ("#ffffff", "white"),
    "Cindersap Forest Grass": ("#52843b", "grass"),
    "Pelican Cobblestone": ("#73757d", "stone"),
    "Beach Sand": ("#d4b26f", "sand"),
    "Mountain Quarry Dirt": ("#69543e", "dirt"),
    "Dialogue Parchment": ("#d8a568", "parchment"),
    "Transparent Grid": ("#f1f5f9", "checker"),
}

PORTRAIT_EXPRESSIONS = [
    ("Neutral", 0, "I am Artoria Pendragon. If there is work to be done in this valley, I will lend my strength."),
    ("Happy", 1, "A wholesome meal after honest labor has true dignity. The valley understands that well!"),
    ("Sad", 2, "Even knights bear heavy days... I am practicing rest, though with mixed success."),
    ("Unique / Grumpy", 3, "Summer heat is no excuse to neglect duty... though cold melon is tempting."),
    ("Love / Blushing", 4, "I came here to be alone, but I am not displeased to see you. That is rare for me."),
    ("Angry / Serious", 5, "If you enter the dangerous depths, return in one piece. That is an order!")
]


class UnifiedCharacterStudioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Stardew Valley Character Create & Animation Studio Pro")
        self.geometry("1300x920")
        self.minsize(1120, 780)
        self.configure(bg="#f1f5f9")

        # Global State
        self.outfit_var = tk.StringVar()
        self.preset_var = tk.StringVar(value="Walk Up (North)")
        self.terrain_var = tk.StringVar(value="Crisp White Studio")
        self.speed_var = tk.IntVar(value=175)
        self.zoom_var = tk.IntVar(value=8)

        # Overlays
        self.show_ground_var = tk.BooleanVar(value=True)
        self.show_head_var = tk.BooleanVar(value=True)
        self.show_center_var = tk.BooleanVar(value=True)
        self.show_bbox_var = tk.BooleanVar(value=True)
        self.show_abigail_var = tk.BooleanVar(value=True)
        self.show_shadow_var = tk.BooleanVar(value=True)
        self.show_onion_var = tk.BooleanVar(value=False)
        self.ping_pong_var = tk.BooleanVar(value=False)

        # Animation Sequence State
        self.active_sequence = list(BUILTIN_SEQUENCES["Walk Up (North)"])
        self.custom_sequences = dict(BUILTIN_SEQUENCES)
        self.is_playing = True
        self.anim_step = 0
        self.direction_forward = True
        self.selected_timeline_index = 0
        self.selected_matrix_frame = 0
        self.active_expression_idx = 0
        self.timer_id = None
        self.undo_stack = []

        # XML Character Project Model
        self.current_project = CharacterProject()

        # Assets
        self.available_outfits = {}
        self.available_portraits = {}
        self.current_sheet_image = None
        self.current_portrait_image = None
        self.abigail_sheet_image = None

        self._discover_assets()
        self._load_abigail_baseline()
        self._setup_crisp_white_theme()
        self._build_interface()
        self._load_initial_outfit()
        self._start_animation_engine()

    def _discover_assets(self):
        for d in [CP_ASSETS_DIR, SMAPI_ASSETS_DIR, WORKSPACE_DIR / "ArtoriaSourceTest" / "assets"]:
            if d.exists():
                for p in d.glob("*.png"):
                    if p.stem not in self.available_outfits:
                        self.available_outfits[p.stem] = p
        for d in [CP_PORTRAITS_DIR, SMAPI_PORTRAITS_DIR]:
            if d.exists():
                for p in d.glob("*.png"):
                    if p.stem not in self.available_portraits:
                        self.available_portraits[p.stem] = p

    def _load_abigail_baseline(self):
        for p in [VANILLA_ABIGAIL_PATH, SHARED_ABIGAIL_PATH]:
            if p.exists():
                try:
                    self.abigail_sheet_image = Image.open(p).convert("RGBA")
                    return
                except Exception:
                    pass

    def _setup_crisp_white_theme(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")

        # Crisp Modern White Theme Colors
        bg_main = "#f1f5f9"       # Crisp slate light background
        bg_card = "#ffffff"       # Pure crisp white card surface
        border_col = "#cbd5e1"    # Clean subtle slate border
        fg_dark = "#0f172a"       # Slate 900 high-contrast readable dark text
        fg_muted = "#475569"      # Slate 600 secondary text
        accent_blue = "#2563eb"   # Modern Royal Blue
        accent_hover = "#1d4ed8"  # Blue hover
        btn_bg = "#f8fafc"        # Bright button background
        btn_active = "#e2e8f0"    # Pressed button

        # Clean typography specifications
        font_main = ("Segoe UI", 9)
        font_bold = ("Segoe UI", 9, "bold")
        font_header = ("Segoe UI", 10, "bold")
        font_title = ("Segoe UI", 13, "bold")

        self.style.configure(".", background=bg_main, foreground=fg_dark, font=font_main)
        self.style.configure("TNotebook", background=bg_main, tabmargins=[4, 4, 4, 0])
        self.style.configure("TNotebook.Tab", background="#e2e8f0", foreground=fg_dark, padding=[14, 8], font=font_header)
        self.style.map("TNotebook.Tab", background=[("selected", bg_card), ("active", "#cbd5e1")], foreground=[("selected", accent_blue)])

        self.style.configure("TFrame", background=bg_main)
        self.style.configure("Card.TFrame", background=bg_card)
        self.style.configure("TLabel", background=bg_card, foreground=fg_dark, font=font_main)
        self.style.configure("Header.TLabel", background=bg_card, foreground=accent_blue, font=font_title)
        self.style.configure("Muted.TLabel", background=bg_card, foreground=fg_muted, font=font_main)
        self.style.configure("TLabelframe", background=bg_card, foreground=accent_blue)
        self.style.configure("TLabelframe.Label", background=bg_card, foreground=accent_blue, font=font_header)

        self.style.configure("TButton", background=btn_bg, foreground=fg_dark, bordercolor=border_col, borderwidth=1, padding=6, font=font_bold)
        self.style.map("TButton", background=[("active", btn_active), ("pressed", "#cbd5e1")])
        self.style.configure("Accent.TButton", background=accent_blue, foreground="#ffffff", font=font_bold)
        self.style.map("Accent.TButton", background=[("active", accent_hover), ("pressed", "#1e40af")])

        self.style.configure("TCombobox", fieldbackground=bg_card, background=btn_bg, foreground=fg_dark, font=font_main)
        self.style.configure("TEntry", fieldbackground=bg_card, foreground=fg_dark, font=font_main)

    def _build_interface(self):
        # 1. Header Toolbar (White Clean Surface)
        top_bar = tk.Frame(self, bg="#ffffff", highlightthickness=1, highlightbackground="#e2e8f0", padx=14, pady=10)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        tk.Label(top_bar, text="Character Outfit:", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#0f172a").pack(side=tk.LEFT, padx=(0, 6))
        self.outfit_combo = ttk.Combobox(
            top_bar, textvariable=self.outfit_var, values=sorted(list(self.available_outfits.keys())),
            state="readonly", width=16
        )
        self.outfit_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.outfit_combo.bind("<<ComboboxSelected>>", lambda e: self.on_outfit_changed())

        ttk.Button(top_bar, text="📂 Load Custom PNG...", command=self.open_custom_sprite).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(top_bar, text="Sequence Preset:", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#0f172a").pack(side=tk.LEFT, padx=(0, 6))
        self.preset_combo = ttk.Combobox(
            top_bar, textvariable=self.preset_var, values=list(self.custom_sequences.keys()),
            state="readonly", width=22
        )
        self.preset_combo.pack(side=tk.LEFT, padx=(0, 14))
        self.preset_combo.bind("<<ComboboxSelected>>", lambda e: self.on_preset_selected())

        tk.Label(top_bar, text="Theme / Backdrop:", font=("Segoe UI", 9), bg="#ffffff", fg="#475569").pack(side=tk.LEFT, padx=(0, 6))
        self.bg_combo = ttk.Combobox(
            top_bar, textvariable=self.terrain_var, values=list(TERRAIN_THEMES.keys()),
            state="readonly", width=18
        )
        self.bg_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.bg_combo.bind("<<ComboboxSelected>>", lambda e: self.redraw_all())

        # 2. Main Tabbed Workspaces
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=(8, 10))

        # Tab 1: Live Simulator
        self.tab_sim = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_sim, text="  🎮 Movement Simulator  ")
        self._build_tab_simulator(self.tab_sim)

        # Tab 2: Timeline Sequence Editor
        self.tab_seq = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_seq, text="  🎬 Timeline Editor  ")
        self._build_tab_timeline(self.tab_seq)

        # Tab 3: 56-Frame Matrix & Interactive Pixel Editor
        self.tab_mat = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_mat, text="  🎨 Frame Matrix & Pixel Editor  ")
        self._build_tab_matrix(self.tab_mat)

        # Tab 4: Dialogue Portrait Studio
        self.tab_port = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_port, text="  💬 Dialogue Studio  ")
        self._build_tab_portrait(self.tab_port)

        # Tab 5: Unified Character Mod Creator (Plug & Play)
        self.tab_creator = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_creator, text="  🌟 Character Creator (Plug & Play)  ")
        self._build_tab_creator(self.tab_creator)

        # Tab 6: Batch QA Linter
        self.tab_linter = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(self.tab_linter, text="  🩺 Batch QA Linter  ")
        self._build_tab_linter(self.tab_linter)

        # Keyboard shortcuts
        self.bind("<space>", lambda e: self.toggle_play())
        self.bind("<Right>", lambda e: self.step_next())
        self.bind("<Left>", lambda e: self.step_prev())

    # ---------------- TAB 1: SIMULATOR ----------------
    def _build_tab_simulator(self, parent):
        paned = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left_box = ttk.LabelFrame(paned, text="Stardew Spatial Movement Viewport", padding=8)
        paned.add(left_box, weight=3)

        self.canvas_split = ttk.Frame(left_box, style="Card.TFrame")
        self.canvas_split.pack(fill=tk.BOTH, expand=True)

        # Target (Artoria) Viewport
        self.target_frame = ttk.Frame(self.canvas_split, style="Card.TFrame")
        self.target_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
        self.lbl_target_title = ttk.Label(self.target_frame, text="Current Outfit (Artoria)", font=("Segoe UI", 10, "bold"), anchor="center")
        self.lbl_target_title.pack(side=tk.TOP, fill=tk.X, pady=(0, 4))
        self.target_canvas = tk.Canvas(self.target_frame, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1")
        self.target_canvas.pack(fill=tk.BOTH, expand=True)

        # Abigail Baseline Viewport
        self.abigail_frame = ttk.Frame(self.canvas_split, style="Card.TFrame")
        self.abigail_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
        ttk.Label(self.abigail_frame, text="Vanilla Baseline (Abigail)", font=("Segoe UI", 10, "bold"), anchor="center").pack(side=tk.TOP, fill=tk.X, pady=(0, 4))
        self.abigail_canvas = tk.Canvas(self.abigail_frame, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1")
        self.abigail_canvas.pack(fill=tk.BOTH, expand=True)

        # Playback Controls
        play_bar = ttk.Frame(left_box, style="Card.TFrame", padding=6)
        play_bar.pack(side=tk.TOP, fill=tk.X, pady=(6, 0))

        self.play_btn = ttk.Button(play_bar, text="⏸ Pause", style="Accent.TButton", command=self.toggle_play, width=10)
        self.play_btn.pack(side=tk.LEFT, padx=4)

        ttk.Button(play_bar, text="⏮ Prev", command=self.step_prev, width=8).pack(side=tk.LEFT, padx=2)
        ttk.Button(play_bar, text="Next ⏭", command=self.step_next, width=8).pack(side=tk.LEFT, padx=2)

        ttk.Label(play_bar, text="Speed:").pack(side=tk.LEFT, padx=(14, 4))
        self.speed_slider = ttk.Scale(play_bar, from_=35, to=400, variable=self.speed_var, orient=tk.HORIZONTAL, length=120)
        self.speed_slider.pack(side=tk.LEFT, padx=2)
        self.lbl_speed_val = ttk.Label(play_bar, text="175 ms", width=6)
        self.lbl_speed_val.pack(side=tk.LEFT, padx=(2, 10))
        self.speed_slider.configure(command=lambda v: self.lbl_speed_val.configure(text=f"{int(float(v))} ms"))

        ttk.Label(play_bar, text="Zoom:").pack(side=tk.LEFT, padx=(8, 4))
        self.zoom_slider = ttk.Scale(play_bar, from_=3, to=16, variable=self.zoom_var, orient=tk.HORIZONTAL, length=100)
        self.zoom_slider.pack(side=tk.LEFT, padx=2)
        self.lbl_zoom_val = ttk.Label(play_bar, text="8x", width=4)
        self.lbl_zoom_val.pack(side=tk.LEFT, padx=2)
        self.zoom_slider.configure(command=self._on_zoom_changed)

        # Right: Overlays & Diagnostics
        right_box = ttk.Frame(paned, padding=4)
        paned.add(right_box, weight=2)

        ov_box = ttk.LabelFrame(right_box, text="Visual Guides & Diagnostic Overlays", padding=8)
        ov_box.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        ttk.Checkbutton(ov_box, text="🔴 Ground Baseline (y=32)", variable=self.show_ground_var, command=self.redraw_all).grid(row=0, column=0, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="🔵 Head Level Bob (y=5/6)", variable=self.show_head_var, command=self.redraw_all).grid(row=0, column=1, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="🟡 Center Axis (x=8)", variable=self.show_center_var, command=self.redraw_all).grid(row=1, column=0, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="🟩 Bounding Box Outline", variable=self.show_bbox_var, command=self.redraw_all).grid(row=1, column=1, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="👥 Abigail Dual Comparison", variable=self.show_abigail_var, command=self._toggle_abigail).grid(row=2, column=0, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="🌘 Drop Shadow (y=30)", variable=self.show_shadow_var, command=self.redraw_all).grid(row=2, column=1, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="👻 Onion Skinning (Ghost N±1)", variable=self.show_onion_var, command=self.redraw_all).grid(row=3, column=0, sticky="w", padx=4, pady=2)
        ttk.Checkbutton(ov_box, text="🔄 Ping-Pong Loop Mode", variable=self.ping_pong_var).grid(row=3, column=1, sticky="w", padx=4, pady=2)

        diag_box = ttk.LabelFrame(right_box, text="Real-Time Stardew Quality Metrics", padding=8)
        diag_box.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        self.lbl_m_seq = ttk.Label(diag_box, text="Sequence: Walk Up (North) [8, 9, 10, 11]", font=("Segoe UI", 9, "bold"))
        self.lbl_m_seq.pack(anchor="w")

        self.lbl_m_frame = ttk.Label(diag_box, text="Current Frame: 8 (Row 2, Col 0)")
        self.lbl_m_frame.pack(anchor="w")

        self.lbl_m_bbox = ttk.Label(diag_box, text="Bounding Box: (0, 5, 15, 32)")
        self.lbl_m_bbox.pack(anchor="w")

        self.lbl_m_size = ttk.Label(diag_box, text="Sprite Dimensions: 15w × 27h px")
        self.lbl_m_size.pack(anchor="w")

        self.lbl_m_ground = ttk.Label(diag_box, text="Ground Contact: y=32 ✓ (Grounded)", foreground="#16a34a", font=("Segoe UI", 9, "bold"))
        self.lbl_m_ground.pack(anchor="w")

        self.lbl_m_bob = ttk.Label(diag_box, text="Stride Bob: Standing Pass (27px)", foreground="#2563eb")
        self.lbl_m_bob.pack(anchor="w")

        self.lbl_m_status = ttk.Label(diag_box, text="Status: ✓ 100% Abigail Baseline Compliant", font=("Segoe UI", 9, "bold"), foreground="#16a34a")
        self.lbl_m_status.pack(anchor="w", pady=(6, 0))

        # Quick Export
        exp_box = ttk.LabelFrame(right_box, text="Export & Asset Creation", padding=8)
        exp_box.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        ttk.Button(exp_box, text="💾 Export Sequence as Animated GIF...", style="Accent.TButton", command=self.export_animated_gif).pack(fill=tk.X, pady=3)
        ttk.Button(exp_box, text="🖼 Export Sequence as Sprite Strip PNG...", command=self.export_sprite_strip).pack(fill=tk.X, pady=3)

    def _on_zoom_changed(self, v):
        self.lbl_zoom_val.configure(text=f"{int(float(v))}x")
        self.redraw_all()

    def _toggle_abigail(self):
        if self.show_abigail_var.get():
            self.abigail_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
        else:
            self.abigail_frame.pack_forget()
        self.redraw_all()

    # ---------------- TAB 2: TIMELINE EDITOR ----------------
    def _build_tab_timeline(self, parent):
        top_ctrl = ttk.LabelFrame(parent, text="Sequence Authoring & Preset Management", padding=8)
        top_ctrl.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        row1 = ttk.Frame(top_ctrl, style="Card.TFrame")
        row1.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(row1, text="Active Frame Chain:").pack(side=tk.LEFT, padx=(0, 6))
        self.seq_entry_var = tk.StringVar(value="8, 9, 10, 11")
        self.seq_entry = ttk.Entry(row1, textvariable=self.seq_entry_var, width=40)
        self.seq_entry.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(row1, text="Apply Sequence", style="Accent.TButton", command=self._apply_typed_sequence).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="Save Preset...", command=self._save_preset_dialog).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="Delete Preset", command=self._delete_preset).pack(side=tk.LEFT, padx=4)

        row2 = ttk.Frame(top_ctrl, style="Card.TFrame")
        row2.pack(fill=tk.X, pady=(4, 0))

        ttk.Button(row2, text="➕ Add Frame", command=self._timeline_add_frame_dialog).pack(side=tk.LEFT, padx=3)
        ttk.Button(row2, text="➖ Remove Selected", command=self._timeline_remove_selected).pack(side=tk.LEFT, padx=3)
        ttk.Button(row2, text="⬅ Move Left", command=self._timeline_move_left).pack(side=tk.LEFT, padx=3)
        ttk.Button(row2, text="Move Right ➡", command=self._timeline_move_right).pack(side=tk.LEFT, padx=3)
        ttk.Button(row2, text="🔄 Reverse", command=self._timeline_reverse).pack(side=tk.LEFT, padx=3)
        ttk.Button(row2, text="🧹 Clear", command=self._timeline_clear).pack(side=tk.LEFT, padx=3)

        strip_box = ttk.LabelFrame(parent, text="Visual Timeline Strip (Click thumbnail to inspect/jump)", padding=8)
        strip_box.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.timeline_canvas = tk.Canvas(strip_box, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1", height=260)
        self.timeline_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.timeline_canvas.bind("<Button-1>", self._on_timeline_click)

    def _render_timeline_strip(self):
        self.timeline_canvas.delete("all")
        if not self.current_sheet_image or not self.active_sequence:
            return

        card_w = 75
        card_h = 135
        pad = 12
        total_w = len(self.active_sequence) * (card_w + pad) + pad

        self.timeline_canvas.configure(scrollregion=(0, 0, total_w, card_h + 40))
        self.timeline_photos = []

        for idx, frame_no in enumerate(self.active_sequence):
            x = pad + idx * (card_w + pad)
            y = 15

            is_active = (idx == self.anim_step)
            is_selected = (idx == self.selected_timeline_index)
            border_col = "#2563eb" if is_active else ("#f59e0b" if is_selected else "#cbd5e1")
            bg_col = "#eff6ff" if is_active else "#f8fafc"

            self.timeline_canvas.create_rectangle(x, y, x + card_w, y + card_h, fill=bg_col, outline=border_col, width=2 if (is_active or is_selected) else 1)

            col = frame_no % 4
            row = frame_no // 4
            if col * 16 + 16 <= self.current_sheet_image.width and row * 32 + 32 <= self.current_sheet_image.height:
                cell = self.current_sheet_image.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
                thumb = cell.resize((48, 96), Image.Resampling.NEAREST)
                photo = ImageTk.PhotoImage(thumb)
                self.timeline_photos.append(photo)
                self.timeline_canvas.create_image(x + (card_w - 48)//2, y + 6, anchor="nw", image=photo)

            role_text = FRAME_ROLES.get(frame_no, f"Pose {frame_no}")
            self.timeline_canvas.create_text(x + card_w // 2, y + 108, text=f"F{frame_no}", fill="#0f172a", font=("Segoe UI", 9, "bold"))
            self.timeline_canvas.create_text(x + card_w // 2, y + 122, text=f"Step #{idx+1}", fill="#2563eb" if is_active else "#64748b", font=("Segoe UI", 7))

    def _on_timeline_click(self, event):
        card_w = 75
        pad = 12
        x = event.x - pad
        if x >= 0:
            idx = x // (card_w + pad)
            if idx < len(self.active_sequence):
                self.selected_timeline_index = int(idx)
                self.anim_step = int(idx)
                self.is_playing = False
                self.play_btn.configure(text="▶ Play")
                self.redraw_all()

    def _apply_typed_sequence(self):
        text = self.seq_entry_var.get()
        try:
            tokens = [int(t.strip()) for t in text.replace(",", " ").split() if t.strip()]
            if tokens and all(0 <= t < 56 for t in tokens):
                self.active_sequence = tokens
                self.anim_step = 0
                self.redraw_all()
            else:
                messagebox.showerror("Invalid Sequence", "Frames must be integers between 0 and 55.")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter comma or space-separated frame indices.")

    def _save_preset_dialog(self):
        name = filedialog.asksaveasfilename(title="Save Custom Sequence Name", defaultextension=".json")
        if name:
            p_name = Path(name).stem
            self.custom_sequences[p_name] = list(self.active_sequence)
            self.preset_combo.configure(values=list(self.custom_sequences.keys()))
            self.preset_var.set(p_name)
            messagebox.showinfo("Saved", f"Sequence saved as '{p_name}'.")

    def _delete_preset(self):
        cur = self.preset_var.get()
        if cur in BUILTIN_SEQUENCES:
            messagebox.showwarning("Cannot Delete", "Built-in presets cannot be deleted.")
            return
        if cur in self.custom_sequences:
            del self.custom_sequences[cur]
            self.preset_combo.configure(values=list(self.custom_sequences.keys()))
            self.preset_var.set("Walk Up (North)")
            self.on_preset_selected()

    def _timeline_add_frame_dialog(self):
        val = tk.simpledialog.askinteger("Add Frame", "Enter frame index (0 - 55):", parent=self, minvalue=0, maxvalue=55)
        if val is not None:
            self.active_sequence.append(val)
            self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
            self.redraw_all()

    def _timeline_remove_selected(self):
        if self.active_sequence and 0 <= self.selected_timeline_index < len(self.active_sequence):
            self.active_sequence.pop(self.selected_timeline_index)
            if not self.active_sequence:
                self.active_sequence = [0]
            self.selected_timeline_index = max(0, self.selected_timeline_index - 1)
            self.anim_step = 0
            self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
            self.redraw_all()

    def _timeline_move_left(self):
        idx = self.selected_timeline_index
        if idx > 0 and idx < len(self.active_sequence):
            self.active_sequence[idx - 1], self.active_sequence[idx] = self.active_sequence[idx], self.active_sequence[idx - 1]
            self.selected_timeline_index -= 1
            self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
            self.redraw_all()

    def _timeline_move_right(self):
        idx = self.selected_timeline_index
        if idx >= 0 and idx < len(self.active_sequence) - 1:
            self.active_sequence[idx + 1], self.active_sequence[idx] = self.active_sequence[idx], self.active_sequence[idx + 1]
            self.selected_timeline_index += 1
            self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
            self.redraw_all()

    def _timeline_reverse(self):
        self.active_sequence.reverse()
        self.anim_step = 0
        self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
        self.redraw_all()

    def _timeline_clear(self):
        self.active_sequence = [0]
        self.anim_step = 0
        self.seq_entry_var.set("0")
        self.redraw_all()

    # ---------------- TAB 3: FRAME MATRIX & INTERACTIVE PIXEL EDITOR ----------------
    def _build_tab_matrix(self, parent):
        paned = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # 1. Left Matrix with Scrollbar
        left_box = ttk.LabelFrame(paned, text="Full 64x448 Master Sheet Matrix (Scroll to view all 56 frames)", padding=8)
        paned.add(left_box, weight=2)

        matrix_frame = ttk.Frame(left_box, style="Card.TFrame")
        matrix_frame.pack(fill=tk.BOTH, expand=True)

        self.matrix_canvas = tk.Canvas(
            matrix_frame, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1",
            yscrollincrement="10"
        )
        self.matrix_v_scroll = tk.Scrollbar(
            matrix_frame, orient=tk.VERTICAL, command=self.matrix_canvas.yview, width=18
        )
        self.matrix_canvas.configure(yscrollcommand=self.matrix_v_scroll.set)

        self.matrix_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.matrix_v_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.matrix_canvas.bind("<Button-1>", self._on_matrix_cell_click)
        self.matrix_canvas.bind("<Enter>", lambda e: self.matrix_canvas.bind_all("<MouseWheel>", self._on_matrix_mousewheel))
        self.matrix_canvas.bind("<Leave>", lambda e: self.matrix_canvas.unbind_all("<MouseWheel>"))
        self.matrix_canvas.bind("<Button-4>", self._on_matrix_mousewheel)
        self.matrix_canvas.bind("<Button-5>", self._on_matrix_mousewheel)

        # 2. Right Interactive Pixel Art Editor & Retoucher
        right_box = ttk.LabelFrame(paned, text="Interactive Frame Pixel Art Editor & Retoucher", padding=8)
        paned.add(right_box, weight=3)

        top_info = ttk.Frame(right_box, style="Card.TFrame")
        top_info.pack(fill=tk.X, pady=(0, 4))

        self.lbl_mat_cell = ttk.Label(top_info, text="Editing: Frame 0 (Down Idle)", font=("Segoe UI", 10, "bold"), foreground="#2563eb")
        self.lbl_mat_cell.pack(side=tk.LEFT)

        self.lbl_mat_h = ttk.Label(top_info, text="Size: 14w × 27h px (bottom=32)", font=("Segoe UI", 9))
        self.lbl_mat_h.pack(side=tk.RIGHT)

        # Tool selection bar (Pencil, Eraser, Eyedropper, Palette)
        tools_bar = ttk.Frame(right_box, style="Card.TFrame", padding=4)
        tools_bar.pack(fill=tk.X, pady=(0, 6))

        self.edit_tool_var = tk.StringVar(value="pencil")
        self.current_draw_color = (246, 196, 69, 255) # Default gold

        ttk.Radiobutton(tools_bar, text="✏️ Pencil", variable=self.edit_tool_var, value="pencil").pack(side=tk.LEFT, padx=3)
        ttk.Radiobutton(tools_bar, text="🧼 Eraser", variable=self.edit_tool_var, value="eraser").pack(side=tk.LEFT, padx=3)
        ttk.Radiobutton(tools_bar, text="💧 Eyedropper", variable=self.edit_tool_var, value="eyedropper").pack(side=tk.LEFT, padx=3)

        ttk.Label(tools_bar, text="Color:").pack(side=tk.LEFT, padx=(10, 3))
        self.btn_color_preview = tk.Button(tools_bar, bg="#f6c445", width=3, relief="groove", command=self._pick_custom_color)
        self.btn_color_preview.pack(side=tk.LEFT, padx=2)

        # Preset palette swatches
        swatches = [
            ("#f6c445", (246, 196, 69, 255)),   # Gold
            ("#ffdfc4", (255, 223, 196, 255)),  # Peach skin
            ("#2563eb", (37, 99, 235, 255)),    # Blue
            ("#ffffff", (255, 255, 255, 255)),  # White
            ("#1e293b", (30, 41, 59, 255)),     # Dark outline
            ("#10b981", (16, 185, 129, 255)),   # Emerald eyes
        ]
        for hex_col, rgba_val in swatches:
            tk.Button(
                tools_bar, bg=hex_col, width=2, relief="flat",
                command=lambda c=rgba_val, h=hex_col: self._set_draw_color(c, h)
            ).pack(side=tk.LEFT, padx=1)

        # Editor Workspace: Pixel Canvas (Left) + Action Buttons (Right)
        editor_body = ttk.Frame(right_box, style="Card.TFrame")
        editor_body.pack(fill=tk.BOTH, expand=True)

        # Interactive Pixel Canvas (16x32 @ 12x zoom = 192x384)
        canvas_card = ttk.Frame(editor_body, style="Card.TFrame")
        canvas_card.pack(side=tk.LEFT, padx=(0, 10))

        self.pixel_canvas_zoom = 12
        self.pixel_editor_canvas = tk.Canvas(
            canvas_card, width=16 * self.pixel_canvas_zoom, height=32 * self.pixel_canvas_zoom,
            bg="#f8fafc", highlightthickness=1, highlightbackground="#cbd5e1"
        )
        self.pixel_editor_canvas.pack(side=tk.TOP, pady=4)
        self.pixel_editor_canvas.bind("<Button-1>", self._on_pixel_canvas_click)
        self.pixel_editor_canvas.bind("<B1-Motion>", self._on_pixel_canvas_drag)

        ttk.Label(canvas_card, text="Click/Drag to Draw or Erase", font=("Segoe UI", 8), foreground="#64748b").pack()

        # Side Tools Column
        actions_col = ttk.Frame(editor_body, style="Card.TFrame")
        actions_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ttk.Label(actions_col, text="1-Click Precision Actions:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        ttk.Button(actions_col, text="⚓ Snap Feet to Baseline (y=32)", command=self._tool_snap_to_ground).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="✨ Auto-Defringe Stray Pixels", command=self._tool_auto_defringe).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="🧹 Clear Entire Frame", command=self._tool_clear_frame).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="↩ Undo Pixel Edit", command=self._tool_undo).pack(fill=tk.X, pady=2)

        ttk.Separator(actions_col, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)

        ttk.Button(actions_col, text="➕ Append to Sequence Chain", command=self._append_selected_matrix_cell).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="🔍 Isolate & Test Frame", command=self._isolate_selected_matrix_cell).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="💾 Export Frame PNG...", command=self._export_matrix_cell_png).pack(fill=tk.X, pady=2)
        ttk.Button(actions_col, text="💾 Save Sprite Sheet to Disk...", style="Accent.TButton", command=self._save_modified_sheet).pack(fill=tk.X, pady=6)

    def _on_matrix_mousewheel(self, event):
        if hasattr(event, "num") and event.num == 4:
            self.matrix_canvas.yview_scroll(-3, "units")
        elif hasattr(event, "num") and event.num == 5:
            self.matrix_canvas.yview_scroll(3, "units")
        elif hasattr(event, "delta") and event.delta:
            self.matrix_canvas.yview_scroll(int(-1 * (event.delta / 120) * 3), "units")

    def _set_draw_color(self, rgba_val, hex_col):
        self.current_draw_color = rgba_val
        self.btn_color_preview.configure(bg=hex_col)

    def _pick_custom_color(self):
        from tkinter import colorchooser
        col = colorchooser.askcolor(title="Choose Drawing Color")
        if col and col[0]:
            r, g, b = [int(x) for x in col[0]]
            self._set_draw_color((r, g, b, 255), col[1])

    def _render_matrix_grid(self):
        self.matrix_canvas.delete("all")
        if not self.current_sheet_image:
            return

        scale = 3
        cw = 16 * scale
        ch = 32 * scale
        sw = 4 * cw
        sh = 14 * ch

        self.matrix_canvas.configure(scrollregion=(0, 0, sw + 30, sh + 30))
        resized = self.current_sheet_image.resize((sw, sh), Image.Resampling.NEAREST)
        self.matrix_photo = ImageTk.PhotoImage(resized)
        self.matrix_canvas.create_image(15, 15, anchor="nw", image=self.matrix_photo)

        for r in range(14):
            for c in range(4):
                idx = r * 4 + c
                x1 = 15 + c * cw
                y1 = 15 + r * ch
                x2 = x1 + cw
                y2 = y1 + ch

                is_curr = (idx == self.active_sequence[self.anim_step % len(self.active_sequence)])
                is_sel = (idx == self.selected_matrix_frame)

                border = "#2563eb" if is_curr else ("#f59e0b" if is_sel else "#cbd5e1")
                self.matrix_canvas.create_rectangle(x1, y1, x2, y2, outline=border, width=2 if (is_curr or is_sel) else 1)
                self.matrix_canvas.create_text(x1 + 3, y1 + 3, text=str(idx), fill="#64748b", anchor="nw", font=("Segoe UI", 7))

        self._render_pixel_editor_canvas()

    def _render_pixel_editor_canvas(self):
        if not hasattr(self, "pixel_editor_canvas") or not self.current_sheet_image:
            return

        self.pixel_editor_canvas.delete("all")
        idx = self.selected_matrix_frame
        col = idx % 4
        row = idx // 4
        cell = self.current_sheet_image.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
        z = self.pixel_canvas_zoom

        # Draw checkerboard background
        for y in range(32):
            for x in range(16):
                bg = "#f1f5f9" if ((x + y) % 2 == 0) else "#ffffff"
                self.pixel_editor_canvas.create_rectangle(x * z, y * z, (x + 1) * z, (y + 1) * z, fill=bg, outline="")

        # Draw pixels
        for y in range(32):
            for x in range(16):
                r, g, b, a = cell.getpixel((x, y))
                if a > 0:
                    hex_c = f"#{r:02x}{g:02x}{b:02x}"
                    self.pixel_editor_canvas.create_rectangle(x * z, y * z, (x + 1) * z, (y + 1) * z, fill=hex_c, outline="")

        # Draw pixel grid lines
        for x in range(17):
            self.pixel_editor_canvas.create_line(x * z, 0, x * z, 32 * z, fill="#e2e8f0", width=1)
        for y in range(33):
            self.pixel_editor_canvas.create_line(0, y * z, 16 * z, y * z, fill="#e2e8f0", width=1)

        # Ground reference line at y=32
        self.pixel_editor_canvas.create_line(0, 32 * z - 1, 16 * z, 32 * z - 1, fill="#ef4444", width=2)

    def _on_pixel_canvas_click(self, event):
        self._apply_pixel_canvas_stroke(event.x, event.y, push_undo=True)

    def _on_pixel_canvas_drag(self, event):
        self._apply_pixel_canvas_stroke(event.x, event.y, push_undo=False)

    def _apply_pixel_canvas_stroke(self, ex, ey, push_undo=False):
        z = self.pixel_canvas_zoom
        px = ex // z
        py = ey // z
        if not (0 <= px < 16 and 0 <= py < 32):
            return

        idx = self.selected_matrix_frame
        col = idx % 4
        row = idx // 4

        sheet_x = col * 16 + px
        sheet_y = row * 32 + py

        tool = self.edit_tool_var.get()
        if tool == "eyedropper":
            cur_color = self.current_sheet_image.getpixel((sheet_x, sheet_y))
            if cur_color[3] > 0:
                hex_c = f"#{cur_color[0]:02x}{cur_color[1]:02x}{cur_color[2]:02x}"
                self._set_draw_color(cur_color, hex_c)
            return

        if push_undo:
            self.undo_stack.append(self.current_sheet_image.copy())

        if tool == "pencil":
            self.current_sheet_image.putpixel((sheet_x, sheet_y), self.current_draw_color)
        elif tool == "eraser":
            self.current_sheet_image.putpixel((sheet_x, sheet_y), (0, 0, 0, 0))

        self._render_pixel_editor_canvas()
        self._update_matrix_inspector_info(idx)
        self.redraw_all()

    def _on_matrix_cell_click(self, event):
        scale = 3
        cw = 16 * scale
        ch = 32 * scale
        x = self.matrix_canvas.canvasx(event.x) - 15
        y = self.matrix_canvas.canvasy(event.y) - 15
        if 0 <= x < 4 * cw and 0 <= y < 14 * ch:
            c = int(x // cw)
            r = int(y // ch)
            idx = int(r * 4 + c)
            if idx < 56:
                self.selected_matrix_frame = idx
                self._update_matrix_inspector_info(idx)
                self._render_matrix_grid()

    def _update_matrix_inspector_info(self, idx):
        role = FRAME_ROLES.get(idx, "Semantic Fallback")
        self.lbl_mat_cell.configure(text=f"Editing: Frame {idx} ({role})")

        cell = self._extract_frame(self.current_sheet_image, idx)
        bbox = cell.getbbox()
        if bbox:
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
            self.lbl_mat_h.configure(text=f"Size: {w}w × {h}h px (bottom={bbox[3]})")
        else:
            self.lbl_mat_h.configure(text="Size: 0x0 px (Empty)")

    def _tool_clear_frame(self):
        if not self.current_sheet_image:
            return
        idx = self.selected_matrix_frame
        col = idx % 4
        row = idx // 4
        self.undo_stack.append(self.current_sheet_image.copy())
        blank = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
        self.current_sheet_image.paste(blank, (col * 16, row * 32))
        self._render_matrix_grid()
        self.redraw_all()

    def _tool_snap_to_ground(self):
        if not self.current_sheet_image:
            return
        idx = self.selected_matrix_frame
        col = idx % 4
        row = idx // 4
        cell = self.current_sheet_image.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
        bbox = cell.getbbox()
        if not bbox:
            return

        self.undo_stack.append(self.current_sheet_image.copy())
        shift = 32 - bbox[3]
        if shift != 0:
            new_cell = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
            new_cell.alpha_composite(cell, (0, shift))
            blank = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
            self.current_sheet_image.paste(blank, (col * 16, row * 32))
            self.current_sheet_image.alpha_composite(new_cell, (col * 16, row * 32))
            self._render_matrix_grid()
            self.redraw_all()
            messagebox.showinfo("Snapped", f"Frame {idx} bottom anchored to y=32 (shifted by {shift}px).")

    def _tool_auto_defringe(self):
        if not self.current_sheet_image:
            return
        idx = self.selected_matrix_frame
        col = idx % 4
        row = idx // 4
        cell = self.current_sheet_image.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
        self.undo_stack.append(self.current_sheet_image.copy())

        arr = list(cell.getdata())
        cleaned = []
        for r, g, b, a in arr:
            if a < 64 or ((r > 230 and g > 230 and b > 230) and a < 180):
                cleaned.append((0, 0, 0, 0))
            else:
                cleaned.append((r, g, b, a))
        new_cell = Image.new("RGBA", (16, 32))
        new_cell.putdata(cleaned)

        blank = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
        self.current_sheet_image.paste(blank, (col * 16, row * 32))
        self.current_sheet_image.alpha_composite(new_cell, (col * 16, row * 32))
        self._render_matrix_grid()
        self.redraw_all()
        messagebox.showinfo("Defringed", f"Frame {idx} stray boundary pixels cleaned.")

    def _tool_undo(self):
        if self.undo_stack:
            self.current_sheet_image = self.undo_stack.pop()
            self._update_matrix_inspector_info(self.selected_matrix_frame)
            self.redraw_all()
            messagebox.showinfo("Undo", "Restored previous sheet state.")
        else:
            messagebox.showwarning("Undo", "Undo history is empty.")

    def _append_selected_matrix_cell(self):
        self.active_sequence.append(self.selected_matrix_frame)
        self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
        self.redraw_all()

    def _isolate_selected_matrix_cell(self):
        self.active_sequence = [self.selected_matrix_frame]
        self.anim_step = 0
        self.seq_entry_var.set(str(self.selected_matrix_frame))
        self.redraw_all()
        self.notebook.select(self.tab_sim)

    def _export_matrix_cell_png(self):
        if not self.current_sheet_image:
            return
        cell = self._extract_frame(self.current_sheet_image, self.selected_matrix_frame)
        p = filedialog.asksaveasfilename(title=f"Export Frame {self.selected_matrix_frame}", defaultextension=".png", initialfile=f"frame_{self.selected_matrix_frame}.png")
        if p:
            cell.save(p, format="PNG")
            messagebox.showinfo("Exported", f"Saved to {p}")

    def _save_modified_sheet(self):
        if not self.current_sheet_image:
            return
        p = filedialog.asksaveasfilename(title="Save Modified Sprite Sheet PNG", defaultextension=".png", initialfile=f"{self.outfit_var.get()}.png")
        if p:
            self.current_sheet_image.save(p, format="PNG")
            messagebox.showinfo("Saved", f"Saved sprite sheet to {p}")

    # ---------------- TAB 4: PORTRAIT STUDIO & PIXEL EDITOR ----------------
    def _build_tab_portrait(self, parent):
        paned = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # 1. Left: Live Dialogue Box Mockup & Expression Presets
        left_box = ttk.LabelFrame(paned, text="Stardew Valley Dialogue Box Live Mockup", padding=8)
        paned.add(left_box, weight=3)

        self.dialogue_canvas = tk.Canvas(left_box, bg="#ffffff", highlightthickness=1, highlightbackground="#cbd5e1", height=260)
        self.dialogue_canvas.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        expr_bar = ttk.LabelFrame(left_box, text="Switch Expression Preset", padding=6)
        expr_bar.pack(fill=tk.X)

        btn_grid = ttk.Frame(expr_bar, style="Card.TFrame")
        btn_grid.pack(fill=tk.X)

        for idx, (name, expr_idx, text) in enumerate(PORTRAIT_EXPRESSIONS):
            col = idx % 3
            row = idx // 3
            btn = ttk.Button(
                btn_grid, text=f"Expr {expr_idx}: {name}",
                command=lambda i=expr_idx: self._select_portrait_expression(i)
            )
            btn.grid(row=row, column=col, padx=3, pady=2, sticky="ew")
            btn_grid.columnconfigure(col, weight=1)

        # 2. Right: Interactive 64x64 Portrait Pixel Art Editor
        right_box = ttk.LabelFrame(paned, text="Interactive 64x64 Portrait Pixel Art Editor & Retoucher", padding=8)
        paned.add(right_box, weight=3)

        top_info = ttk.Frame(right_box, style="Card.TFrame")
        top_info.pack(fill=tk.X, pady=(0, 4))

        self.lbl_port_name = ttk.Label(top_info, text="Editing: Expression 0 (Neutral)", font=("Segoe UI", 10, "bold"), foreground="#2563eb")
        self.lbl_port_name.pack(side=tk.LEFT)

        self.lbl_port_halo = ttk.Label(top_info, text="Halo: 0 px (Clean)", foreground="#16a34a", font=("Segoe UI", 9, "bold"))
        self.lbl_port_halo.pack(side=tk.RIGHT)

        # Tools Bar
        port_tools_bar = ttk.Frame(right_box, style="Card.TFrame", padding=4)
        port_tools_bar.pack(fill=tk.X, pady=(0, 6))

        self.port_edit_tool_var = tk.StringVar(value="pencil")
        self.current_port_color = (246, 196, 69, 255) # Default gold

        ttk.Radiobutton(port_tools_bar, text="✏️ Pencil", variable=self.port_edit_tool_var, value="pencil").pack(side=tk.LEFT, padx=3)
        ttk.Radiobutton(port_tools_bar, text="🧼 Eraser", variable=self.port_edit_tool_var, value="eraser").pack(side=tk.LEFT, padx=3)
        ttk.Radiobutton(port_tools_bar, text="💧 Eyedropper", variable=self.port_edit_tool_var, value="eyedropper").pack(side=tk.LEFT, padx=3)

        ttk.Label(port_tools_bar, text="Color:").pack(side=tk.LEFT, padx=(8, 2))
        self.btn_port_color_preview = tk.Button(port_tools_bar, bg="#f6c445", width=3, relief="groove", command=self._pick_custom_portrait_color)
        self.btn_port_color_preview.pack(side=tk.LEFT, padx=2)

        # Portrait Swatches
        port_swatches = [
            ("#f6c445", (246, 196, 69, 255)),   # Gold hair
            ("#b8860b", (184, 134, 11, 255)),   # Dark gold shadow
            ("#ffdfc4", (255, 223, 196, 255)),  # Peach skin
            ("#d49b70", (212, 155, 112, 255)),  # Skin shadow
            ("#2563eb", (37, 99, 235, 255)),    # Blue ribbon
            ("#ffffff", (255, 255, 255, 255)),  # White collar
            ("#1e293b", (30, 41, 59, 255)),     # Dark outline
            ("#10b981", (16, 185, 129, 255)),   # Emerald eyes
            ("#f472b6", (244, 114, 182, 255)),  # Blush pink
        ]
        for hex_col, rgba_val in port_swatches:
            tk.Button(
                port_tools_bar, bg=hex_col, width=2, relief="flat",
                command=lambda c=rgba_val, h=hex_col: self._set_port_draw_color(c, h)
            ).pack(side=tk.LEFT, padx=1)

        # Portrait Editor Body
        port_editor_body = ttk.Frame(right_box, style="Card.TFrame")
        port_editor_body.pack(fill=tk.BOTH, expand=True)

        # Interactive 64x64 Canvas (5x zoom = 320x320)
        port_canvas_card = ttk.Frame(port_editor_body, style="Card.TFrame")
        port_canvas_card.pack(side=tk.LEFT, padx=(0, 10))

        self.port_canvas_zoom = 5
        self.port_editor_canvas = tk.Canvas(
            port_canvas_card, width=64 * self.port_canvas_zoom, height=64 * self.port_canvas_zoom,
            bg="#f8fafc", highlightthickness=1, highlightbackground="#cbd5e1"
        )
        self.port_editor_canvas.pack(side=tk.TOP, pady=2)
        self.port_editor_canvas.bind("<Button-1>", self._on_port_canvas_click)
        self.port_editor_canvas.bind("<B1-Motion>", self._on_port_canvas_drag)

        ttk.Label(port_canvas_card, text="Click/Drag to Draw or Erase on 64x64 Portrait", font=("Segoe UI", 8), foreground="#64748b").pack()

        # Side Actions Column
        port_actions = ttk.Frame(port_editor_body, style="Card.TFrame")
        port_actions.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ttk.Label(port_actions, text="Precision Actions:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        ttk.Button(port_actions, text="✨ Auto-Defringe Portrait", command=self._tool_auto_defringe_portrait).pack(fill=tk.X, pady=2)
        ttk.Button(port_actions, text="🧹 Clear Expression Cell", command=self._tool_clear_portrait_cell).pack(fill=tk.X, pady=2)
        ttk.Button(port_actions, text="↩ Undo Portrait Edit", command=self._tool_undo_portrait).pack(fill=tk.X, pady=2)

        ttk.Separator(port_actions, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)

        ttk.Button(port_actions, text="💾 Export 64x64 PNG...", command=self._export_portrait_cell_png).pack(fill=tk.X, pady=2)
        ttk.Button(port_actions, text="💾 Save Portrait Sheet...", style="Accent.TButton", command=self._save_modified_portrait_sheet).pack(fill=tk.X, pady=6)

    def _set_port_draw_color(self, rgba_val, hex_col):
        self.current_port_color = rgba_val
        self.btn_port_color_preview.configure(bg=hex_col)

    def _pick_custom_portrait_color(self):
        from tkinter import colorchooser
        col = colorchooser.askcolor(title="Choose Portrait Drawing Color")
        if col and col[0]:
            r, g, b = [int(x) for x in col[0]]
            self._set_port_draw_color((r, g, b, 255), col[1])

    def _render_portrait_pixel_editor(self):
        if not hasattr(self, "port_editor_canvas") or not self.current_portrait_image:
            return

        self.port_editor_canvas.delete("all")
        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        if col * 64 + 64 > self.current_portrait_image.width or row * 64 + 64 > self.current_portrait_image.height:
            return

        cell = self.current_portrait_image.crop((col * 64, row * 64, col * 64 + 64, row * 64 + 64))
        z = self.port_canvas_zoom

        # Draw checkerboard background
        for y in range(0, 64, 4):
            for x in range(0, 64, 4):
                bg = "#f1f5f9" if (((x // 4) + (y // 4)) % 2 == 0) else "#ffffff"
                self.port_editor_canvas.create_rectangle(x * z, y * z, (x + 4) * z, (y + 4) * z, fill=bg, outline="")

        # Draw pixels
        for y in range(64):
            for x in range(64):
                r, g, b, a = cell.getpixel((x, y))
                if a > 0:
                    hex_c = f"#{r:02x}{g:02x}{b:02x}"
                    self.port_editor_canvas.create_rectangle(x * z, y * z, (x + 1) * z, (y + 1) * z, fill=hex_c, outline="")

        # Draw fine grid lines every 8 pixels
        for i in range(0, 65, 8):
            self.port_editor_canvas.create_line(i * z, 0, i * z, 64 * z, fill="#cbd5e1", width=1)
            self.port_editor_canvas.create_line(0, i * z, 64 * z, i * z, fill="#cbd5e1", width=1)

    def _on_port_canvas_click(self, event):
        self._apply_port_canvas_stroke(event.x, event.y, push_undo=True)

    def _on_port_canvas_drag(self, event):
        self._apply_port_canvas_stroke(event.x, event.y, push_undo=False)

    def _apply_port_canvas_stroke(self, ex, ey, push_undo=False):
        z = self.port_canvas_zoom
        px = ex // z
        py = ey // z
        if not (0 <= px < 64 and 0 <= py < 64):
            return

        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        sheet_x = col * 64 + px
        sheet_y = row * 64 + py

        tool = self.port_edit_tool_var.get()
        if tool == "eyedropper":
            cur_color = self.current_portrait_image.getpixel((sheet_x, sheet_y))
            if cur_color[3] > 0:
                hex_c = f"#{cur_color[0]:02x}{cur_color[1]:02x}{cur_color[2]:02x}"
                self._set_port_draw_color(cur_color, hex_c)
            return

        if push_undo:
            if not hasattr(self, "portrait_undo_stack"):
                self.portrait_undo_stack = []
            self.portrait_undo_stack.append(self.current_portrait_image.copy())

        if tool == "pencil":
            self.current_portrait_image.putpixel((sheet_x, sheet_y), self.current_port_color)
        elif tool == "eraser":
            self.current_portrait_image.putpixel((sheet_x, sheet_y), (0, 0, 0, 0))

        self._render_portrait_pixel_editor()
        self._render_dialogue_mockup()

    def _tool_clear_portrait_cell(self):
        if not self.current_portrait_image:
            return
        if not hasattr(self, "portrait_undo_stack"):
            self.portrait_undo_stack = []
        self.portrait_undo_stack.append(self.current_portrait_image.copy())
        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        blank = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.current_portrait_image.paste(blank, (col * 64, row * 64))
        self._render_portrait_pixel_editor()
        self._render_dialogue_mockup()

    def _tool_undo_portrait(self):
        if hasattr(self, "portrait_undo_stack") and self.portrait_undo_stack:
            self.current_portrait_image = self.portrait_undo_stack.pop()
            self._render_portrait_pixel_editor()
            self._render_dialogue_mockup()
            messagebox.showinfo("Undo", "Restored previous portrait state.")
        else:
            messagebox.showwarning("Undo", "Portrait undo history is empty.")

    def _tool_auto_defringe_portrait(self):
        if not self.current_portrait_image:
            return
        if not hasattr(self, "portrait_undo_stack"):
            self.portrait_undo_stack = []
        self.portrait_undo_stack.append(self.current_portrait_image.copy())

        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        cell = self.current_portrait_image.crop((col * 64, row * 64, col * 64 + 64, row * 64 + 64))

        arr = list(cell.getdata())
        cleaned = []
        for r, g, b, a in arr:
            if a < 64 or ((r > 235 and g > 235 and b > 235) and a < 180):
                cleaned.append((0, 0, 0, 0))
            else:
                cleaned.append((r, g, b, a))
        new_cell = Image.new("RGBA", (64, 64))
        new_cell.putdata(cleaned)

        blank = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.current_portrait_image.paste(blank, (col * 64, row * 64))
        self.current_portrait_image.alpha_composite(new_cell, (col * 64, row * 64))
        self._render_portrait_pixel_editor()
        self._render_dialogue_mockup()
        messagebox.showinfo("Defringed", f"Expression {self.active_expression_idx} defringed.")

    def _export_portrait_cell_png(self):
        if not self.current_portrait_image:
            return
        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        cell = self.current_portrait_image.crop((col * 64, row * 64, col * 64 + 64, row * 64 + 64))
        p = filedialog.asksaveasfilename(title=f"Export Expression {self.active_expression_idx}", defaultextension=".png", initialfile=f"portrait_expr_{self.active_expression_idx}.png")
        if p:
            cell.save(p, format="PNG")
            messagebox.showinfo("Exported", f"Saved to {p}")

    def _save_modified_portrait_sheet(self):
        if not self.current_portrait_image:
            return
        p = filedialog.asksaveasfilename(title="Save Modified Portrait Sheet PNG", defaultextension=".png", initialfile=f"{self.outfit_var.get()}_portraits.png")
        if p:
            self.current_portrait_image.save(p, format="PNG")
            messagebox.showinfo("Saved", f"Saved portrait sheet to {p}")

    def _select_portrait_expression(self, expr_idx):
        self.active_expression_idx = expr_idx
        self._render_dialogue_mockup()
        self._render_portrait_pixel_editor()

    def _render_dialogue_mockup(self):
        self.dialogue_canvas.delete("all")
        if not self.current_portrait_image:
            return

        cw = self.dialogue_canvas.winfo_width()
        ch = self.dialogue_canvas.winfo_height()
        if cw <= 10 or ch <= 10:
            cw, ch = 560, 260

        box_w = min(cw - 30, 540)
        box_h = 220
        box_x = (cw - box_w) // 2
        box_y = (ch - box_h) // 2

        self.dialogue_canvas.create_rectangle(box_x, box_y, box_x + box_w, box_y + box_h, fill="#d8a568", outline="#7a461b", width=4)
        self.dialogue_canvas.create_rectangle(box_x + 6, box_y + 6, box_x + box_w - 6, box_y + box_h - 6, fill="#f2cb9b", outline="#b0783f", width=2)

        port_size = 128
        port_x = box_x + box_w - port_size - 20
        port_y = box_y + 20
        self.dialogue_canvas.create_rectangle(port_x - 4, port_y - 4, port_x + port_size + 4, port_y + port_size + 4, fill="#d8a568", outline="#7a461b", width=2)

        col = self.active_expression_idx % 4
        row = self.active_expression_idx // 4
        if col * 64 + 64 <= self.current_portrait_image.width and row * 64 + 64 <= self.current_portrait_image.height:
            cell = self.current_portrait_image.crop((col * 64, row * 64, col * 64 + 64, row * 64 + 64))
            resized = cell.resize((port_size, port_size), Image.Resampling.NEAREST)
            self.dialogue_port_photo = ImageTk.PhotoImage(resized)
            self.dialogue_canvas.create_image(port_x, port_y, anchor="nw", image=self.dialogue_port_photo)

        self.dialogue_canvas.create_text(box_x + 20, box_y + 20, text="Artoria", fill="#4a2408", anchor="nw", font=("Segoe UI", 13, "bold"))

        expr_info = next((item for item in PORTRAIT_EXPRESSIONS if item[1] == self.active_expression_idx), PORTRAIT_EXPRESSIONS[0])
        self.dialogue_canvas.create_text(
            box_x + 20, box_y + 55, text=expr_info[2], fill="#3d1d06", anchor="nw",
            font=("Segoe UI", 11), width=box_w - port_size - 50
        )
        self.lbl_port_name.configure(text=f"Editing: Expression {expr_info[1]} ({expr_info[0]})")
        self._render_portrait_pixel_editor()

    # ---------------- TAB 5: UNIFIED CHARACTER MOD CREATOR ----------------
    def _build_tab_creator(self, parent):
        creator_frame = ttk.Frame(parent, padding=8)
        creator_frame.pack(fill=tk.BOTH, expand=True)

        top_actions = ttk.Frame(creator_frame, style="Card.TFrame", padding=10)
        top_actions.pack(side=tk.TOP, fill=tk.X, pady=(0, 8))

        ttk.Button(top_actions, text="🚀 1-Click Build & Deploy to Stardew Valley Mods Folder", style="Accent.TButton", command=self._creator_deploy_direct).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(top_actions, text="📦 Export Standalone Mod .ZIP...", command=self._creator_export_zip).pack(side=tk.LEFT, padx=6)
        ttk.Button(top_actions, text="📋 Sync Form to XML Hub", command=self._sync_creator_to_xml).pack(side=tk.LEFT, padx=6)

        self.lbl_creator_status = ttk.Label(top_actions, text="Ready to create or update character mod.", font=("Segoe UI", 9, "bold"), foreground="#16a34a")
        self.lbl_creator_status.pack(side=tk.RIGHT)

        # Creator Sub-Notebook
        c_sub_nb = ttk.Notebook(creator_frame)
        c_sub_nb.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # 1. Identity Subtab
        t_id = ttk.Frame(c_sub_nb, padding=12)
        c_sub_nb.add(t_id, text="  Identity & Demographics  ")
        self._build_creator_identity_subtab(t_id)

        # 2. Schedules Subtab
        t_sch = ttk.Frame(c_sub_nb, padding=12)
        c_sub_nb.add(t_sch, text="  Schedules & Routine  ")
        self._build_creator_schedules_subtab(t_sch)

        # 3. Dialogue Subtab
        t_dlg = ttk.Frame(c_sub_nb, padding=12)
        c_sub_nb.add(t_dlg, text="  Dialogue & Greetings  ")
        self._build_creator_dialogue_subtab(t_dlg)

        # 4. Gifts Subtab
        t_gft = ttk.Frame(c_sub_nb, padding=12)
        c_sub_nb.add(t_gft, text="  Gift Tastes  ")
        self._build_creator_gifts_subtab(t_gft)

    def _build_creator_identity_subtab(self, parent):
        grid_box = ttk.LabelFrame(parent, text="Character Identity (Stored in XML)", padding=12)
        grid_box.pack(fill=tk.BOTH, expand=True)

        self.c_name_var = tk.StringVar(value=self.current_project.identity.internal_name)
        self.c_disp_var = tk.StringVar(value=self.current_project.identity.display_name)
        self.c_auth_var = tk.StringVar(value=self.current_project.identity.author)
        self.c_gend_var = tk.StringVar(value=self.current_project.identity.gender)
        self.c_age_var = tk.StringVar(value=self.current_project.identity.age)
        self.c_mann_var = tk.StringVar(value=self.current_project.identity.manners)
        self.c_anxi_var = tk.StringVar(value=self.current_project.identity.social_anxiety)
        self.c_opti_var = tk.StringVar(value=self.current_project.identity.optimism)
        self.c_romance_var = tk.BooleanVar(value=self.current_project.identity.can_be_romanced)
        self.c_bday_s_var = tk.StringVar(value=self.current_project.identity.birthday_season)
        self.c_bday_d_var = tk.IntVar(value=self.current_project.identity.birthday_day)
        self.c_home_loc_var = tk.StringVar(value=self.current_project.identity.home_location)
        self.c_home_x_var = tk.IntVar(value=self.current_project.identity.home_x)
        self.c_home_y_var = tk.IntVar(value=self.current_project.identity.home_y)

        r = 0
        ttk.Label(grid_box, text="Internal ID (No Spaces):").grid(row=r, column=0, sticky="w", pady=6)
        ttk.Entry(grid_box, textvariable=self.c_name_var, width=24).grid(row=r, column=1, sticky="w", pady=6, padx=(6, 24))
        ttk.Label(grid_box, text="Display Name:").grid(row=r, column=2, sticky="w", pady=6)
        ttk.Entry(grid_box, textvariable=self.c_disp_var, width=24).grid(row=r, column=3, sticky="w", pady=6, padx=6)

        r += 1
        ttk.Label(grid_box, text="Mod Author:").grid(row=r, column=0, sticky="w", pady=6)
        ttk.Entry(grid_box, textvariable=self.c_auth_var, width=24).grid(row=r, column=1, sticky="w", pady=6, padx=(6, 24))
        ttk.Label(grid_box, text="Gender:").grid(row=r, column=2, sticky="w", pady=6)
        ttk.Combobox(grid_box, textvariable=self.c_gend_var, values=["Female", "Male", "Undefined"], state="readonly", width=22).grid(row=r, column=3, sticky="w", pady=6, padx=6)

        r += 1
        ttk.Label(grid_box, text="Age Category:").grid(row=r, column=0, sticky="w", pady=6)
        ttk.Combobox(grid_box, textvariable=self.c_age_var, values=["Adult", "Teen", "Child"], state="readonly", width=22).grid(row=r, column=1, sticky="w", pady=6, padx=(6, 24))
        ttk.Label(grid_box, text="Social Manners:").grid(row=r, column=2, sticky="w", pady=6)
        ttk.Combobox(grid_box, textvariable=self.c_mann_var, values=["Polite", "Neutral", "Rude"], state="readonly", width=22).grid(row=r, column=3, sticky="w", pady=6, padx=6)

        r += 1
        ttk.Label(grid_box, text="Social Anxiety:").grid(row=r, column=0, sticky="w", pady=6)
        ttk.Combobox(grid_box, textvariable=self.c_anxi_var, values=["Outgoing", "Neutral", "Shy"], state="readonly", width=22).grid(row=r, column=1, sticky="w", pady=6, padx=(6, 24))
        ttk.Label(grid_box, text="Optimism:").grid(row=r, column=2, sticky="w", pady=6)
        ttk.Combobox(grid_box, textvariable=self.c_opti_var, values=["Positive", "Neutral", "Negative"], state="readonly", width=22).grid(row=r, column=3, sticky="w", pady=6, padx=6)

        r += 1
        ttk.Checkbutton(grid_box, text="Marriage Candidate (Can Be Romanced)", variable=self.c_romance_var).grid(row=r, column=0, columnspan=2, sticky="w", pady=6)

        ttk.Label(grid_box, text="Birthday:").grid(row=r, column=2, sticky="w", pady=6)
        b_frame = ttk.Frame(grid_box, style="Card.TFrame")
        b_frame.grid(row=r, column=3, sticky="w", pady=6, padx=6)
        ttk.Combobox(b_frame, textvariable=self.c_bday_s_var, values=["spring", "summer", "fall", "winter"], state="readonly", width=9).pack(side=tk.LEFT)
        ttk.Spinbox(b_frame, from_=1, to=28, textvariable=self.c_bday_d_var, width=5).pack(side=tk.LEFT, padx=6)

        r += 1
        ttk.Label(grid_box, text="Home Spawn Location:").grid(row=r, column=0, sticky="w", pady=6)
        h_frame = ttk.Frame(grid_box, style="Card.TFrame")
        h_frame.grid(row=r, column=1, columnspan=3, sticky="w", pady=6, padx=6)
        ttk.Combobox(h_frame, textvariable=self.c_home_loc_var, values=["Town", "Farm", "Forest", "Mountain", "Beach", "BusStop", "SeedShop", "Saloon"], state="readonly", width=12).pack(side=tk.LEFT)
        ttk.Label(h_frame, text="Tile X:").pack(side=tk.LEFT, padx=(8, 2))
        ttk.Spinbox(h_frame, from_=0, to=200, textvariable=self.c_home_x_var, width=4).pack(side=tk.LEFT)
        ttk.Label(h_frame, text="Tile Y:").pack(side=tk.LEFT, padx=(8, 2))
        ttk.Spinbox(h_frame, from_=0, to=200, textvariable=self.c_home_y_var, width=4).pack(side=tk.LEFT)

    def _build_creator_schedules_subtab(self, parent):
        box = ttk.LabelFrame(parent, text="Daily Route & Schedule Descriptors", padding=12)
        box.pack(fill=tk.BOTH, expand=True)

        self.txt_c_sched = tk.Text(box, bg="#ffffff", fg="#0f172a", insertbackground="#0f172a", font=("Consolas", 10), height=14)
        self.txt_c_sched.pack(fill=tk.BOTH, expand=True, pady=6)
        self.txt_c_sched.insert("1.0", json.dumps(self.current_project.schedules, indent=2))

    def _build_creator_dialogue_subtab(self, parent):
        box = ttk.LabelFrame(parent, text="Dialogue Trees & Seasonal Lines", padding=12)
        box.pack(fill=tk.BOTH, expand=True)

        self.txt_c_dlg = tk.Text(box, bg="#ffffff", fg="#0f172a", insertbackground="#0f172a", font=("Consolas", 10), height=14)
        self.txt_c_dlg.pack(fill=tk.BOTH, expand=True, pady=6)
        self.txt_c_dlg.insert("1.0", json.dumps(self.current_project.dialogue, indent=2))

    def _build_creator_gifts_subtab(self, parent):
        box = ttk.LabelFrame(parent, text="Gift Tastes & Reaction Quotes", padding=12)
        box.pack(fill=tk.BOTH, expand=True)

        self.c_loved_var = tk.StringVar(value=", ".join(self.current_project.loved_gifts))
        self.c_loved_sp_var = tk.StringVar(value=self.current_project.loved_speech)
        self.c_liked_var = tk.StringVar(value=", ".join(self.current_project.liked_gifts))
        self.c_liked_sp_var = tk.StringVar(value=self.current_project.liked_speech)
        self.c_disliked_var = tk.StringVar(value=", ".join(self.current_project.disliked_gifts))
        self.c_disliked_sp_var = tk.StringVar(value=self.current_project.disliked_speech)
        self.c_hated_var = tk.StringVar(value=", ".join(self.current_project.hated_gifts))
        self.c_hated_sp_var = tk.StringVar(value=self.current_project.hated_speech)

        r = 0
        ttk.Label(box, text="Loved Gifts (Comma-separated):").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_loved_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)
        r += 1
        ttk.Label(box, text="Loved Reaction Speech:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_loved_sp_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)

        r += 1
        ttk.Label(box, text="Liked Gifts:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_liked_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)
        r += 1
        ttk.Label(box, text="Liked Reaction Speech:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_liked_sp_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)

        r += 1
        ttk.Label(box, text="Disliked Gifts:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_disliked_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)

        r += 1
        ttk.Label(box, text="Hated Gifts:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_hated_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)
        r += 1
        ttk.Label(box, text="Hated Reaction Speech:").grid(row=r, column=0, sticky="w", pady=4)
        ttk.Entry(box, textvariable=self.c_hated_sp_var, width=70).grid(row=r, column=1, sticky="w", pady=4, padx=6)

    def _sync_creator_to_xml(self):
        # Update current_project from form
        p = self.current_project
        p.identity.internal_name = self.c_name_var.get().strip().replace(" ", "")
        p.identity.display_name = self.c_disp_var.get().strip()
        p.identity.author = self.c_auth_var.get().strip()
        p.identity.gender = self.c_gend_var.get()
        p.identity.age = self.c_age_var.get()
        p.identity.manners = self.c_mann_var.get()
        p.identity.social_anxiety = self.c_anxi_var.get()
        p.identity.optimism = self.c_opti_var.get()
        p.identity.can_be_romanced = self.c_romance_var.get()
        p.identity.birthday_season = self.c_bday_s_var.get()
        p.identity.birthday_day = self.c_bday_d_var.get()
        p.identity.home_location = self.c_home_loc_var.get()
        p.identity.home_x = self.c_home_x_var.get()
        p.identity.home_y = self.c_home_y_var.get()

        # Parse schedule & dialogue text
        try:
            p.schedules = json.loads(self.txt_c_sched.get("1.0", tk.END))
        except Exception:
            pass
        try:
            p.dialogue = json.loads(self.txt_c_dlg.get("1.0", tk.END))
        except Exception:
            pass

        p.loved_gifts = [x.strip() for x in self.c_loved_var.get().split(",") if x.strip()]
        p.loved_speech = self.c_loved_sp_var.get()
        p.liked_gifts = [x.strip() for x in self.c_liked_var.get().split(",") if x.strip()]
        p.liked_speech = self.c_liked_sp_var.get()
        p.disliked_gifts = [x.strip() for x in self.c_disliked_var.get().split(",") if x.strip()]
        p.disliked_speech = self.c_disliked_sp_var.get()
        p.hated_gifts = [x.strip() for x in self.c_hated_var.get().split(",") if x.strip()]
        p.hated_speech = self.c_hated_sp_var.get()

        # Update XML Editor
        self.txt_xml_viewer.delete("1.0", tk.END)
        self.txt_xml_viewer.insert("1.0", p.to_xml_string())
        self.lbl_creator_status.configure(text="✓ Synchronized with XML Project Model", foreground="#16a34a")

    def _creator_deploy_direct(self):
        self._sync_creator_to_xml()
        try:
            if not DEFAULT_MODS_DIR.exists():
                DEFAULT_MODS_DIR.mkdir(parents=True, exist_ok=True)
            mod_root = self.current_project.build_content_patcher_package(DEFAULT_MODS_DIR)
            self.lbl_creator_status.configure(text=f"✓ Deployed to {mod_root.name}!", foreground="#16a34a")
            messagebox.showinfo(
                "Deployment Succeeded",
                f"Mod package '{mod_root.name}' deployed directly to:\n\n{mod_root}\n\nLaunch SMAPI to meet {self.current_project.identity.display_name}!"
            )
        except Exception as ex:
            self.lbl_creator_status.configure(text="✗ Deployment error", foreground="#b91c1c")
            messagebox.showerror("Error", str(ex))

    def _creator_export_zip(self):
        self._sync_creator_to_xml()
        try:
            zip_dest = filedialog.asksaveasfilename(
                title="Export Standalone Mod ZIP",
                defaultextension=".zip",
                initialfile=f"[CP]_{self.current_project.identity.internal_name}_NPC.zip"
            )
            if not zip_dest:
                return

            temp_dir = WORKSPACE_DIR / "temp_gen"
            mod_root = self.current_project.build_content_patcher_package(temp_dir)

            with zipfile.ZipFile(zip_dest, "w", zipfile.ZIP_DEFLATED) as zipf:
                for root, _, files in os.walk(mod_root):
                    for file in files:
                        p = Path(root) / file
                        arcname = p.relative_to(temp_dir)
                        zipf.write(p, arcname)

            shutil.rmtree(temp_dir, ignore_errors=True)
            self.lbl_creator_status.configure(text=f"✓ Exported ZIP to {Path(zip_dest).name}", foreground="#16a34a")
            messagebox.showinfo("Export Successful", f"Created standalone mod package:\n{zip_dest}")
        except Exception as ex:
            messagebox.showerror("Export Error", str(ex))

    # ---------------- TAB 6: XML PROJECT HUB ----------------
    def _build_tab_xml(self, parent):
        top_ctrl = ttk.Frame(parent, style="Card.TFrame", padding=8)
        top_ctrl.pack(side=tk.TOP, fill=tk.X, pady=(0, 6))

        ttk.Button(top_ctrl, text="📂 Load Project from XML...", command=self._load_project_xml).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_ctrl, text="💾 Save Project as XML...", style="Accent.TButton", command=self._save_project_xml).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_ctrl, text="📋 Copy XML to Clipboard", command=self._copy_xml_clipboard).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_ctrl, text="⚡ Apply XML to Live Studio", command=self._apply_xml_to_studio).pack(side=tk.LEFT, padx=4)

        box = ttk.LabelFrame(parent, text="CharacterProject.xml Specification & Data Tree", padding=8)
        box.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.txt_xml_viewer = tk.Text(box, bg="#ffffff", fg="#0f172a", insertbackground="#0f172a", font=("Consolas", 10))
        self.txt_xml_viewer.pack(fill=tk.BOTH, expand=True)
        self.txt_xml_viewer.insert("1.0", self.current_project.to_xml_string())

    def _load_project_xml(self):
        f = filedialog.askopenfilename(title="Open CharacterProject XML", filetypes=[("XML files", "*.xml"), ("All files", "*.*")])
        if f:
            try:
                self.current_project = CharacterProject.from_xml_file(Path(f))
                self.txt_xml_viewer.delete("1.0", tk.END)
                self.txt_xml_viewer.insert("1.0", self.current_project.to_xml_string())
                self._load_project_into_creator_form()
                messagebox.showinfo("Loaded", f"Loaded character project '{self.current_project.identity.display_name}' from XML.")
            except Exception as ex:
                messagebox.showerror("Error", f"Failed to parse XML: {ex}")

    def _save_project_xml(self):
        f = filedialog.asksaveasfilename(title="Save CharacterProject XML", defaultextension=".xml", initialfile=f"{self.current_project.identity.internal_name}_Project.xml")
        if f:
            try:
                raw_xml = self.txt_xml_viewer.get("1.0", tk.END)
                with open(f, "w", encoding="utf-8") as out:
                    out.write(raw_xml)
                messagebox.showinfo("Saved", f"Project XML saved to:\n{f}")
            except Exception as ex:
                messagebox.showerror("Error", f"Failed to write XML: {ex}")

    def _copy_xml_clipboard(self):
        self.clipboard_clear()
        self.clipboard_append(self.txt_xml_viewer.get("1.0", tk.END))
        messagebox.showinfo("Clipboard", "XML data copied to clipboard.")

    def _apply_xml_to_studio(self):
        try:
            raw_xml = self.txt_xml_viewer.get("1.0", tk.END)
            root = ET.fromstring(raw_xml)
            temp_path = WORKSPACE_DIR / "temp_project.xml"
            with open(temp_path, "w", encoding="utf-8") as f:
                f.write(raw_xml)
            self.current_project = CharacterProject.from_xml_file(temp_path)
            temp_path.unlink(missing_ok=True)
            self._load_project_into_creator_form()
            messagebox.showinfo("Applied", f"Project XML applied to studio for '{self.current_project.identity.display_name}'.")
        except Exception as ex:
            messagebox.showerror("Error", f"Failed to apply XML: {ex}")

    def _load_project_into_creator_form(self):
        p = self.current_project
        self.c_name_var.set(p.identity.internal_name)
        self.c_disp_var.set(p.identity.display_name)
        self.c_auth_var.set(p.identity.author)
        self.c_gend_var.set(p.identity.gender)
        self.c_age_var.set(p.identity.age)
        self.c_mann_var.set(p.identity.manners)
        self.c_anxi_var.set(p.identity.social_anxiety)
        self.c_opti_var.set(p.identity.optimism)
        self.c_romance_var.set(p.identity.can_be_romanced)
        self.c_bday_s_var.set(p.identity.birthday_season)
        self.c_bday_d_var.set(p.identity.birthday_day)
        self.c_home_loc_var.set(p.identity.home_location)
        self.c_home_x_var.set(p.identity.home_x)
        self.c_home_y_var.set(p.identity.home_y)

        self.txt_c_sched.delete("1.0", tk.END)
        self.txt_c_sched.insert("1.0", json.dumps(p.schedules, indent=2))

        self.txt_c_dlg.delete("1.0", tk.END)
        self.txt_c_dlg.insert("1.0", json.dumps(p.dialogue, indent=2))

        self.c_loved_var.set(", ".join(p.loved_gifts))
        self.c_loved_sp_var.set(p.loved_speech)
        self.c_liked_var.set(", ".join(p.liked_gifts))
        self.c_liked_sp_var.set(p.liked_speech)
        self.c_disliked_var.set(", ".join(p.disliked_gifts))
        self.c_disliked_sp_var.set(p.disliked_speech)
        self.c_hated_var.set(", ".join(p.hated_gifts))
        self.c_hated_sp_var.set(p.hated_speech)

    # ---------------- TAB 7: BATCH QA LINTER ----------------
    def _build_tab_linter(self, parent):
        top_bar = ttk.Frame(parent, style="Card.TFrame", padding=8)
        top_bar.pack(side=tk.TOP, fill=tk.X)

        ttk.Button(top_bar, text="▶ Run Automated Health Audit Across All Outfits", style="Accent.TButton", command=self.run_linter_audit).pack(side=tk.LEFT, padx=4)
        self.lbl_linter_summary = ttk.Label(top_bar, text="Click above to scan all 10 outfit sprite sheets for zero-jitter and ground compliance.", font=("Segoe UI", 9, "bold"))
        self.lbl_linter_summary.pack(side=tk.LEFT, padx=(12, 0))

        columns = ("outfit", "status", "ground", "walk_bob", "symmetry", "empty_frames")
        self.linter_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        self.linter_tree.heading("outfit", text="Outfit / Sheet")
        self.linter_tree.heading("status", text="Abigail Compliance")
        self.linter_tree.heading("ground", text="Ground Baseline (y=32)")
        self.linter_tree.heading("walk_bob", text="Step Bob (26/27px)")
        self.linter_tree.heading("symmetry", text="Left/Right Symmetry")
        self.linter_tree.heading("empty_frames", text="Empty Cells")

        self.linter_tree.column("outfit", width=140)
        self.linter_tree.column("status", width=180)
        self.linter_tree.column("ground", width=160)
        self.linter_tree.column("walk_bob", width=150)
        self.linter_tree.column("symmetry", width=160)
        self.linter_tree.column("empty_frames", width=100)

        self.linter_tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    def run_linter_audit(self):
        for item in self.linter_tree.get_children():
            self.linter_tree.delete(item)

        total_pass = 0
        total_sheets = len(self.available_outfits)

        for name, path in sorted(self.available_outfits.items()):
            try:
                img = Image.open(path).convert("RGBA")
                all_ground = True
                all_bob = True
                empty_count = 0

                r_w = []
                l_w = []

                for idx in range(16):
                    col = idx % 4
                    row = idx // 4
                    cell = img.crop((col * 16, row * 32, col * 16 + 16, row * 32 + 32))
                    bbox = cell.getbbox()
                    if not bbox:
                        empty_count += 1
                        continue

                    w = bbox[2] - bbox[0]
                    h = bbox[3] - bbox[1]
                    if idx in (4, 5, 6, 7):
                        r_w.append(w)
                    elif idx in (12, 13, 14, 15):
                        l_w.append(w)

                    if bbox[3] != 32:
                        all_ground = False
                    is_step = (idx % 2 == 1)
                    exp_top = 6 if is_step else 5
                    exp_h = 26 if is_step else 27
                    if bbox[1] != exp_top or h != exp_h:
                        all_bob = False

                symm = "100% Symmetrical" if (r_w and l_w and max(r_w) == max(l_w)) else "Width Disparity"
                passed = all_ground and all_bob and empty_count == 0

                status_str = "✓ 100% PASSED (Zero Jitter)" if passed else "⚠️ Warning Detected"
                ground_str = "All 16 frames y=32 ✓" if all_ground else "Offset from y=32 ✗"
                bob_str = "Natural 1px bob ✓" if all_bob else "Jitter / Hop ✗"

                self.linter_tree.insert("", tk.END, values=(name, status_str, ground_str, bob_str, symm, str(empty_count)))
                if passed:
                    total_pass += 1
            except Exception as ex:
                self.linter_tree.insert("", tk.END, values=(name, "Error reading", str(ex), "-", "-", "-"))

        self.lbl_linter_summary.configure(
            text=f"Health Audit Complete: {total_pass}/{total_sheets} Outfits 100% Abigail Baseline Compliant (0 Jitter)",
            foreground="#16a34a" if total_pass == total_sheets else "#d97706"
        )

    # ---------------- EXPORT FUNCTIONS ----------------
    def export_animated_gif(self):
        if not self.current_sheet_image or not self.active_sequence:
            return

        file_path = filedialog.asksaveasfilename(
            title="Export Animated GIF",
            defaultextension=".gif",
            initialfile=f"{self.outfit_var.get()}_{self.preset_var.get().replace(' ', '_')}.gif"
        )
        if not file_path:
            return

        scale = int(self.zoom_var.get())
        ms = int(self.speed_var.get())
        frames = []

        for f_idx in self.active_sequence:
            cell = self._extract_frame(self.current_sheet_image, f_idx)
            scaled = cell.resize((16 * scale, 32 * scale), Image.Resampling.NEAREST)

            bg_color, bg_type = TERRAIN_THEMES.get(self.terrain_var.get(), ("#ffffff", "white"))
            frame_bg = Image.new("RGBA", (16 * scale, 32 * scale), bg_color if bg_type != "checker" else (0, 0, 0, 0))

            if self.show_shadow_var.get():
                shadow_w = 14 * scale
                shadow_h = 6 * scale
                shadow_x = (16 * scale - shadow_w) // 2
                shadow_y = (32 * scale) - shadow_h - (2 * scale)
                draw = ImageDraw.Draw(frame_bg)
                draw.ellipse([shadow_x, shadow_y, shadow_x + shadow_w, shadow_y + shadow_h], fill=(0, 0, 0, 90))

            frame_bg.alpha_composite(scaled)
            frames.append(frame_bg)

        frames[0].save(
            file_path,
            save_all=True,
            append_images=frames[1:],
            duration=ms,
            loop=0,
            disposal=2
        )
        messagebox.showinfo("Export Successful", f"Animated GIF saved to:\n{file_path}")

    def export_sprite_strip(self):
        if not self.current_sheet_image or not self.active_sequence:
            return

        file_path = filedialog.asksaveasfilename(
            title="Export Sprite Strip PNG",
            defaultextension=".png",
            initialfile=f"{self.outfit_var.get()}_strip.png"
        )
        if not file_path:
            return

        n = len(self.active_sequence)
        strip = Image.new("RGBA", (n * 16, 32), (0, 0, 0, 0))
        for i, f_idx in enumerate(self.active_sequence):
            cell = self._extract_frame(self.current_sheet_image, f_idx)
            strip.alpha_composite(cell, (i * 16, 0))

        strip.save(file_path, format="PNG")
        messagebox.showinfo("Export Successful", f"Sprite strip PNG saved to:\n{file_path}")

    # ---------------- ENGINE & RENDERING ----------------
    def _load_initial_outfit(self):
        if "Normal" in self.available_outfits:
            self.outfit_var.set("Normal")
        elif self.available_outfits:
            self.outfit_var.set(list(self.available_outfits.keys())[0])
        self.on_outfit_changed()

    def on_outfit_changed(self):
        name = self.outfit_var.get()
        p_sprite = self.available_outfits.get(name)
        if p_sprite and p_sprite.exists():
            self.current_sheet_image = Image.open(p_sprite).convert("RGBA")
            self.lbl_target_title.configure(text=f"Outfit: {name} (64x448)")

        port_name = "Winter" if "Winter" in name else ("Wedding" if "Wedding" in name else "Normal")
        p_port = self.available_portraits.get(port_name)
        if p_port and p_port.exists():
            self.current_portrait_image = Image.open(p_port).convert("RGBA")

        self.anim_step = 0
        self.redraw_all()

    def on_preset_selected(self):
        p_name = self.preset_var.get()
        if p_name in self.custom_sequences:
            self.active_sequence = list(self.custom_sequences[p_name])
            self.seq_entry_var.set(", ".join(str(f) for f in self.active_sequence))
            self.anim_step = 0
            self.redraw_all()

    def open_custom_sprite(self):
        f = filedialog.askopenfilename(title="Select 64x448 Sprite Sheet PNG", filetypes=[("PNG", "*.png"), ("All", "*.*")])
        if f:
            p = Path(f)
            self.available_outfits[f"Custom: {p.stem}"] = p
            self.outfit_combo.configure(values=sorted(list(self.available_outfits.keys())))
            self.outfit_var.set(f"Custom: {p.stem}")
            self.on_outfit_changed()

    def toggle_play(self):
        self.is_playing = not self.is_playing
        self.play_btn.configure(text="▶ Play" if not self.is_playing else "⏸ Pause")

    def step_next(self):
        self.is_playing = False
        self.play_btn.configure(text="▶ Play")
        if self.active_sequence:
            self.anim_step = (self.anim_step + 1) % len(self.active_sequence)
            self.redraw_all()

    def step_prev(self):
        self.is_playing = False
        self.play_btn.configure(text="▶ Play")
        if self.active_sequence:
            self.anim_step = (self.anim_step - 1 + len(self.active_sequence)) % len(self.active_sequence)
            self.redraw_all()

    def _start_animation_engine(self):
        if self.is_playing and self.active_sequence:
            n = len(self.active_sequence)
            if self.ping_pong_var.get() and n > 2:
                if self.direction_forward:
                    if self.anim_step >= n - 1:
                        self.direction_forward = False
                        self.anim_step = n - 2
                    else:
                        self.anim_step += 1
                else:
                    if self.anim_step <= 0:
                        self.direction_forward = True
                        self.anim_step = 1
                    else:
                        self.anim_step -= 1
            else:
                self.anim_step = (self.anim_step + 1) % n

            self.redraw_all()

        ms = max(35, int(self.speed_var.get()))
        self.timer_id = self.after(ms, self._start_animation_engine)

    def _extract_frame(self, sheet: Image.Image, frame_idx: int) -> Image.Image:
        col = frame_idx % 4
        row = frame_idx // 4
        x = col * 16
        y = row * 32
        if x + 16 <= sheet.width and y + 32 <= sheet.height:
            return sheet.crop((x, y, x + 16, y + 32))
        return Image.new("RGBA", (16, 32), (0, 0, 0, 0))

    def _render_viewport(self, canvas: tk.Canvas, frame_img: Image.Image, zoom: int, bg_color: str, bbox: tuple | None, onion_prev=None, onion_next=None):
        canvas.delete("all")
        cw = canvas.winfo_width()
        ch = canvas.winfo_height()
        if cw <= 1 or ch <= 1:
            cw, ch = 320, 420

        canvas.configure(bg=bg_color)
        sw = 16 * zoom
        sh = 32 * zoom
        sx = (cw - sw) // 2
        sy = (ch - sh) // 2

        # Checkerboard background
        chk = max(4, zoom // 2)
        for cy in range(0, sh, chk):
            for cx in range(0, sw, chk):
                if ((cx // chk) + (cy // chk)) % 2 == 0:
                    canvas.create_rectangle(sx + cx, sy + cy, sx + cx + chk, sy + cy + chk, fill="#f1f5f9" if bg_color == "#ffffff" else "#e2e8f0", outline="")

        # Dynamic Drop Shadow
        if self.show_shadow_var.get():
            shadow_w = 14 * zoom
            shadow_h = 5 * zoom
            shadow_x = sx + (sw - shadow_w) // 2
            shadow_y = sy + 30 * zoom - (shadow_h // 2)
            canvas.create_oval(shadow_x, shadow_y, shadow_x + shadow_w, shadow_y + shadow_h, fill="#94a3b8", outline="")

        # Onion Skinning
        if self.show_onion_var.get():
            if onion_prev is not None:
                p_resized = onion_prev.resize((sw, sh), Image.Resampling.NEAREST)
                p_ghost = ImageEnhance.Brightness(p_resized).enhance(0.6)
                p_photo = ImageTk.PhotoImage(p_ghost)
                canvas.image_onion_p = p_photo
                canvas.create_image(sx - 2, sy, anchor="nw", image=p_photo)

            if onion_next is not None:
                n_resized = onion_next.resize((sw, sh), Image.Resampling.NEAREST)
                n_ghost = ImageEnhance.Brightness(n_resized).enhance(0.6)
                n_photo = ImageTk.PhotoImage(n_ghost)
                canvas.image_onion_n = n_photo
                canvas.create_image(sx + 2, sy, anchor="nw", image=n_photo)

        # Main active sprite frame
        resized = frame_img.resize((sw, sh), Image.Resampling.NEAREST)
        photo = ImageTk.PhotoImage(resized)
        canvas.image = photo
        canvas.create_image(sx, sy, anchor="nw", image=photo)

        # Overlays
        if self.show_ground_var.get():
            gy = sy + 32 * zoom
            canvas.create_line(sx - 20, gy, sx + sw + 20, gy, fill="#ef4444", width=2, dash=(4, 2))
            canvas.create_text(sx + sw + 24, gy, text="y=32 (Ground)", fill="#ef4444", anchor="w", font=("Segoe UI", 8, "bold"))

        if self.show_head_var.get():
            hy5 = sy + 5 * zoom
            hy6 = sy + 6 * zoom
            canvas.create_line(sx - 15, hy5, sx + sw + 15, hy5, fill="#0284c7", width=1, dash=(2, 2))
            canvas.create_line(sx - 15, hy6, sx + sw + 15, hy6, fill="#0d9488", width=1, dash=(2, 2))
            canvas.create_text(sx - 18, hy5, text="y=5", fill="#0284c7", anchor="e", font=("Segoe UI", 8))
            canvas.create_text(sx - 18, hy6, text="y=6", fill="#0d9488", anchor="e", font=("Segoe UI", 8))

        if self.show_center_var.get():
            cx = sx + 8 * zoom
            canvas.create_line(cx, sy - 15, cx, sy + sh + 15, fill="#d97706", width=1, dash=(3, 3))

        if self.show_bbox_var.get() and bbox:
            canvas.create_rectangle(sx + bbox[0] * zoom, sy + bbox[1] * zoom, sx + bbox[2] * zoom, sy + bbox[3] * zoom, outline="#16a34a", width=1)

    def redraw_all(self):
        if not self.current_sheet_image or not self.active_sequence:
            return

        seq_len = len(self.active_sequence)
        cur_frame = self.active_sequence[self.anim_step % seq_len]
        prev_frame = self.active_sequence[(self.anim_step - 1 + seq_len) % seq_len]
        next_frame = self.active_sequence[(self.anim_step + 1) % seq_len]

        zoom = int(self.zoom_var.get())
        bg_col, _ = TERRAIN_THEMES.get(self.terrain_var.get(), ("#ffffff", "white"))

        t_cell = self._extract_frame(self.current_sheet_image, cur_frame)
        p_cell = self._extract_frame(self.current_sheet_image, prev_frame) if self.show_onion_var.get() else None
        n_cell = self._extract_frame(self.current_sheet_image, next_frame) if self.show_onion_var.get() else None
        t_bbox = t_cell.getbbox()
        self._render_viewport(self.target_canvas, t_cell, zoom, bg_col, t_bbox, p_cell, n_cell)

        if self.abigail_sheet_image and self.show_abigail_var.get():
            abi_cell = self._extract_frame(self.abigail_sheet_image, cur_frame)
            self._render_viewport(self.abigail_canvas, abi_cell, zoom, bg_col, abi_cell.getbbox())

        self._update_diagnostics(cur_frame, t_bbox)
        self._render_timeline_strip()
        self._render_matrix_grid()
        self._render_dialogue_mockup()

    def _update_diagnostics(self, frame_no, bbox):
        self.lbl_m_seq.configure(text=f"Active Sequence: {self.preset_var.get()} ({len(self.active_sequence)} frames)")
        self.lbl_m_frame.configure(text=f"Current Frame: {frame_no:2d} (Row {frame_no//4}, Col {frame_no%4}) — Step {self.anim_step+1}/{len(self.active_sequence)}")

        if not bbox:
            self.lbl_m_bbox.configure(text="Bounding Box: EMPTY")
            self.lbl_m_size.configure(text="Sprite Dimensions: 0x0 px")
            self.lbl_m_ground.configure(text="Ground Contact: EMPTY", foreground="#b91c1c")
            self.lbl_m_status.configure(text="Status: ✗ Empty frame error", foreground="#b91c1c")
            return

        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        is_step = (frame_no % 2 == 1) and (frame_no < 16)
        exp_top = 6 if is_step else 5
        exp_h = 26 if is_step else 27

        self.lbl_m_bbox.configure(text=f"Bounding Box: {bbox}")
        self.lbl_m_size.configure(text=f"Sprite Dimensions: {w}w × {h}h px")

        if bbox[3] == 32:
            self.lbl_m_ground.configure(text="Ground Contact: y=32 ✓ (Grounded)", foreground="#16a34a")
        else:
            self.lbl_m_ground.configure(text=f"Ground Contact: y={bbox[3]} ✗ (Offset by {bbox[3]-32}px!)", foreground="#b91c1c")

        if frame_no < 16:
            desc = "Step Contact (26px)" if is_step else "Standing Pass (27px)"
            if bbox[1] == exp_top:
                self.lbl_m_bob.configure(text=f"Stride Bob: {desc} ✓ (top=y={bbox[1]})", foreground="#16a34a")
            else:
                self.lbl_m_bob.configure(text=f"Stride Bob: y={bbox[1]} ✗ (Jitter: expected y={exp_top})", foreground="#b91c1c")
        else:
            self.lbl_m_bob.configure(text=f"Action Pose: {FRAME_ROLES.get(frame_no, 'Custom')}", foreground="#475569")

        if bbox[3] == 32 and (frame_no >= 16 or (bbox[1] == exp_top and h == exp_h)):
            self.lbl_m_status.configure(text="Status: ✓ 100% Abigail Baseline Compliant (Zero Jitter)", foreground="#16a34a")
        else:
            self.lbl_m_status.configure(text="Status: ⚠️ Custom or Non-standard Frame Alignment", foreground="#d97706")


if __name__ == "__main__":
    app = UnifiedCharacterStudioApp()
    app.mainloop()
