"""
Validate command implementation.

This module implements the validate command for validating MCP specifications
and Claude Skill packages.
"""

import json
import sys
from pathlib import Path
from ...src.parsers import ParserFactory
from ...src.validators import MCPValidator, SkillValidator


def validate_command(args) -> int:
    """
    Execute the validate command.

    Args:
        args: Parsed command line arguments

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    try:
        input_path = Path(args.input)

        if not input_path.exists():
            print(f"Error: Path not found: {args.input}", file=sys.stderr)
            return 1

        # Determine validation type
        validation_type = args.type
        if validation_type == 'auto':
            validation_type = _detect_type(input_path)

        if validation_type == 'mcp':
            return _validate_mcp(input_path, args)
        elif validation_type == 'skill':
            return _validate_skill(input_path, args)
        else:
            print(f"Error: Cannot determine validation type for: {args.input}", file=sys.stderr)
            return 1

    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        if hasattr(args, 'verbose') and args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def _detect_type(path: Path) -> str:
    """Detect whether path is an MCP spec or Skill package."""
    if path.is_file():
        # Check if it's a supported MCP source file
        if ParserFactory.supports_file(str(path)):
            return 'mcp'
        # Check if it's SKILL.md
        if path.name == 'SKILL.md':
            return 'skill'
    elif path.is_dir():
        # Check if it's a Skill directory
        if (path / 'SKILL.md').exists():
            return 'skill'

    # Default to MCP for files
    return 'mcp' if path.is_file() else 'skill'


def _validate_mcp(input_path: Path, args) -> int:
    """Validate an MCP specification."""
    print(f"Validating MCP specification: {input_path}")

    # Parse the specification
    try:
        spec = ParserFactory.parse(str(input_path))
        print(f"  ✓ Successfully parsed {spec.source_type.value} source")
    except Exception as e:
        error_msg = f"Failed to parse MCP specification: {e}"
        if args.json:
            result = {
                'valid': False,
                'errors': [error_msg],
                'warnings': []
            }
            print(json.dumps(result, indent=2))
        else:
            print(f"  ✗ {error_msg}", file=sys.stderr)
        return 1

    # Validate the specification
    validator = MCPValidator()
    result = validator.validate(spec)

    # Apply strict mode if requested
    if args.strict and result['warnings']:
        # Convert warnings to errors in strict mode
        result['errors'].extend(result['warnings'])
        result['warnings'] = []
        result['valid'] = len(result['errors']) == 0

    # Output results
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _print_validation_result(result, "MCP Specification")

    return 0 if result['valid'] else 1


def _validate_skill(input_path: Path, args) -> int:
    """Validate a Claude Skill package."""
    # Determine if validating directory or SKILL.md file
    if input_path.is_file() and input_path.name == 'SKILL.md':
        skill_dir = input_path.parent
    else:
        skill_dir = input_path

    print(f"Validating Claude Skill: {skill_dir}")

    # Validate the Skill directory
    validator = SkillValidator()
    result = validator.validate_directory(str(skill_dir))

    # Apply strict mode if requested
    if args.strict and result['warnings']:
        # Convert warnings to errors in strict mode
        result['errors'].extend(result['warnings'])
        result['warnings'] = []
        result['valid'] = len(result['errors']) == 0

    # Output results
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _print_validation_result(result, "Claude Skill")

    return 0 if result['valid'] else 1


def _print_validation_result(result: dict, item_type: str) -> None:
    """Print validation results in human-readable format."""
    print()

    if result['valid']:
        print(f"✅ {item_type} is VALID")
    else:
        print(f"❌ {item_type} is INVALID")

    # Print errors
    if result.get('errors'):
        print(f"\n❌ Errors ({len(result['errors'])}):")
        for error in result['errors']:
            print(f"  - {error}")

    # Print warnings
    if result.get('warnings'):
        print(f"\n⚠️  Warnings ({len(result['warnings'])}):")
        for warning in result['warnings']:
            print(f"  - {warning}")

    # Print statistics
    if result.get('stats'):
        print(f"\n📊 Statistics:")
        stats = result['stats']

        # Format statistics based on type
        if 'tools' in stats:
            print(f"  - Tools: {stats['tools']}")
        if 'total_params' in stats:
            print(f"  - Total Parameters: {stats['total_params']}")
        if 'tools_with_examples' in stats:
            print(f"  - Tools with Examples: {stats['tools_with_examples']}/{stats.get('tools', 0)}")
        if 'deprecated_tools' in stats and stats['deprecated_tools'] > 0:
            print(f"  - Deprecated Tools: {stats['deprecated_tools']}")

        # Skill-specific stats
        if 'skill_md_size' in stats:
            size_kb = stats['skill_md_size'] / 1024
            print(f"  - SKILL.md Size: {size_kb:.1f} KB")
        if 'references_count' in stats:
            print(f"  - Reference Files: {stats['references_count']}")
        if 'total_size' in stats:
            size_kb = stats['total_size'] / 1024
            print(f"  - Total Size: {size_kb:.1f} KB")

        # Parameter type distribution
        if 'param_types' in stats and stats['param_types']:
            print(f"  - Parameter Types:")
            for param_type, count in sorted(stats['param_types'].items()):
                print(f"    • {param_type}: {count}")

    print()  # Final newline for clean output