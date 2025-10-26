"""
Convert command implementation.

This module implements the convert command for converting single MCP specifications
to Claude Skills.
"""

import sys
from pathlib import Path
from typing import Dict, Any, Optional
from ...src.parsers import ParserFactory
from ...src.validators import MCPValidator, SkillValidator
from ...src.generators import PackageGenerator


def convert_command(args) -> int:
    """
    Execute the convert command.

    Args:
        args: Parsed command line arguments

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    try:
        # Validate input file exists
        input_path = Path(args.input)
        if not input_path.exists():
            print(f"Error: Input file not found: {args.input}", file=sys.stderr)
            return 1

        if not input_path.is_file():
            print(f"Error: Input must be a file, not a directory: {args.input}", file=sys.stderr)
            return 1

        print(f"Converting MCP specification: {args.input}")

        # Parse MCP specification
        print("Parsing MCP specification...")
        try:
            spec = ParserFactory.parse(str(input_path))
            print(f"  ✓ Parsed {spec.source_type.value} source: {spec.name}")
            print(f"  ✓ Found {len(spec.tools)} tools")
        except Exception as e:
            print(f"  ✗ Failed to parse: {e}", file=sys.stderr)
            return 1

        # Validate MCP specification
        print("Validating MCP specification...")
        mcp_validator = MCPValidator()
        validation_result = mcp_validator.validate(spec)

        if not validation_result['valid']:
            print("  ✗ MCP validation failed:", file=sys.stderr)
            for error in validation_result['errors']:
                print(f"    - {error}", file=sys.stderr)
            return 1

        if validation_result['warnings']:
            print("  ⚠ Warnings:")
            for warning in validation_result['warnings']:
                print(f"    - {warning}")

        print("  ✓ MCP specification is valid")

        # Prepare metadata overrides
        metadata_overrides = _prepare_metadata_overrides(args)

        # Generate Skill package
        print(f"Generating Claude Skill package...")
        generator = PackageGenerator(
            output_dir=args.output,
            output_mode=args.mode,
            include_json_schemas=not args.no_json,
            create_zip=not args.no_zip
        )

        try:
            package = generator.generate_package(
                spec,
                metadata_overrides,
                output_name=args.name
            )
            print(f"  ✓ Generated SKILL.md ({len(package.skill_md_content)} bytes)")
            print(f"  ✓ Generated {len(package.references)} reference files")
        except Exception as e:
            print(f"  ✗ Failed to generate package: {e}", file=sys.stderr)
            return 1

        # Validate generated Skill if requested
        if args.validate:
            print("Validating generated Skill package...")
            skill_validator = SkillValidator()
            skill_validation = skill_validator.validate(package)

            if not skill_validation['valid']:
                print("  ✗ Skill validation failed:", file=sys.stderr)
                for error in skill_validation['errors']:
                    print(f"    - {error}", file=sys.stderr)
                return 1

            if skill_validation['warnings']:
                print("  ⚠ Warnings:")
                for warning in skill_validation['warnings']:
                    print(f"    - {warning}")

            print("  ✓ Skill package is valid")

        # Print results
        print("\n" + "=" * 50)
        print("CONVERSION SUCCESSFUL")
        print("=" * 50)
        print(f"Skill Name: {package.metadata.name}")
        print(f"Output Directory: {package.output_dir}")

        if package.size_bytes:
            size_kb = package.size_bytes / 1024
            print(f"Package Size: {size_kb:.1f} KB")

        if package.zip_path:
            print(f"ZIP Archive: {package.zip_path}")

        # Print statistics
        if validation_result.get('stats'):
            stats = validation_result['stats']
            print(f"\nStatistics:")
            print(f"  - Tools: {stats.get('tools', 0)}")
            print(f"  - Total Parameters: {stats.get('total_params', 0)}")
            print(f"  - Tools with Examples: {stats.get('tools_with_examples', 0)}")

        # Print usage instructions
        print(f"\nTo use this Skill:")
        print(f"  1. Open Claude (https://claude.ai)")
        print(f"  2. Upload the SKILL.md file from: {package.output_dir}")
        print(f"  3. The skill '{package.metadata.name}' will be available in your conversation")

        return 0

    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def _prepare_metadata_overrides(args) -> Optional[Dict[str, Any]]:
    """Prepare metadata overrides from command line arguments."""
    overrides = {}

    if args.name:
        overrides['name'] = args.name

    if args.description:
        overrides['description'] = args.description

    if args.tags:
        # Ensure tags are lowercase single words
        tags = [tag.lower().replace(' ', '-') for tag in args.tags]
        overrides['tags'] = tags[:10]  # Maximum 10 tags

    if args.author:
        overrides['author'] = args.author

    if args.version:
        overrides['version'] = args.version

    return overrides if overrides else None