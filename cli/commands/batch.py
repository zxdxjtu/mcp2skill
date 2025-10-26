"""
Batch command implementation.

This module implements the batch command for converting multiple MCP specifications
to Claude Skills in batch.
"""

import json
import sys
import concurrent.futures
from pathlib import Path
from typing import List, Dict, Any, Tuple
from ...src.parsers import ParserFactory
from ...src.validators import MCPValidator
from ...src.generators import PackageGenerator


def batch_command(args) -> int:
    """
    Execute the batch command.

    Args:
        args: Parsed command line arguments

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    try:
        input_dir = Path(args.input_dir)

        if not input_dir.exists():
            print(f"Error: Directory not found: {args.input_dir}", file=sys.stderr)
            return 1

        if not input_dir.is_dir():
            print(f"Error: Input must be a directory: {args.input_dir}", file=sys.stderr)
            return 1

        print(f"Batch converting MCP specifications from: {args.input_dir}")

        # Find MCP source files
        source_files = _find_source_files(input_dir, args.pattern, args.recursive)

        if not source_files:
            print(f"No MCP source files found matching pattern: {args.pattern}")
            return 0

        print(f"Found {len(source_files)} MCP source files")

        # Load configuration if provided
        metadata_overrides = {}
        if args.config:
            metadata_overrides = _load_config(args.config)

        # Prepare generator
        generator = PackageGenerator(
            output_dir=args.output,
            output_mode=args.mode,
            include_json_schemas=not args.no_json,
            create_zip=not args.no_zip
        )

        # Process files
        results = []
        if args.parallel > 1:
            # Parallel processing
            print(f"Processing with {args.parallel} workers...")
            results = _process_parallel(
                source_files,
                generator,
                metadata_overrides,
                args.parallel,
                args.continue_on_error
            )
        else:
            # Sequential processing
            print("Processing sequentially...")
            results = _process_sequential(
                source_files,
                generator,
                metadata_overrides,
                args.continue_on_error
            )

        # Print summary
        _print_summary(results)

        # Determine exit code
        failed_count = sum(1 for _, success, _ in results if not success)
        if failed_count > 0 and not args.continue_on_error:
            return 1

        return 0

    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        if hasattr(args, 'verbose') and args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def _find_source_files(input_dir: Path, pattern: str, recursive: bool) -> List[Path]:
    """Find MCP source files in directory."""
    files = []

    # Use glob pattern
    if recursive:
        glob_pattern = f"**/{pattern}" if pattern != '*' else '**/*'
        candidates = input_dir.rglob(glob_pattern) if pattern == '*' else input_dir.glob(glob_pattern)
    else:
        candidates = input_dir.glob(pattern)

    # Filter for supported files
    for path in candidates:
        if path.is_file() and ParserFactory.supports_file(str(path)):
            files.append(path)

    return sorted(files)


def _load_config(config_path: str) -> Dict[str, Dict[str, Any]]:
    """Load metadata overrides from configuration file."""
    config_file = Path(config_path)

    if not config_file.exists():
        print(f"Warning: Config file not found: {config_path}")
        return {}

    try:
        with open(config_file, 'r') as f:
            if config_file.suffix == '.json':
                config = json.load(f)
            else:
                # Assume YAML
                import yaml
                config = yaml.safe_load(f)

        print(f"Loaded configuration from: {config_path}")
        return config.get('overrides', {})

    except Exception as e:
        print(f"Warning: Failed to load config: {e}")
        return {}


def _process_sequential(
    source_files: List[Path],
    generator: PackageGenerator,
    metadata_overrides: Dict[str, Dict[str, Any]],
    continue_on_error: bool
) -> List[Tuple[Path, bool, str]]:
    """Process files sequentially."""
    results = []

    for i, source_file in enumerate(source_files, 1):
        print(f"\n[{i}/{len(source_files)}] Processing: {source_file.name}")

        success, message = _convert_single_file(
            source_file,
            generator,
            metadata_overrides
        )

        results.append((source_file, success, message))

        if not success and not continue_on_error:
            print(f"  ✗ {message}", file=sys.stderr)
            print("Stopping batch due to error (use --continue-on-error to continue)")
            break

        if success:
            print(f"  ✓ {message}")
        else:
            print(f"  ✗ {message}", file=sys.stderr)

    return results


def _process_parallel(
    source_files: List[Path],
    generator: PackageGenerator,
    metadata_overrides: Dict[str, Dict[str, Any]],
    max_workers: int,
    continue_on_error: bool
) -> List[Tuple[Path, bool, str]]:
    """Process files in parallel."""
    results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_file = {
            executor.submit(
                _convert_single_file,
                source_file,
                generator,
                metadata_overrides
            ): source_file
            for source_file in source_files
        }

        # Collect results
        for future in concurrent.futures.as_completed(future_to_file):
            source_file = future_to_file[future]

            try:
                success, message = future.result()
                results.append((source_file, success, message))

                if success:
                    print(f"  ✓ {source_file.name}: {message}")
                else:
                    print(f"  ✗ {source_file.name}: {message}", file=sys.stderr)

                if not success and not continue_on_error:
                    # Cancel remaining tasks
                    for f in future_to_file:
                        f.cancel()
                    break

            except Exception as e:
                results.append((source_file, False, str(e)))
                print(f"  ✗ {source_file.name}: {e}", file=sys.stderr)

                if not continue_on_error:
                    for f in future_to_file:
                        f.cancel()
                    break

    return results


def _convert_single_file(
    source_file: Path,
    generator: PackageGenerator,
    metadata_overrides: Dict[str, Dict[str, Any]]
) -> Tuple[bool, str]:
    """
    Convert a single MCP file to Skill.

    Returns:
        Tuple of (success, message)
    """
    try:
        # Parse MCP specification
        spec = ParserFactory.parse(str(source_file))

        # Validate MCP
        validator = MCPValidator()
        validation = validator.validate(spec)

        if not validation['valid']:
            errors = '; '.join(validation['errors'][:3])  # First 3 errors
            return False, f"Invalid MCP: {errors}"

        # Get metadata overrides for this spec
        overrides = metadata_overrides.get(spec.name)

        # Generate package
        package = generator.generate_package(spec, overrides)

        # Return success with info
        size_kb = package.size_bytes / 1024 if package.size_bytes else 0
        return True, f"Generated {spec.name} ({size_kb:.1f} KB)"

    except Exception as e:
        return False, str(e)


def _print_summary(results: List[Tuple[Path, bool, str]]) -> None:
    """Print batch processing summary."""
    print("\n" + "=" * 60)
    print("BATCH CONVERSION SUMMARY")
    print("=" * 60)

    successful = [r for r in results if r[1]]
    failed = [r for r in results if not r[1]]

    print(f"Total Files: {len(results)}")
    print(f"✓ Successful: {len(successful)}")
    print(f"✗ Failed: {len(failed)}")

    if successful:
        print(f"\n✓ Successfully converted:")
        for path, _, message in successful[:10]:  # Show first 10
            print(f"  - {path.name}")
        if len(successful) > 10:
            print(f"  ... and {len(successful) - 10} more")

    if failed:
        print(f"\n✗ Failed conversions:")
        for path, _, message in failed:
            print(f"  - {path.name}: {message}")

    # Success rate
    if results:
        success_rate = (len(successful) / len(results)) * 100
        print(f"\nSuccess Rate: {success_rate:.1f}%")

    print()