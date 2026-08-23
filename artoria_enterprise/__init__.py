"""
Artoria Enterprise Framework
=============================
Enterprise-grade modular architecture for Stardew Valley mod creation tools.
Provides drag-and-drop component system, copy-paste reusable modules,
and plugin-based extensibility.

Quick Start:
    from artoria_enterprise import ComponentType, ModuleRegistry, EnterprisePipeline
    from artoria_enterprise.components import register_all_components
    
    # Initialize registry with all built-in components
    registry = register_all_components()
    
    # Create a pipeline
    pipeline = EnterprisePipeline("CharacterModPipeline")
    pipeline.add_stage(registry.get_module("IDENTITY_character_identity_xxxxx"))
    pipeline.add_stage(registry.get_module("VISUAL_ASSET_visual_asset_manager_xxxxx"))
    
    # Execute
    result = pipeline.execute(input_data)

Author: Enterprise Architecture Team
Version: 2.0.0-enterprise
License: MIT
"""

__version__ = "2.0.0-enterprise"
__author__ = "Enterprise Architecture Team"

# Lazy imports to avoid circular dependencies
def __getattr__(name):
    if name == 'ComponentType':
        from .core.component_base import ComponentType
        return ComponentType
    elif name == 'OperationStatus':
        from .core.component_base import OperationStatus
        return OperationStatus
    elif name == 'ModuleMetadata':
        from .core.component_base import ModuleMetadata
        return ModuleMetadata
    elif name == 'IModularComponent':
        from .core.component_base import IModularComponent
        return IModularComponent
    elif name == 'DragDropMixin':
        from .core.mixins import DragDropMixin
        return DragDropMixin
    elif name == 'CopyPasteMixin':
        from .core.mixins import CopyPasteMixin
        return CopyPasteMixin
    elif name == 'ModularComponentBase':
        from .core.component_base import ModularComponentBase
        return ModularComponentBase
    elif name == 'ModuleRegistry':
        from .core.registry import ModuleRegistry
        return ModuleRegistry
    elif name == 'EnterprisePipeline':
        from .core.pipeline import EnterprisePipeline
        return EnterprisePipeline
    elif name == 'create_metadata':
        from .core.component_base import create_metadata
        return create_metadata
    elif name == 'create_pipeline':
        from .core.pipeline import create_pipeline
        return create_pipeline
    elif name == 'logger':
        from .core.logger import logger
        return logger
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    'ComponentType',
    'OperationStatus',
    'ModuleMetadata',
    'IModularComponent',
    'DragDropMixin',
    'CopyPasteMixin',
    'ModularComponentBase',
    'ModuleRegistry',
    'EnterprisePipeline',
    'create_metadata',
    'create_pipeline',
    'logger',
    '__version__',
    '__author__'
]
