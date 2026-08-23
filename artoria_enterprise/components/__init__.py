"""
Artoria Enterprise Framework - Component Implementations
=========================================================
Ready-to-use modular components for Character Identity, Visual Assets,
Schedules, Dialogue, Gift Tastes, Animations, and Deployment.
All components support drag-and-drop and copy-paste operations.

Now integrated with Advanced Drag & Drop System (v3.0.0-enterprise-dnd)
"""

from artoria_enterprise.core import (
    ModularComponentBase, ModuleMetadata, OperationStatus,
    ComponentType, create_metadata, logger
)
from artoria_enterprise.ui.drag_drop_advanced import (
    AdvancedDragDropSystem, DragState, SnapMode, DropZoneType,
    DragData, DropZone, DragConstraints, DragPreview
)
from typing import Dict, List, Any, Optional
from dataclasses import dataclass


# =============================================================================
# CHARACTER IDENTITY COMPONENT
# =============================================================================

@dataclass
class CharacterIdentityData:
    internal_name: str = "NewCharacter"
    display_name: str = "Display Name"
    author: str = "ModAuthor"
    version: str = "1.0.0"
    gender: str = "Undefined"
    age: str = "Adult"
    manners: str = "Neutral"
    social_anxiety: str = "Neutral"
    optimism: str = "Neutral"
    can_be_romanced: bool = False
    birthday_season: str = "spring"
    birthday_day: int = 1
    home_location: str = "Town"
    home_x: int = 0
    home_y: int = 0
    home_direction: str = "down"


