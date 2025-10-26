"""
Main CLI entry point for MCP to Skill converter.

This module provides the main command-line interface using argparse.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser."""
    parser = argparse.ArgumentParser(
        prog='mcp2skill',
        description='Convert MCP (Model Context Protocol) servers to Claude Skills',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert a single MCP JSON Schema file
  mcp2skill convert schema.json

  # Convert with custom output directory
  mcp2skill convert schema.json -o ./skills

  # Convert with detailed documentation
  mcp2skill convert schema.json --mode detailed

  # Validate an MCP specification
  mcp2skill validate schema.json

  # Batch convert multiple files
  mcp2skill batch ./mcp-servers -o ./skills

  # Enhance existing skill
  mcp2skill enhance ./my-skill --add-examples
        """
    )

    # Add version argument
    parser.add_argument(
        '-v', '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )

    # Add verbose argument
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose output'
    )

    # Create subparsers for commands
    subparsers = parser.add_subparsers(
        dest='command',
        title='Commands',
        description='Available commands',
        help='Command help'
    )

    # Add convert command
    _add_convert_parser(subparsers)

    # Add validate command
    _add_validate_parser(subparsers)

    # Add batch command
    _add_batch_parser(subparsers)

    # Add enhance command
    _add_enhance_parser(subparsers)

    return parser


def _add_convert_parser(subparsers) -> None:
    """Add the convert command parser."""
    convert_parser = subparsers.add_parser(
        'convert',
        help='Convert a single MCP specification to Claude Skill',
        description='Convert an MCP server specification (JSON Schema, Python, or TypeScript) to a Claude Skill package'
    )

    convert_parser.add_argument(
        'input',
        help='Path to MCP source file (JSON, Python, or TypeScript)'
    )

    convert_parser.add_argument(
        '-o', '--output',
        default='output',
        help='Output directory (default: output)'
    )

    convert_parser.add_argument(
        '-n', '--name',
        help='Custom skill name (default: derived from MCP name)'
    )

    convert_parser.add_argument(
        '--mode',
        choices=['concise', 'detailed'],
        default='concise',
        help='Documentation mode (default: concise)'
    )

    convert_parser.add_argument(
        '--no-json',
        action='store_true',
        help='Skip generation of JSON schema files'
    )

    convert_parser.add_argument(
        '--no-zip',
        action='store_true',
        help='Skip creation of ZIP archive'
    )

    convert_parser.add_argument(
        '--description',
        help='Custom skill description'
    )

    convert_parser.add_argument(
        '--tags',
        nargs='+',
        help='Custom tags for the skill'
    )

    convert_parser.add_argument(
        '--author',
        help='Skill author name'
    )

    convert_parser.add_argument(
        '--version',
        help='Skill version (e.g., 1.0.0)'
    )

    convert_parser.add_argument(
        '--validate',
        action='store_true',
        help='Validate output after generation'
    )


def _add_validate_parser(subparsers) -> None:
    """Add the validate command parser."""
    validate_parser = subparsers.add_parser(
        'validate',
        help='Validate an MCP specification or generated Skill',
        description='Validate MCP specifications or Claude Skill packages for correctness and compliance'
    )

    validate_parser.add_argument(
        'input',
        help='Path to MCP source file or Skill directory'
    )

    validate_parser.add_argument(
        '--type',
        choices=['mcp', 'skill', 'auto'],
        default='auto',
        help='Type of validation (default: auto-detect)'
    )

    validate_parser.add_argument(
        '--strict',
        action='store_true',
        help='Enable strict validation (warnings become errors)'
    )

    validate_parser.add_argument(
        '--json',
        action='store_true',
        help='Output validation results as JSON'
    )


def _add_batch_parser(subparsers) -> None:
    """Add the batch command parser."""
    batch_parser = subparsers.add_parser(
        'batch',
        help='Batch convert multiple MCP specifications',
        description='Convert multiple MCP specifications in a directory to Claude Skills'
    )

    batch_parser.add_argument(
        'input_dir',
        help='Directory containing MCP source files'
    )

    batch_parser.add_argument(
        '-o', '--output',
        default='output',
        help='Output directory (default: output)'
    )

    batch_parser.add_argument(
        '--pattern',
        default='*',
        help='File pattern to match (default: *)'
    )

    batch_parser.add_argument(
        '--recursive',
        action='store_true',
        help='Search directories recursively'
    )

    batch_parser.add_argument(
        '--mode',
        choices=['concise', 'detailed'],
        default='concise',
        help='Documentation mode (default: concise)'
    )

    batch_parser.add_argument(
        '--no-json',
        action='store_true',
        help='Skip generation of JSON schema files'
    )

    batch_parser.add_argument(
        '--no-zip',
        action='store_true',
        help='Skip creation of ZIP archives'
    )

    batch_parser.add_argument(
        '--parallel',
        type=int,
        default=1,
        help='Number of parallel conversion workers (default: 1)'
    )

    batch_parser.add_argument(
        '--continue-on-error',
        action='store_true',
        help='Continue processing if individual conversions fail'
    )

    batch_parser.add_argument(
        '--config',
        help='Path to configuration file with metadata overrides'
    )


def _add_enhance_parser(subparsers) -> None:
    """Add the enhance command parser."""
    enhance_parser = subparsers.add_parser(
        'enhance',
        help='Enhance an existing Skill with additional features',
        description='Add examples, improve documentation, or optimize an existing Claude Skill'
    )

    enhance_parser.add_argument(
        'skill_dir',
        help='Path to existing Skill directory'
    )

    enhance_parser.add_argument(
        '--add-examples',
        action='store_true',
        help='Generate synthetic examples for tools'
    )

    enhance_parser.add_argument(
        '--improve-descriptions',
        action='store_true',
        help='Enhance tool and parameter descriptions'
    )

    enhance_parser.add_argument(
        '--optimize-size',
        action='store_true',
        help='Optimize package size by removing redundancy'
    )

    enhance_parser.add_argument(
        '--add-categories',
        action='store_true',
        help='Auto-categorize tools based on names and functionality'
    )

    enhance_parser.add_argument(
        '--validate-schemas',
        action='store_true',
        help='Validate and fix JSON schemas'
    )

    enhance_parser.add_argument(
        '-o', '--output',
        help='Output directory (default: overwrite original)'
    )

    enhance_parser.add_argument(
        '--backup',
        action='store_true',
        help='Create backup before modifying'
    )


def main(argv: Optional[list] = None) -> int:
    """
    Main CLI entry point.

    Args:
        argv: Command line arguments (default: sys.argv)

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    # Parse arguments
    parser = create_parser()
    args = parser.parse_args(argv)

    # Enable verbose logging if requested
    if args.verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)

    # Handle no command
    if not args.command:
        parser.print_help()
        return 0

    # Import and execute command
    try:
        from . import commands

        if args.command == 'convert':
            return commands.convert(args)
        elif args.command == 'validate':
            return commands.validate(args)
        elif args.command == 'batch':
            return commands.batch(args)
        elif args.command == 'enhance':
            return commands.enhance(args)
        else:
            print(f"Unknown command: {args.command}", file=sys.stderr)
            return 1

    except KeyboardInterrupt:
        print("\nOperation cancelled by user", file=sys.stderr)
        return 130

    except Exception as e:
        if args.verbose:
            import traceback
            traceback.print_exc()
        else:
            print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())