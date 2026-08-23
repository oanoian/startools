# Artoria Enterprise Framework

**Enterprise-grade modular architecture for Stardew Valley mod creation tools.**

Version: 2.0.0-enterprise  
License: MIT

## Features

- 🎯 **Drag-and-Drop Components**: Move any module between UI panels seamlessly
- 📋 **Copy-Paste System**: Clone and reuse components across projects
- 🔗 **Pipeline Architecture**: Chain components into reusable processing workflows
- 🧩 **Plugin System**: Hot-load custom modules at runtime
- ✅ **Built-in Validation**: Every component validates data before execution
- 📦 **Serialization**: Export/import component configurations as JSON

## Installation

```bash
# Add to your Python path or install as package
cd /workspace
export PYTHONPATH=/workspace:$PYTHONPATH
```

## Quick Start

```python
from artoria_enterprise import ComponentType, ModuleRegistry, EnterprisePipeline
from artoria_enterprise.components import register_all_components

# Initialize registry with all built-in components
registry = register_all_components()

# List available modules
for module_id in registry.list_modules():
    comp = registry.get_module(module_id)
    print(f"{comp.metadata.name} - {comp.metadata.description}")

# Create a pipeline
pipeline = EnterprisePipeline("CharacterModPipeline")
pipeline.add_stage(registry.get_module("IDENTITY_character_identity_xxxxx"))
pipeline.add_stage(registry.get_module("SCHEDULE_schedule_manager_xxxxx"))

# Execute
result = pipeline.execute(input_data)
```

## Available Components

| Component | Type | Description |
|-----------|------|-------------|
| CharacterIdentity | IDENTITY | Core character attributes (name, gender, age, birthday, home) |
| VisualAsset | VISUAL_ASSET | Sprite sheets and portrait management |
| Schedule | SCHEDULE | Seasonal and weather-based NPC schedules |
| Dialogue | DIALOGUE | Dialogue trees and conversation text |
| GiftTaste | GIFT_TASTE | Gift preferences and reaction messages |
| Animation | ANIMATION | Frame sequences and timing definitions |
| Deployment | DEPLOYMENT | Mod packaging, ZIP export, SMAPI deployment |

## Drag-and-Drop Usage

```python
from artoria_enterprise.components import CharacterIdentityComponent

comp = CharacterIdentityComponent()

# Start drag operation
drag_info = comp.initiate_drag(comp.metadata.module_id)
print(f"Drag token: {drag_info['token']}")

# Register drop zone
comp.register_drop_zone("character_panel", [ComponentType.IDENTITY])

# Complete drop
status = comp.complete_drop(drag_info['token'], "character_panel")
```

## Copy-Paste Usage

```python
from artoria_enterprise.components import DialogueComponent

dialogue = DialogueComponent()
dialogue.add_dialogue("CustomEvent", "Special event line!")

# Copy to clipboard
clip_id = dialogue.copy_to_clipboard(dialogue)

# Paste from clipboard (returns reconstructed component)
cloned = dialogue.paste_from_clipboard(clip_id)

# Clear when done
dialogue.clear_clipboard()
```

## Creating Custom Components

```python
from artoria_enterprise import ModularComponentBase, create_metadata, ComponentType
from typing import Dict, List, Any

class CustomValidator(ModularComponentBase):
    def __init__(self):
        metadata = create_metadata(
            name="Custom Validator",
            component_type=ComponentType.VALIDATION,
            description="Performs custom validation",
            tags=["validation", "custom"]
        )
        super().__init__(metadata)
    
    def execute(self, input_data: Any) -> Any:
        # Your processing logic here
        return input_data
    
    def validate(self, input_data: Any) -> tuple[bool, List[str]]:
        errors = []
        if input_data is None:
            errors.append("Input cannot be None")
        return (len(errors) == 0, errors)

# Register with system
from artoria_enterprise import ModuleRegistry
registry = ModuleRegistry()
validator = CustomValidator()
registry.register_module(validator)
```

## Pipeline Examples

```python
from artoria_enterprise import create_pipeline
from artoria_enterprise.components import (
    CharacterIdentityComponent, ScheduleComponent, 
    DialogueComponent, GiftTasteComponent
)

# Build pipeline with multiple stages
pipeline = create_pipeline(
    "FullCharacterPipeline",
    CharacterIdentityComponent(),
    ScheduleComponent(),
    DialogueComponent(),
    GiftTasteComponent()
)

# Execute the full pipeline
result = pipeline.execute(initial_data)

# Clone for reuse
cloned = pipeline.clone()

# Serialize configuration
config = pipeline.serialize()
```

## Project Structure

```
artoria_enterprise/
├── __init__.py          # Package exports
├── core.py              # Core framework (interfaces, mixins, registry, pipeline)
├── components/
│   └── __init__.py      # Built-in component implementations
├── modules/             # Custom module plugins (auto-discovered)
├── ui/                  # UI integration helpers
├── examples.py          # Usage demonstrations
└── README.md            # This file
```

## API Reference

### Core Classes

- `ComponentType` - Enum of component categories
- `ModuleMetadata` - Component descriptor
- `IModularComponent` - Base interface for all components
- `ModularComponentBase` - Base class with drag-drop and copy-paste
- `ModuleRegistry` - Central module registration and discovery
- `EnterprisePipeline` - Multi-stage processing pipeline

### Key Methods

| Method | Description |
|--------|-------------|
| `execute(data)` | Run component logic |
| `validate(data)` | Check data validity |
| `serialize()` | Export state to dict |
| `deserialize(dict)` | Import state from dict |
| `clone()` | Deep copy component |
| `initiate_drag(id)` | Start drag operation |
| `copy_to_clipboard(comp)` | Copy component |

## Logging

The framework uses Python's logging module. Configure as needed:

```python
import logging
logging.getLogger('ArtoriaEnterprise').setLevel(logging.DEBUG)
```

Logs are written to `artoria_enterprise.log` by default.

## License

MIT License - See LICENSE file for details.

## Support

For issues and feature requests, please open an issue on the repository.
