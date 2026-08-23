"""
Artoria Enterprise Framework - Usage Examples & Documentation
==============================================================
This module demonstrates the enterprise modular architecture with drag-and-drop,
copy-paste, and pipeline capabilities for Stardew Valley mod creation.
"""

from artoria_enterprise import (
    ComponentType, ModuleRegistry, EnterprisePipeline,
    create_metadata, create_pipeline
)
from artoria_enterprise.components import (
    CharacterIdentityComponent, ScheduleComponent, DialogueComponent,
    GiftTasteComponent, AnimationComponent, DeploymentComponent,
    register_all_components
)


def example_basic_usage():
    """Basic usage: Initialize registry and use components."""
    print("=" * 60)
    print("EXAMPLE 1: Basic Component Registration")
    print("=" * 60)
    
    # Initialize registry with all built-in components
    registry = register_all_components()
    
    # List all available modules
    print("\nAvailable modules:")
    for module_id in registry.list_modules():
        comp = registry.get_module(module_id)
        print(f"  • {comp.metadata.name} ({comp.metadata.component_type.name})")
    
    return registry


def example_drag_drop():
    """Demonstrate drag-and-drop functionality."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Drag-and-Drop Operations")
    print("=" * 60)
    
    identity_comp = CharacterIdentityComponent()
    
    # Initiate drag
    drag_info = identity_comp.initiate_drag(identity_comp.metadata.module_id)
    print(f"\n✓ Drag initiated: {drag_info['component_id']}")
    print(f"  Token: {drag_info['token']}")
    
    # Register a drop zone
    identity_comp.register_drop_zone("character_panel", [ComponentType.IDENTITY])
    print("✓ Drop zone registered: 'character_panel'")
    
    # Complete the drop
    status = identity_comp.complete_drop(drag_info['token'], "character_panel")
    print(f"✓ Drop completed with status: {status.name}")
    
    return identity_comp


def example_copy_paste():
    """Demonstrate copy-paste functionality."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Copy-Paste Operations")
    print("=" * 60)
    
    dialogue_comp = DialogueComponent()
    
    # Add custom dialogue
    dialogue_comp.add_dialogue("CustomEvent", "This is a special event line!")
    
    # Copy to clipboard
    clip_id = dialogue_comp.copy_to_clipboard(dialogue_comp)
    print(f"✓ Copied to clipboard: {clip_id}")
    
    # Note: paste_from_clipboard would reconstruct the component
    # (In full implementation, this would return a new component instance)
    
    # Clear clipboard when done
    dialogue_comp.clear_clipboard()
    print("✓ Clipboard cleared")
    
    return dialogue_comp


def example_pipeline():
    """Demonstrate enterprise pipeline with multiple stages."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Enterprise Pipeline")
    print("=" * 60)
    
    # Create individual components
    identity = CharacterIdentityComponent()
    schedule = ScheduleComponent()
    dialogue = DialogueComponent()
    gifts = GiftTasteComponent()
    
    # Build pipeline
    pipeline = create_pipeline(
        "CharacterModPipeline",
        identity, schedule, dialogue, gifts
    )
    
    print(f"✓ Pipeline created: {pipeline.name}")
    print(f"  Stages: {len(pipeline.stages)}")
    for idx, stage in enumerate(pipeline.stages):
        print(f"    {idx + 1}. {stage.metadata.name}")
    
    # Execute pipeline with sample data
    print("\n✓ Executing pipeline...")
    
    # Set up identity data
    from artoria_enterprise.components import CharacterIdentityData
    identity_data = CharacterIdentityData(
        internal_name="Galahad",
        display_name="Sir Galahad",
        author="ModAuthor",
        gender="Male",
        age="Adult",
        birthday_season="summer",
        birthday_day=14,
        home_location="Town"
    )
    
    result = identity.execute(identity_data)
    print(f"  Identity validated: {result.internal_name}")
    
    # Clone pipeline for reuse
    cloned_pipeline = pipeline.clone()
    print(f"\n✓ Pipeline cloned: {cloned_pipeline.name}")
    
    return pipeline


def example_serialization():
    """Demonstrate serialization/deserialization."""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Serialization & Configuration Export")
    print("=" * 60)
    
    animation = AnimationComponent()
    
    # Serialize component state
    serialized = animation.serialize()
    print(f"✓ Serialized animation component")
    print(f"  Keys: {list(serialized.keys())}")
    print(f"  Animations defined: {len(animation._animations)}")
    
    # Export via registry
    registry = ModuleRegistry()
    registry.register_module(animation)
    
    config_json = registry.export_module_config(animation.metadata.module_id)
    print(f"✓ Exported configuration JSON ({len(config_json)} chars)")
    
    return animation


def example_custom_component():
    """Demonstrate creating a custom component."""
    print("\n" + "=" * 60)
    print("EXAMPLE 6: Creating Custom Components")
    print("=" * 60)
    
    from artoria_enterprise import ModularComponentBase, OperationStatus
    from typing import Dict, List, Any
    
    class CustomValidationComponent(ModularComponentBase):
        """Custom validation component example."""
        
        def __init__(self):
            metadata = create_metadata(
                name="Custom Validator",
                component_type=ComponentType.VALIDATION,
                description="Performs custom validation on character data",
                tags=["validation", "custom", "qa"],
                configurable_properties={
                    "strict_mode": {"type": "boolean"}
                }
            )
            super().__init__(metadata)
            self.strict_mode = True
        
        def execute(self, input_data: Any) -> Any:
            print(f"  Executing validation on: {type(input_data).__name__}")
            return input_data
        
        def validate(self, input_data: Any) -> tuple[bool, List[str]]:
            errors = []
            if input_data is None:
                errors.append("Input data cannot be None")
            return (len(errors) == 0, errors)
    
    # Instantiate and use custom component
    validator = CustomValidationComponent()
    print(f"✓ Created custom component: {validator.metadata.name}")
    print(f"  Type: {validator.metadata.component_type.name}")
    print(f"  Tags: {', '.join(validator.metadata.tags)}")
    
    # Test validation
    is_valid, errors = validator.validate("test data")
    print(f"  Validation result: {'PASS' if is_valid else 'FAIL'}")
    
    return validator


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("ARTORIA ENTERPRISE FRAMEWORK - USAGE DEMONSTRATION")
    print("=" * 60)
    print("\nThis demonstrates the enterprise modular architecture with:")
    print("  • Drag-and-drop component system")
    print("  • Copy-paste reusable modules")
    print("  • Pipeline-based processing")
    print("  • Serialization/Deserialization")
    print("  • Custom component creation")
    print("=" * 60)
    
    # Run all examples
    registry = example_basic_usage()
    example_drag_drop()
    example_copy_paste()
    pipeline = example_pipeline()
    example_serialization()
    example_custom_component()
    
    print("\n" + "=" * 60)
    print("ALL EXAMPLES COMPLETED SUCCESSFULLY!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Integrate components into your UI")
    print("  2. Create custom pipelines for your workflow")
    print("  3. Extend with your own modules")
    print("  4. Use drag-drop and copy-paste in your interface")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