class CharacterIdentityComponent(ModularComponentBase):
    """Modular component for character identity and demographics."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Character Identity",
            component_type=ComponentType.IDENTITY,
            description="Defines core character attributes: name, gender, age, personality, birthday, home location",
            tags=["identity", "character", "npc", "demographics"],
            configurable_properties={
                "internal_name": {"type": "string", "required": True},
                "display_name": {"type": "string", "required": True},
                "gender": {"type": "enum", "values": ["Male", "Female", "Undefined"]},
                "age": {"type": "enum", "values": ["Adult", "Teen", "Child"]},
                "can_be_romanced": {"type": "boolean"}
            }
        )
        super().__init__(metadata)
        self._data = CharacterIdentityData()
        # Integrate with drag-drop system
        self._drag_drop_system: Optional[AdvancedDragDropSystem] = None
    
    def set_drag_drop_system(self, dnd_system: AdvancedDragDropSystem) -> None:
        """Connect this component to the advanced drag-drop system."""
        self._drag_drop_system = dnd_system
        logger.info(f"Component {self.metadata.name} connected to drag-drop system")
    
    def execute(self, input_data: Optional[CharacterIdentityData] = None) -> CharacterIdentityData:
        if input_data:
            self._data = input_data
        return self._data
    
    def validate(self, input_data: Optional[CharacterIdentityData] = None) -> tuple[bool, List[str]]:
        errors = []
        data = input_data or self._data
        
        if not data.internal_name or ' ' in data.internal_name:
            errors.append("Internal name must not contain spaces")
        if not data.display_name:
            errors.append("Display name is required")
        if data.birthday_day < 1 or data.birthday_day > 28:
            errors.append("Birthday day must be between 1 and 28")
        if data.birthday_season not in ["spring", "summer", "fall", "winter"]:
            errors.append("Invalid birthday season")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base['data'] = {
            'internal_name': self._data.internal_name,
            'display_name': self._data.display_name,
            'author': self._data.author,
            'version': self._data.version,
            'gender': self._data.gender,
            'age': self._data.age,
            'manners': self._data.manners,
            'social_anxiety': self._data.social_anxiety,
            'optimism': self._data.optimism,
            'can_be_romanced': self._data.can_be_romanced,
            'birthday_season': self._data.birthday_season,
            'birthday_day': self._data.birthday_day,
            'home_location': self._data.home_location,
            'home_x': self._data.home_x,
            'home_y': self._data.home_y,
            'home_direction': self._data.home_direction
        }
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'data' in data:
            d = data['data']
            self._data = CharacterIdentityData(
                internal_name=d.get('internal_name', 'NewCharacter'),
                display_name=d.get('display_name', 'Display Name'),
                author=d.get('author', 'ModAuthor'),
                version=d.get('version', '1.0.0'),
                gender=d.get('gender', 'Undefined'),
                age=d.get('age', 'Adult'),
                manners=d.get('manners', 'Neutral'),
                social_anxiety=d.get('social_anxiety', 'Neutral'),
                optimism=d.get('optimism', 'Neutral'),
                can_be_romanced=d.get('can_be_romanced', False),
                birthday_season=d.get('birthday_season', 'spring'),
                birthday_day=d.get('birthday_day', 1),
                home_location=d.get('home_location', 'Town'),
                home_x=d.get('home_x', 0),
                home_y=d.get('home_y', 0),
                home_direction=d.get('home_direction', 'down')
            )


# =============================================================================
# VISUAL ASSET COMPONENT
# =============================================================================

@dataclass
class VisualAssetData:
    sprite_sheet_path: str = ""
    portrait_sheet_path: str = ""
    sprite_width: int = 64
    sprite_height: int = 448
    portrait_width: int = 256
    portrait_height: int = 320
    ground_baseline: int = 32


class VisualAssetComponent(ModularComponentBase):
    """Modular component for visual assets (sprites and portraits)."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Visual Asset Manager",
            component_type=ComponentType.VISUAL_ASSET,
            description="Manages sprite sheets and portrait sheets with validation",
            tags=["assets", "sprites", "portraits", "images"],
            configurable_properties={
                "sprite_sheet_path": {"type": "file", "extension": ".png"},
                "portrait_sheet_path": {"type": "file", "extension": ".png"}
            }
        )
        super().__init__(metadata)
        self._data = VisualAssetData()
    
    def execute(self, input_data: Optional[VisualAssetData] = None) -> VisualAssetData:
        if input_data:
            self._data = input_data
        return self._data
    
    def validate(self, input_data: Optional[VisualAssetData] = None) -> tuple[bool, List[str]]:
        errors = []
        data = input_data or self._data
        
        # Path validations would go here
        if data.sprite_width != 64:
            errors.append(f"Sprite width should be 64, got {data.sprite_width}")
        if data.sprite_height != 448:
            errors.append(f"Sprite height should be 448, got {data.sprite_height}")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base['data'] = {
            'sprite_sheet_path': self._data.sprite_sheet_path,
            'portrait_sheet_path': self._data.portrait_sheet_path,
            'sprite_width': self._data.sprite_width,
            'sprite_height': self._data.sprite_height,
            'portrait_width': self._data.portrait_width,
            'portrait_height': self._data.portrait_height,
            'ground_baseline': self._data.ground_baseline
        }
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'data' in data:
            d = data['data']
            self._data = VisualAssetData(
                sprite_sheet_path=d.get('sprite_sheet_path', ''),
                portrait_sheet_path=d.get('portrait_sheet_path', ''),
                sprite_width=d.get('sprite_width', 64),
                sprite_height=d.get('sprite_height', 448),
                portrait_width=d.get('portrait_width', 256),
                portrait_height=d.get('portrait_height', 320),
                ground_baseline=d.get('ground_baseline', 32)
            )


# =============================================================================
# SCHEDULE COMPONENT
# =============================================================================

