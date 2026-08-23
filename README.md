# StarTools: Stardew Valley Character Creator & Animation Studio Pro

A modular suite of modding tools, runtime navigation engines, and animation inspection software for **Stardew Valley 1.6+ (SMAPI & Content Patcher 2.x)**.

---

## 🌟 Features & Architecture

### 1. 🎮 Character Create & Animation Studio Pro (`CharacterStudio`)
* **Crisp Modern White UI**: Clean typography (`Segoe UI`, `Consolas`), high-contrast dark text, soft slate backdrops (`#f1f5f9`), and responsive controls.
* **All-in-One Integrated Workspaces**:
  * **Movement Simulator**: 4-way walk cycle viewer with dual baseline comparison against vanilla Stardew NPCs (Abigail), ground baseline anchoring ($y=32$), head bob metrics, drop shadows, and terrain switchers.
  * **Sequence Timeline Editor**: Visual filmstrip cards with 1-click reorder, reverse, ping-pong, and custom preset management.
  * **Frame Matrix & Interactive Pixel Editor**: Full 56-frame 64×448 sprite sheet matrix with smooth vertical scrolling and a live $12\times$ zoomed **Pixel Art Drawing Canvas** (Pencil, Eraser, Eyedropper, Palette Swatches, Snap Feet to $y=32$, Auto-Defringe, and Save).
  * **Dialogue Studio & Portrait Retoucher**: Authentic Stardew Valley wood-framed dialogue box preview with expression presets (Neutral, Happy, Sad, Angry, Surprised, Blushing) and an interactive $64\times 64$ **Portrait Pixel Art Editor** with boundary defringing.
  * **Plug & Play Character Creator**: Complete NPC creator for demographics, seasonal schedules, custom dialogue trees, gift reactions, and 1-click Content Patcher 2.x mod deployment.
  * **Batch QA Health Linter**: Automated compliance scanner auditing zero-jitter ground alignment and spatial bounds across all outfits.

---

### 2. ⚡ ArtoriaRuntime C# Mod (`ArtoriaRuntime/`)
A custom SMAPI C# engine enhancement mod providing:
* **Dynamic Stride-Gait Synchronization**: Dynamically scales `Sprite.interval` based on real-time spatial displacement ($\Delta d$), completely eliminating moonwalking, sliding, and speed desync.
* **3-Tier Obstacle-Aware Follower Tethering**:
  * **Tier 1 (Idle Zone $\le 2.5$ tiles)**: Natural companion idle behavior.
  * **Tier 2 (Pathfinding $2.5\text{--}10$ tiles)**: Smooth A* pathfinding via `PathFindController`.
  * **Tier 3 (Failsafe Warp $> 10$ tiles / Player Noclip)**: Smart topological warp using `Utility.recursiveFindOpenTileForCharacter` to prevent fence, wall, and roof clipping.

---

### 3. 📄 Modular XML Engine (`CharacterCreateSoftware/`)
* **Declarative UI Definition**: Clean XML-driven layout configuration (`ui_layout.xml`).
* **Complete Character Schema**: Strongly typed serialization of identity, visual dimensions, animation descriptors, schedules, dialogue lines, and gift preferences.
* **Content Patcher 2.x Builder**: Directly translates project definitions into valid Stardew Valley mod structures (`manifest.json`, `content.json`, `assets/`, `portraits/`, `dialogue/`, `schedules/`).

---

## 🚀 Getting Started

### Launching the Studio
* **Standalone Executable**: Run `CharacterStudio.exe` or double-click the **Stardew Character Studio** desktop shortcut.
* **Python Source**:
  ```bash
  python AnimationInspector.py
  ```

### Building the C# Runtime Mod
```bash
cd ArtoriaRuntime
dotnet build -c Release
```

---

## 📜 License
Original clean-room implementation designed specifically for Stardew Valley modding and companion character authoring.
