"""
Artoria Enterprise - Sci-Fi Themed Context Menu System
Over-engineered for maximum flexibility, sync, and visual impact.
Production-ready with keyboard integration and dynamic option generation.

Note: GUI components require tkinter. Builder classes work without GUI.
"""

try:
    import tkinter as tk
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    tk = None  # type: ignore

from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum, auto
import time

from artoria_enterprise.core.engine import EventEmitter, Priority, StateManager

class MenuItemType(Enum):
    ACTION = auto()
    SEPARATOR = auto()
    SUBMENU = auto()
    CHECKBOX = auto()
    RADIO = auto()

@dataclass(slots=True)
class MenuItemConfig:
    """Configuration for a single menu item with sci-fi styling options."""
    label: str
    action: Optional[Callable] = None
    shortcut: Optional[str] = None
    icon: Optional[str] = None
    enabled: bool = True
    visible: bool = True
    checkable: bool = False
    checked: bool = False
    submenu: Optional[List['MenuItemConfig']] = None
    priority: int = 0
    style_class: str = "default"
    tooltip: Optional[str] = None
    group: Optional[str] = None

class SciFiTheme:
    """Enterprise sci-fi visual theme configuration."""
    
    COLORS = {
        'bg_primary': '#0a0e1a',
        'bg_secondary': '#121826',
        'bg_hover': '#1a2332',
        'bg_active': '#233045',
        'border': '#2d4a6e',
        'border_glow': '#4a9eff',
        'text_primary': '#e0e8f0',
        'text_secondary': '#8899a6',
        'text_accent': '#4a9eff',
        'danger': '#ff4757',
        'success': '#2ed573',
        'warning': '#ffa502',
        'sci_fi_glow': '#00d4ff',
    }
    
    FONTS = {
        'primary': ('Consolas', 10),
        'bold': ('Consolas', 10, 'bold'),
        'title': ('Consolas', 12, 'bold'),
        'mono': ('Courier New', 9),
    }

class ContextMenuBuilder:
    """Fluent builder for constructing complex context menus."""
    
    def __init__(self):
        self._items: List[MenuItemConfig] = []
        self._current_group: Optional[str] = None
    
    def add_action(self, label: str, action: Callable, 
                   shortcut: Optional[str] = None,
                   icon: Optional[str] = None,
                   enabled: bool = True,
                   style_class: str = "default",
                   tooltip: Optional[str] = None) -> 'ContextMenuBuilder':
        item = MenuItemConfig(
            label=label, action=action, shortcut=shortcut,
            icon=icon, enabled=enabled, style_class=style_class,
            tooltip=tooltip, group=self._current_group
        )
        self._items.append(item)
        return self
    
    def add_separator(self) -> 'ContextMenuBuilder':
        self._items.append(MenuItemConfig(label=""))
        return self
    
    def add_submenu(self, label: str, 
                    items: List[MenuItemConfig]) -> 'ContextMenuBuilder':
        self._items.append(MenuItemConfig(
            label=label, submenu=items, 
        ))
        return self
    
    def add_checkbox(self, label: str, action: Callable,
                     checked: bool = False,
                     group: Optional[str] = None) -> 'ContextMenuBuilder':
        item = MenuItemConfig(
            label=label, action=action, checkable=True,
            checked=checked, group=group or self._current_group
        )
        self._items.append(item)
        return self
    
    def set_group(self, group_name: Optional[str]) -> 'ContextMenuBuilder':
        self._current_group = group_name
        return self
    
    def add_danger_action(self, label: str, action: Callable,
                          **kwargs) -> 'ContextMenuBuilder':
        return self.add_action(label, action, style_class="danger", **kwargs)
    
    def add_sci_fi_action(self, label: str, action: Callable,
                          **kwargs) -> 'ContextMenuBuilder':
        return self.add_action(label, action, style_class="sci-fi", **kwargs)
    
    def build(self) -> List[MenuItemConfig]:
        self._items.sort(key=lambda x: x.priority)
        return self._items.copy()

class MenuTemplates:
    """Factory for common menu configurations."""
    
    @staticmethod
    def component_menu(edit_cb, duplicate_cb, delete_cb, 
                       copy_cb, cut_cb, paste_cb) -> List[MenuItemConfig]:
        return ContextMenuBuilder()\
            .add_action("Edit Component", edit_cb, shortcut="Enter", style_class="sci-fi")\
            .add_action("Duplicate", duplicate_cb, shortcut="Ctrl+D")\
            .add_separator()\
            .add_action("Copy", copy_cb, shortcut="Ctrl+C")\
            .add_action("Cut", cut_cb, shortcut="Ctrl+X")\
            .add_action("Paste", paste_cb, shortcut="Ctrl+V")\
            .add_separator()\
            .add_action("Bring to Front", lambda: None)\
            .add_action("Send to Back", lambda: None)\
            .add_separator()\
            .add_danger_action("Delete", delete_cb, shortcut="Del")\
            .build()
    
    @staticmethod
    def canvas_menu(add_component_cb, select_all_cb, 
                    clear_cb, grid_settings_cb) -> List[MenuItemConfig]:
        return ContextMenuBuilder()\
            .add_action("Add Component", add_component_cb, style_class="sci-fi")\
            .add_action("Select All", select_all_cb, shortcut="Ctrl+A")\
            .add_separator()\
            .add_action("Grid Settings", grid_settings_cb)\
            .add_separator()\
            .add_danger_action("Clear Canvas", clear_cb)\
            .build()
    
    @staticmethod
    def multi_select_menu(group_cb, ungroup_cb) -> List[MenuItemConfig]:
        return ContextMenuBuilder()\
            .add_action("Group", group_cb, shortcut="Ctrl+G")\
            .add_action("Ungroup", ungroup_cb, shortcut="Ctrl+Shift+G")\
            .build()