class ScheduleComponent(ModularComponentBase):
    """Modular component for NPC schedules by season and weather."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Schedule Manager",
            component_type=ComponentType.SCHEDULE,
            description="Creates and manages seasonal and weather-based NPC schedules",
            tags=["schedule", "routine", "seasonal", "weather"],
            configurable_properties={
                "spring_schedule": {"type": "string"},
                "summer_schedule": {"type": "string"},
                "fall_schedule": {"type": "string"},
                "winter_schedule": {"type": "string"},
                "rain_schedule": {"type": "string"}
            }
        )
        super().__init__(metadata)
        self._schedules = {
            "spring": "0600 Town 0 0 2/1200 Town 0 0 2/1800 Town 0 0 2/2200 Town 0 0 2",
            "summer": "0600 Town 0 0 2/1200 Town 0 0 2/1800 Town 0 0 2/2200 Town 0 0 2",
            "fall": "0600 Town 0 0 2/1200 Town 0 0 2/1800 Town 0 0 2/2200 Town 0 0 2",
            "winter": "0600 Town 0 0 2/1200 Town 0 0 2/1800 Town 0 0 2/2200 Town 0 0 2",
            "rain": "0600 Town 0 0 2/1200 Town 0 0 2/1800 Town 0 0 2/2200 Town 0 0 2"
        }
    
    def execute(self, input_data: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        if input_data:
            self._schedules.update(input_data)
        return self._schedules.copy()
    
    def validate(self, input_data: Optional[Dict[str, str]] = None) -> tuple[bool, List[str]]:
        errors = []
        schedules = input_data or self._schedules
        
        valid_seasons = ["spring", "summer", "fall", "winter", "rain"]
        for season in schedules:
            if season not in valid_seasons:
                errors.append(f"Invalid season key: {season}")
            elif schedules[season]:
                # Basic schedule format validation
                parts = schedules[season].split('/')
                for part in parts:
                    if len(part.split()) < 4:
                        errors.append(f"Invalid schedule entry: {part}")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base['schedules'] = self._schedules.copy()
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'schedules' in data:
            self._schedules = data['schedules'].copy()
    
    def set_schedule(self, season: str, schedule: str) -> None:
        """Set a specific season's schedule."""
        self._schedules[season] = schedule
        logger.info(f"Schedule set for {season}: {schedule[:50]}...")
    
    def get_schedule(self, season: str) -> str:
        """Get a specific season's schedule."""
        return self._schedules.get(season, "")


# =============================================================================
# DIALOGUE COMPONENT
# =============================================================================

