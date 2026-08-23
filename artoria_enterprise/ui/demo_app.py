"""
Artoria Enterprise - Drag & Drop Integration Demo
==================================================
Demonstrates the integration between modular components and the 
advanced drag-and-drop system.

This example shows:
1. Creating a canvas-based UI with draggable components
2. Setting up drop zones for different component types
3. Configuring snap-to-grid and constraints
4. Handling drag events with callbacks
5. Undo/Redo functionality
6. Copy-paste operations

Author: Enterprise Architecture Team
Version: 3.0.0-enterprise-dnd-demo
License: MIT
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox

from artoria_enterprise.core import (
    ModuleRegistry, EnterprisePipeline, ComponentType,
    create_metadata, create_pipeline
)
from artoria_enterprise.components import (
    CharacterIdentityComponent,
    VisualAssetComponent,
    ScheduleComponent,
    DialogueComponent,
    GiftTasteComponent
)
from artoria_enterprise.ui.drag_drop_advanced import (
    AdvancedDragDropSystem,
    DragState,
    SnapMode,
    DropZoneType,
    DragConstraints,
    DragPreview
)


class DragDropDemoApp:
    """Main application demonstrating drag-drop integration."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Artoria Enterprise - Drag & Drop Demo")
        self.root.geometry("1200x800")
        
        # Initialize systems
        self.registry = ModuleRegistry()
        self.drag_drop_system = AdvancedDragDropSystem(root)
        
        # Create components
        self.identity_component = CharacterIdentityComponent()
        self.visual_component = VisualAssetComponent()
        self.schedule_component = ScheduleComponent()
        self.dialogue_component = DialogueComponent()
        self.gift_component = GiftTasteComponent()
        
        # Connect components to drag-drop system
        self.identity_component.set_drag_drop_system(self.drag_drop_system)
        self.visual_component.set_drag_drop_system(self.drag_drop_system)
        self.schedule_component.set_drag_drop_system(self.drag_drop_system)
        self.dialogue_component.set_drag_drop_system(self.drag_drop_system)
        self.gift_component.set_drag_drop_system(self.drag_drop_system)
        
        # Register components in registry
        self.registry.register_module(self.identity_component)
        self.registry.register_module(self.visual_component)
        self.registry.register_module(self.schedule_component)
        self.registry.register_module(self.dialogue_component)
        self.registry.register_module(self.gift_component)
        
        # Setup UI
        self._setup_ui()
        
        # Configure drag-drop system
        self._configure_drag_drop()
        
        # Register sample components on canvas
        self._register_sample_components()
        
        # Setup event callbacks
        self._setup_callbacks()
        
        print("✓ Drag & Drop Demo initialized successfully!")
        print(f"  - Components registered: {len(self.registry.list_modules())}")
        print(f"  - Canvases: {list(self.drag_drop_system.canvases.keys())}")
        print(f"  - Drop zones: {len(self.drag_drop_system.drop_zones)}")
    
    def _setup_ui(self):
        """Setup the main user interface."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Top toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(toolbar, text="Artoria Enterprise - Drag & Drop System", 
                  font=("Arial", 14, "bold")).pack(side=tk.LEFT)
        
        # Control buttons
        btn_frame = ttk.Frame(toolbar)
        btn_frame.pack(side=tk.RIGHT)
        
        ttk.Button(btn_frame, text="Undo (Ctrl+Z)", 
                   command=self.drag_drop_system.undo).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Redo (Ctrl+Y)", 
                   command=self.drag_drop_system.redo).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Clear Selection (Del)", 
                   command=self.drag_drop_system.remove_selected).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Status", 
                   command=self._show_status).pack(side=tk.LEFT, padx=2)
        
        # Left panel - Component palette
        palette_frame = ttk.LabelFrame(main_frame, text="Component Palette", padding="10")
        palette_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        components = [
            ("Character Identity", "identity"),
            ("Visual Assets", "visual"),
            ("Schedule", "schedule"),
            ("Dialogue", "dialogue"),
            ("Gift Tastes", "gift")
        ]
        
        for name, comp_type in components:
            btn = ttk.Button(palette_frame, text=name, width=20,
                            command=lambda ct=comp_type: self._add_component_to_canvas(ct))
            btn.pack(fill=tk.X, pady=2)
        
        # Center - Canvas area
        canvas_frame = ttk.LabelFrame(main_frame, text="Design Canvas", padding="5")
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg="white", width=800, height=600,
                                highlightthickness=2, highlightbackground="#ccc")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Register canvas with drag-drop system
        self.drag_drop_system.register_canvas("main_canvas", self.canvas)
        
        # Right panel - Properties
        props_frame = ttk.LabelFrame(main_frame, text="Properties", padding="10")
        props_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        self.props_text = tk.Text(props_frame, width=25, height=30)
        self.props_text.pack(fill=tk.BOTH, expand=True)
        
        # Bottom - Status bar
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = ttk.Label(status_frame, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(fill=tk.X)
    
    def _configure_drag_drop(self):
        """Configure drag-drop system settings."""
        # Set constraints
        self.drag_drop_system.constraints.snap_enabled = True
        self.drag_drop_system.constraints.snap_mode = SnapMode.SMART
        self.drag_drop_system.constraints.snap_grid_x = 20
        self.drag_drop_system.constraints.snap_grid_y = 20
        self.drag_drop_system.constraints.boundary_canvas = True
        
        # Set preview options
        self.drag_drop_system.preview_config.enabled = True
        self.drag_drop_system.preview_config.show_ghost = True
        self.drag_drop_system.preview_config.opacity = 0.7
        
        # Register drop zones
        self.drag_drop_system.register_drop_zone(
            zone_id="identity_zone",
            x=50, y=50, width=200, height=100,
            zone_type=DropZoneType.CONTAINER,
            accepted_types=["identity"],
            highlight_color="#4CAF50",
            snap_to_center=True
        )
        
        self.drag_drop_system.register_drop_zone(
            zone_id="visual_zone",
            x=300, y=50, width=200, height=100,
            zone_type=DropZoneType.SLOT,
            accepted_types=["visual"],
            highlight_color="#2196F3"
        )
        
        self.drag_drop_system.register_drop_zone(
            zone_id="schedule_zone",
            x=550, y=50, width=200, height=100,
            zone_type=DropZoneType.CONTAINER,
            accepted_types=["schedule"],
            highlight_color="#FF9800"
        )
    
    def _register_sample_components(self):
        """Register some sample components on the canvas."""
        # Identity component
        self.drag_drop_system.register_component(
            canvas_id="main_canvas",
            component_id="char_identity_1",
            x=100, y=200,
            width=150, height=80,
            component_type="identity",
            data={"internal_name": "Artoria"},
            visual_config={
                "fill": "#E3F2FD",
                "outline": "#1976D2",
                "label": "Character Identity",
                "text_color": "#000000"
            }
        )
        
        # Visual component
        self.drag_drop_system.register_component(
            canvas_id="main_canvas",
            component_id="visual_assets_1",
            x=350, y=200,
            width=150, height=80,
            component_type="visual",
            data={"sprite_sheet_path": "assets/sprites.png"},
            visual_config={
                "fill": "#E8F5E9",
                "outline": "#4CAF50",
                "label": "Visual Assets",
                "text_color": "#000000"
            }
        )
        
        # Schedule component
        self.drag_drop_system.register_component(
            canvas_id="main_canvas",
            component_id="schedule_1",
            x=600, y=200,
            width=150, height=80,
            component_type="schedule",
            data={},
            visual_config={
                "fill": "#FFF3E0",
                "outline": "#FF9800",
                "label": "Schedule",
                "text_color": "#000000"
            }
        )
    
    def _setup_callbacks(self):
        """Setup drag-drop event callbacks."""
        def on_drag_start(data):
            self.status_label.config(text=f"Dragging: {data.component_id}")
            self._update_properties(data)
        
        def on_drag_move(data):
            self.status_label.config(text=f"Moving: ({data.current_x:.0f}, {data.current_y:.0f})")
        
        def on_drag_enter(data):
            self.status_label.config(text=f"Entering zone: {data['zone_id']}")
        
        def on_drag_leave(data):
            self.status_label.config(text="Left drop zone")
        
        def on_drop(data):
            zone = data['zone']
            self.status_label.config(text=f"Dropped {data['drag'].component_id} into {zone.zone_id}")
            messagebox.showinfo("Drop Successful", 
                               f"Component dropped successfully!\nZone: {zone.zone_id}\nType: {zone.zone_type.name}")
        
        def on_drop_cancelled(data):
            self.status_label.config(text="Drag cancelled - returned to original position")
        
        self.drag_drop_system.on('on_drag_start', on_drag_start)
        self.drag_drop_system.on('on_drag_move', on_drag_move)
        self.drag_drop_system.on('on_drag_enter', on_drag_enter)
        self.drag_drop_system.on('on_drag_leave', on_drag_leave)
        self.drag_drop_system.on('on_drop', on_drop)
        self.drag_drop_system.on('on_drop_cancelled', on_drop_cancelled)
    
    def _add_component_to_canvas(self, component_type: str):
        """Add a new component to the canvas from the palette."""
        import uuid
        comp_id = f"{component_type}_{uuid.uuid4().hex[:6]}"
        
        colors = {
            "identity": ("#E3F2FD", "#1976D2"),
            "visual": ("#E8F5E9", "#4CAF50"),
            "schedule": ("#FFF3E0", "#FF9800"),
            "dialogue": ("#F3E5F5", "#9C27B0"),
            "gift": ("#FFEBEE", "#F44336")
        }
        
        fill, outline = colors.get(component_type, ("#FFFFFF", "#000000"))
        
        self.drag_drop_system.register_component(
            canvas_id="main_canvas",
            component_id=comp_id,
            x=200, y=350,
            width=150, height=80,
            component_type=component_type,
            visual_config={
                "fill": fill,
                "outline": outline,
                "label": component_type.replace("_", " ").title(),
                "text_color": "#000000"
            }
        )
        
        self.status_label.config(text=f"Added component: {comp_id}")
    
    def _update_properties(self, drag_data):
        """Update properties panel with current selection."""
        self.props_text.delete(1.0, tk.END)
        props = f"""Component: {drag_data.component_id}
