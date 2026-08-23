# Artoria Enterprise - UI Module
"""
UI components for the Artoria Enterprise Framework.

Modules:
- drag_drop_advanced: Advanced drag-and-drop system with snap-to-grid, 
  drop zones, undo/redo, and multi-canvas support
- demo_app: Interactive demonstration application
"""

from artoria_enterprise.ui.drag_drop_advanced import (
    AdvancedDragDropSystem,
    DragState,
    SnapMode,
    DropZoneType,
    DragData,
    DropZone,
    DragConstraints,
    DragPreview,
    DragHistoryEntry
)

__all__ = [
    'AdvancedDragDropSystem',
    'DragState',
    'SnapMode',
    'DropZoneType',
    'DragData',
    'DropZone',
    'DragConstraints',
    'DragPreview',
    'DragHistoryEntry'
]

__version__ = '3.0.0-enterprise-dnd'