class DialogueComponent(ModularComponentBase):
    """Modular component for NPC dialogue trees and responses."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Dialogue Manager",
            component_type=ComponentType.DIALOGUE,
            description="Manages dialogue lines, seasonal dialogue, and heart event text",
            tags=["dialogue", "text", "conversation", "localization"],
            configurable_properties={
                "introduction": {"type": "string"},
                "default_dialogue": {"type": "string"}
            }
        )
        super().__init__(metadata)
        self._dialogue = {
            "Introduction": "Hello! I'm a new resident of the valley.",
            "Mon": "Starting the week strong!",
            "Tue": "Another productive day.",
            "Wed": "Midweek already?",
            "Thu": "Keeping busy as always.",
            "Fri": "Looking forward to the weekend.",
            "Sat": "Enjoying the day off.",
            "Sun": "A peaceful Sunday.",
            "summer_Mon": "Summer heat is no joke!",
            "fall_Mon": "The harvest season approaches.",
            "winter_Mon": "Stay warm out there!",
            "Rainy": "The rain is quite refreshing."
        }
    
    def execute(self, input_data: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        if input_data:
            self._dialogue.update(input_data)
        return self._dialogue.copy()
    
    def validate(self, input_data: Optional[Dict[str, str]] = None) -> tuple[bool, List[str]]:
        errors = []
        dialogue = input_data or self._dialogue
        
        for key, value in dialogue.items():
            if not value:
                errors.append(f"Empty dialogue for key: {key}")
            if len(value) > 500:
                errors.append(f"Dialogue too long for key: {key} (max 500 chars)")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base['dialogue'] = self._dialogue.copy()
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'dialogue' in data:
            self._dialogue = data['dialogue'].copy()
    
    def add_dialogue(self, key: str, text: str) -> None:
        """Add or update a dialogue line."""
        self._dialogue[key] = text
        logger.info(f"Dialogue added: {key}")
    
    def remove_dialogue(self, key: str) -> bool:
        """Remove a dialogue line."""
        if key in self._dialogue:
            del self._dialogue[key]
            return True
        return False


# =============================================================================
# GIFT TASTE COMPONENT
# =============================================================================

class GiftTasteComponent(ModularComponentBase):
    """Modular component for NPC gift preferences and reactions."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Gift Taste Manager",
            component_type=ComponentType.GIFT_TASTE,
            description="Configures loved, liked, disliked, and hated gifts with custom reactions",
            tags=["gifts", "preferences", "reactions", "items"],
            configurable_properties={
                "loved_speech": {"type": "string"},
                "liked_speech": {"type": "string"},
                "disliked_speech": {"type": "string"},
                "hated_speech": {"type": "string"}
            }
        )
        super().__init__(metadata)
        self._loved_gifts = ["Emerald", "Ruby", "Diamond"]
        self._liked_gifts = ["Apple", "Bread", "Salad"]
        self._disliked_gifts = ["Clay", "Sap", "Wild Horseradish"]
        self._hated_gifts = ["Trash", "Broken Glasses", "Soggy Newspaper"]
        self._loved_speech = "Oh my! This is absolutely wonderful! Thank you!"
        self._liked_speech = "This is nice. Thank you kindly."
        self._disliked_speech = "Um... I appreciate the thought, I suppose."
        self._hated_speech = "...Why would you give me this?"
    
    def execute(self, input_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if input_data:
            if 'loved' in input_data:
                self._loved_gifts = input_data['loved']
            if 'liked' in input_data:
                self._liked_gifts = input_data['liked']
            if 'disliked' in input_data:
                self._disliked_gifts = input_data['disliked']
            if 'hated' in input_data:
                self._hated_gifts = input_data['hated']
        
        return {
            'loved': self._loved_gifts.copy(),
            'liked': self._liked_gifts.copy(),
            'disliked': self._disliked_gifts.copy(),
            'hated': self._hated_gifts.copy(),
            'loved_speech': self._loved_speech,
            'liked_speech': self._liked_speech,
            'disliked_speech': self._disliked_speech,
            'hated_speech': self._hated_speech
        }
    
    def validate(self, input_data: Optional[Dict[str, Any]] = None) -> tuple[bool, List[str]]:
        errors = []
        
        # Check for duplicate items across categories
        all_items = []
        all_items.extend(self._loved_gifts)
        all_items.extend(self._liked_gifts)
        all_items.extend(self._disliked_gifts)
        all_items.extend(self._hated_gifts)
        
        if len(all_items) != len(set(all_items)):
            errors.append("Duplicate items found across gift categories")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base.update({
            'loved_gifts': self._loved_gifts.copy(),
            'liked_gifts': self._liked_gifts.copy(),
            'disliked_gifts': self._disliked_gifts.copy(),
            'hated_gifts': self._hated_gifts.copy(),
            'loved_speech': self._loved_speech,
            'liked_speech': self._liked_speech,
            'disliked_speech': self._disliked_speech,
            'hated_speech': self._hated_speech
        })
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'loved_gifts' in data:
            self._loved_gifts = data['loved_gifts'].copy()
        if 'liked_gifts' in data:
            self._liked_gifts = data['liked_gifts'].copy()
        if 'disliked_gifts' in data:
            self._disliked_gifts = data['disliked_gifts'].copy()
        if 'hated_gifts' in data:
            self._hated_gifts = data['hated_gifts'].copy()
        if 'loved_speech' in data:
            self._loved_speech = data['loved_speech']
        if 'liked_speech' in data:
            self._liked_speech = data['liked_speech']
        if 'disliked_speech' in data:
            self._disliked_speech = data['disliked_speech']
        if 'hated_speech' in data:
            self._hated_speech = data['hated_speech']


# =============================================================================
# ANIMATION COMPONENT
# =============================================================================

class AnimationComponent(ModularComponentBase):
    """Modular component for animation definitions and frame sequences."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Animation Manager",
            component_type=ComponentType.ANIMATION,
            description="Defines custom animations with frame sequences, intervals, and loop settings",
            tags=["animation", "frames", "sequences", "timing"],
            configurable_properties={
                "frame_interval": {"type": "integer", "min": 50, "max": 1000},
                "loop": {"type": "boolean"}
            }
        )
        super().__init__(metadata)
        self._animations = {
            "flute_patio": {"interval": 175, "frames": [16, 17, 18, 19], "loop": True},
            "gaming": {"interval": 200, "frames": [20, 21, 22, 23], "loop": True},
            "band_dance": {"interval": 150, "frames": [34, 35, 34, 35], "loop": True},
            "wedding_ceremony": {"interval": 250, "frames": [36, 37, 38, 39], "loop": False},
            "flower_dance": {"interval": 175, "frames": [40, 41, 42, 43, 44, 45, 46, 47], "loop": True},
            "sleep_pose": {"interval": 1000, "frames": [52], "loop": False}
        }
    
    def execute(self, input_data: Optional[Dict[str, Dict]] = None) -> Dict[str, Dict]:
        if input_data:
            self._animations.update(input_data)
        return self._animations.copy()
    
    def validate(self, input_data: Optional[Dict[str, Dict]] = None) -> tuple[bool, List[str]]:
        errors = []
        animations = input_data or self._animations
        
        for name, anim in animations.items():
            if 'frames' not in anim:
                errors.append(f"Animation '{name}' missing frames")
            elif not isinstance(anim['frames'], list) or len(anim['frames']) == 0:
                errors.append(f"Animation '{name}' has invalid frames")
            if 'interval' not in anim:
                errors.append(f"Animation '{name}' missing interval")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base['animations'] = self._animations.copy()
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'animations' in data:
            self._animations = data['animations'].copy()
    
    def add_animation(self, name: str, frames: List[int], interval: int = 175, loop: bool = True) -> None:
        """Add a new animation definition."""
        self._animations[name] = {
            "interval": interval,
            "frames": frames,
            "loop": loop
        }
        logger.info(f"Animation added: {name} ({len(frames)} frames)")
    
    def remove_animation(self, name: str) -> bool:
        """Remove an animation definition."""
        if name in self._animations:
            del self._animations[name]
            return True
        return False


# =============================================================================
# DEPLOYMENT COMPONENT
# =============================================================================

class DeploymentComponent(ModularComponentBase):
    """Modular component for mod packaging and deployment."""
    
    def __init__(self):
        metadata = create_metadata(
            name="Deployment Manager",
            component_type=ComponentType.DEPLOYMENT,
            description="Handles mod packaging, ZIP export, and SMAPI deployment",
            tags=["deployment", "packaging", "export", "smapi"],
            configurable_properties={
                "output_directory": {"type": "path"},
                "deploy_to_smapi": {"type": "boolean"},
                "create_zip": {"type": "boolean"}
            }
        )
        super().__init__(metadata)
        self._output_dir = ""
        self._deploy_to_smapi = False
        self._create_zip = True
        self._smapi_path = ""
    
    def execute(self, input_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if input_data:
            if 'output_dir' in input_data:
                self._output_dir = input_data['output_dir']
            if 'deploy_to_smapi' in input_data:
                self._deploy_to_smapi = input_data['deploy_to_smapi']
            if 'create_zip' in input_data:
                self._create_zip = input_data['create_zip']
            if 'smapi_path' in input_data:
                self._smapi_path = input_data['smapi_path']
        
        return {
            'output_dir': self._output_dir,
            'deploy_to_smapi': self._deploy_to_smapi,
            'create_zip': self._create_zip,
            'smapi_path': self._smapi_path
        }
    
    def validate(self, input_data: Optional[Dict[str, Any]] = None) -> tuple[bool, List[str]]:
        errors = []
        
        if self._deploy_to_smapi and not self._smapi_path:
            errors.append("SMAPI path required for deployment")
        
        return (len(errors) == 0, errors)
    
    def serialize(self) -> Dict[str, Any]:
        base = super().serialize()
        base.update({
            'output_dir': self._output_dir,
            'deploy_to_smapi': self._deploy_to_smapi,
            'create_zip': self._create_zip,
            'smapi_path': self._smapi_path
        })
        return base
    
    def deserialize(self, data: Dict[str, Any]) -> None:
        super().deserialize(data)
        if 'output_dir' in data:
            self._output_dir = data['output_dir']
        if 'deploy_to_smapi' in data:
            self._deploy_to_smapi = data['deploy_to_smapi']
        if 'create_zip' in data:
            self._create_zip = data['create_zip']
        if 'smapi_path' in data:
            self._smapi_path = data['smapi_path']


# Factory function for easy registration
def register_all_components(registry=None):
    """Register all built-in components with the module registry."""
    from artoria_enterprise.core import ModuleRegistry
    
    if registry is None:
        registry = ModuleRegistry()
    
    components = [
        CharacterIdentityComponent(),
        VisualAssetComponent(),
        ScheduleComponent(),
        DialogueComponent(),
        GiftTasteComponent(),
        AnimationComponent(),
        DeploymentComponent()
    ]
    
    for comp in components:
        registry.register_module(comp)
    
    logger.info(f"Registered {len(components)} enterprise components")
    return registry


__all__ = [
    'CharacterIdentityData',
    'CharacterIdentityComponent',
    'VisualAssetData',
    'VisualAssetComponent',
    'ScheduleComponent',
    'DialogueComponent',
    'GiftTasteComponent',
    'AnimationComponent',
    'DeploymentComponent',
    'register_all_components'
]