Type: {drag_data.component_type}
Canvas: {drag_data.source_canvas}
Position: ({drag_data.current_x:.1f}, {drag_data.current_y:.1f})
Offset: ({drag_data.offset_x:.1f}, {drag_data.offset_y:.1f})
Started: {drag_data.timestamp}
"""
        self.props_text.insert(tk.END, props)
    
    def _show_status(self):
        """Show detailed system status."""
        status = self.drag_drop_system.get_system_status()
        msg = f"""Drag & Drop System Status
=========================
State: {status['state']}
Canvases: {', '.join(status['canvases']) if status['canvases'] else 'None'}
Drop Zones: {status['drop_zones']}
Total Components: {status['total_components']}
History Size: {status['history_size']}
Selected: {status['selected_count']}
"""
        messagebox.showinfo("System Status", msg)


def main():
    """Run the drag-drop demo application."""
    root = tk.Tk()
    
    # Set style
    style = ttk.Style()
    style.theme_use('clam')
    
    app = DragDropDemoApp(root)
    
    # Add instructions
    instructions = """
📌 DRAG & DROP INSTRUCTIONS:
• Click and drag any component to move it
• Components will snap to grid (20px)
• Drop zones highlight when hovering with compatible component
• Press ESC to cancel drag
• Press Ctrl+Z to undo, Ctrl+Y to redo
• Press Delete to remove selected components
• Try dropping components onto colored zones!
"""
    print(instructions)
    
    root.mainloop()


if __name__ == "__main__":
    main()
