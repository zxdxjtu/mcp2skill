"""
Enhance command implementation.

This module implements the enhance command for improving existing Claude Skills
with additional features and optimizations.
"""

import sys
import json
import shutil
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
import yaml
from ...src.models.skill_package import SkillMetadata, ToolReference
from ...src.validators import SkillValidator
from ...src.utils.text_utils import truncate_text, generate_slug


def enhance_command(args) -> int:
    """
    Execute the enhance command.

    Args:
        args: Parsed command line arguments

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    try:
        skill_dir = Path(args.skill_dir)

        if not skill_dir.exists():
            print(f"Error: Skill directory not found: {args.skill_dir}", file=sys.stderr)
            return 1

        if not skill_dir.is_dir():
            print(f"Error: Path must be a directory: {args.skill_dir}", file=sys.stderr)
            return 1

        skill_md_path = skill_dir / "SKILL.md"
        if not skill_md_path.exists():
            print(f"Error: SKILL.md not found in: {args.skill_dir}", file=sys.stderr)
            return 1

        print(f"Enhancing Claude Skill: {args.skill_dir}")

        # Create backup if requested
        if args.backup:
            _create_backup(skill_dir)

        # Determine output directory
        output_dir = Path(args.output) if args.output else skill_dir

        # Load existing Skill
        skill_content, metadata, references = _load_skill(skill_dir)

        # Track enhancements
        enhancements_made = []

        # Apply enhancements
        if args.add_examples:
            print("Adding synthetic examples...")
            skill_content, refs_updated = _add_examples(skill_content, references)
            if refs_updated:
                references = refs_updated
                enhancements_made.append("Added examples")

        if args.improve_descriptions:
            print("Improving descriptions...")
            skill_content, refs_updated = _improve_descriptions(skill_content, references)
            if refs_updated:
                references = refs_updated
                enhancements_made.append("Improved descriptions")

        if args.optimize_size:
            print("Optimizing package size...")
            skill_content, refs_updated = _optimize_size(skill_content, references)
            if refs_updated:
                references = refs_updated
                enhancements_made.append("Optimized size")

        if args.add_categories:
            print("Auto-categorizing tools...")
            skill_content, refs_updated = _add_categories(skill_content, references)
            if refs_updated:
                references = refs_updated
                enhancements_made.append("Added categories")

        if args.validate_schemas:
            print("Validating JSON schemas...")
            refs_updated = _validate_schemas(references)
            if refs_updated:
                references = refs_updated
                enhancements_made.append("Validated schemas")

        # Save enhanced Skill
        if enhancements_made:
            print(f"\nSaving enhanced Skill to: {output_dir}")
            _save_skill(output_dir, skill_content, references)

            # Validate enhanced Skill
            print("Validating enhanced Skill...")
            validator = SkillValidator()
            result = validator.validate_directory(str(output_dir))

            if not result['valid']:
                print("  ⚠️  Warning: Enhanced Skill has validation issues:")
                for error in result['errors']:
                    print(f"    - {error}")
            else:
                print("  ✓ Enhanced Skill is valid")

            # Print summary
            print("\n" + "=" * 50)
            print("ENHANCEMENT COMPLETE")
            print("=" * 50)
            print(f"Enhancements applied: {', '.join(enhancements_made)}")

            if output_dir != skill_dir:
                print(f"Enhanced Skill saved to: {output_dir}")
            else:
                print("Original Skill updated in place")

            if args.backup:
                backup_dir = skill_dir.parent / f"{skill_dir.name}.backup"
                print(f"Backup created at: {backup_dir}")

        else:
            print("\nNo enhancements were applied (all features may already be present)")

        return 0

    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        if hasattr(args, 'verbose') and args.verbose:
            import traceback
            traceback.print_exc()
        return 1


def _create_backup(skill_dir: Path) -> None:
    """Create a backup of the Skill directory."""
    backup_dir = skill_dir.parent / f"{skill_dir.name}.backup"

    # Remove existing backup if it exists
    if backup_dir.exists():
        shutil.rmtree(backup_dir)

    # Create backup
    shutil.copytree(skill_dir, backup_dir)
    print(f"  ✓ Created backup at: {backup_dir}")


def _load_skill(skill_dir: Path) -> tuple[str, Dict[str, Any], List[Dict[str, Any]]]:
    """Load existing Skill content and metadata."""
    # Load SKILL.md
    skill_md_path = skill_dir / "SKILL.md"
    with open(skill_md_path, 'r', encoding='utf-8') as f:
        skill_content = f.read()

    # Extract metadata from frontmatter
    metadata = {}
    if skill_content.startswith('---'):
        end_marker = skill_content.find('\n---', 4)
        if end_marker != -1:
            yaml_content = skill_content[4:end_marker]
            metadata = yaml.safe_load(yaml_content)

    # Load references
    references = []
    refs_dir = skill_dir / "references"
    if refs_dir.exists():
        for md_file in refs_dir.glob("*.md"):
            with open(md_file, 'r', encoding='utf-8') as f:
                ref_content = f.read()

            # Check for corresponding JSON
            json_file = md_file.with_suffix('.json')
            json_schema = None
            if json_file.exists():
                with open(json_file, 'r') as f:
                    json_schema = json.load(f)

            references.append({
                'tool_name': md_file.stem,
                'markdown_content': ref_content,
                'json_schema': json_schema,
                'file_path_md': f"references/{md_file.name}",
                'file_path_json': f"references/{json_file.name}" if json_schema else None
            })

    return skill_content, metadata, references


def _save_skill(output_dir: Path, skill_content: str, references: List[Dict[str, Any]]) -> None:
    """Save enhanced Skill to output directory."""
    # Create output directory if needed
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save SKILL.md
    skill_md_path = output_dir / "SKILL.md"
    with open(skill_md_path, 'w', encoding='utf-8') as f:
        f.write(skill_content)

    # Save references
    refs_dir = output_dir / "references"
    refs_dir.mkdir(parents=True, exist_ok=True)

    for ref in references:
        # Save markdown
        md_path = output_dir / ref['file_path_md']
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(ref['markdown_content'])

        # Save JSON if present
        if ref.get('json_schema') and ref.get('file_path_json'):
            json_path = output_dir / ref['file_path_json']
            with open(json_path, 'w') as f:
                json.dump(ref['json_schema'], f, indent=2)


def _add_examples(skill_content: str, references: List[Dict[str, Any]]) -> tuple[str, Optional[List[Dict[str, Any]]]]:
    """Add synthetic examples to tools that lack them."""
    enhanced_refs = []
    examples_added = 0

    for ref in references:
        ref_content = ref['markdown_content']

        # Check if examples already exist
        if '## Examples' in ref_content or '### Example' in ref_content:
            enhanced_refs.append(ref)
            continue

        # Generate synthetic examples
        tool_name = ref['tool_name']
        examples_section = _generate_examples(tool_name, ref.get('json_schema'))

        if examples_section:
            # Add examples to reference
            ref_content += f"\n\n{examples_section}"
            ref['markdown_content'] = ref_content
            examples_added += 1

        enhanced_refs.append(ref)

    if examples_added > 0:
        print(f"  ✓ Added examples to {examples_added} tools")
        return skill_content, enhanced_refs

    return skill_content, None


def _generate_examples(tool_name: str, json_schema: Optional[Dict[str, Any]]) -> str:
    """Generate synthetic examples for a tool."""
    examples = ["## Examples\n"]

    # Generate based on tool name patterns
    if 'create' in tool_name.lower():
        examples.append("### Create a new item")
        examples.append("```json")
        examples.append(json.dumps({
            "name": "example-item",
            "description": "An example item"
        }, indent=2))
        examples.append("```")

    elif 'get' in tool_name.lower() or 'fetch' in tool_name.lower():
        examples.append("### Retrieve an item")
        examples.append("```json")
        examples.append(json.dumps({
            "id": "item-123"
        }, indent=2))
        examples.append("```")

    elif 'update' in tool_name.lower():
        examples.append("### Update an existing item")
        examples.append("```json")
        examples.append(json.dumps({
            "id": "item-123",
            "name": "updated-name"
        }, indent=2))
        examples.append("```")

    elif 'delete' in tool_name.lower() or 'remove' in tool_name.lower():
        examples.append("### Remove an item")
        examples.append("```json")
        examples.append(json.dumps({
            "id": "item-123"
        }, indent=2))
        examples.append("```")

    else:
        # Generic example based on schema
        if json_schema and 'properties' in json_schema:
            examples.append("### Basic usage")
            examples.append("```json")

            # Build example from schema
            example_input = {}
            for prop_name, prop_schema in json_schema['properties'].items():
                if prop_schema.get('type') == 'string':
                    example_input[prop_name] = f"example-{prop_name}"
                elif prop_schema.get('type') == 'number':
                    example_input[prop_name] = 123
                elif prop_schema.get('type') == 'boolean':
                    example_input[prop_name] = True
                elif prop_schema.get('type') == 'array':
                    example_input[prop_name] = []
                elif prop_schema.get('type') == 'object':
                    example_input[prop_name] = {}

            examples.append(json.dumps(example_input, indent=2))
            examples.append("```")

    return "\n".join(examples) if len(examples) > 1 else ""


def _improve_descriptions(skill_content: str, references: List[Dict[str, Any]]) -> tuple[str, Optional[List[Dict[str, Any]]]]:
    """Improve tool and parameter descriptions."""
    improvements_made = False

    # Improve main skill description
    if '---' in skill_content:
        # Extract and improve frontmatter
        end_marker = skill_content.find('\n---', 4)
        if end_marker != -1:
            frontmatter = skill_content[4:end_marker]
            content_after = skill_content[end_marker + 4:]

            # Improve description
            improved = False
            lines = frontmatter.split('\n')
            for i, line in enumerate(lines):
                if line.startswith('description:'):
                    desc = line[12:].strip().strip('"\'')
                    if not desc.startswith('Use when'):
                        lines[i] = f'description: "Use when you need to {desc.lower()}"'
                        improved = True
                        break

            if improved:
                skill_content = f"---\n{chr(10).join(lines)}\n---{content_after}"
                improvements_made = True

    # Improve reference descriptions
    enhanced_refs = []
    for ref in references:
        ref_content = ref['markdown_content']
        improved = False

        # Improve parameter descriptions that are too short
        ref_lines = ref_content.split('\n')
        for i, line in enumerate(ref_lines):
            if line.startswith('**Type**:') and i > 0:
                # Check previous line for description
                prev_line = ref_lines[i - 1]
                if len(prev_line) < 20 and not prev_line.startswith('#'):
                    # Enhance description
                    param_match = re.search(r'### `(\w+)`', ref_lines[i - 2] if i >= 2 else '')
                    if param_match:
                        param_name = param_match.group(1)
                        enhanced_desc = f"The {param_name} parameter for this operation"
                        ref_lines[i - 1] = enhanced_desc
                        improved = True

        if improved:
            ref['markdown_content'] = '\n'.join(ref_lines)
            improvements_made = True

        enhanced_refs.append(ref)

    if improvements_made:
        print(f"  ✓ Improved descriptions")
        return skill_content, enhanced_refs if references != enhanced_refs else None

    return skill_content, None


def _optimize_size(skill_content: str, references: List[Dict[str, Any]]) -> tuple[str, Optional[List[Dict[str, Any]]]]:
    """Optimize package size by removing redundancy."""
    original_size = len(skill_content.encode('utf-8'))

    # Remove excessive whitespace
    skill_content = re.sub(r'\n{3,}', '\n\n', skill_content)

    # Remove redundant information in references
    enhanced_refs = []
    for ref in references:
        ref_content = ref['markdown_content']

        # Remove excessive blank lines
        ref_content = re.sub(r'\n{3,}', '\n\n', ref_content)

        # Remove very long code blocks if they're duplicated in JSON
        if ref.get('json_schema'):
            # Remove large schema dumps from markdown if JSON exists
            ref_content = re.sub(
                r'```json\n.{500,}\n```',
                '```json\n// See accompanying .json file for full schema\n```',
                ref_content,
                flags=re.DOTALL
            )

        ref['markdown_content'] = ref_content
        enhanced_refs.append(ref)

    new_size = len(skill_content.encode('utf-8'))
    if new_size < original_size:
        saved_kb = (original_size - new_size) / 1024
        print(f"  ✓ Optimized size (saved {saved_kb:.1f} KB)")
        return skill_content, enhanced_refs

    return skill_content, None


def _add_categories(skill_content: str, references: List[Dict[str, Any]]) -> tuple[str, Optional[List[Dict[str, Any]]]]:
    """Auto-categorize tools based on names and functionality."""
    categories_added = 0
    enhanced_refs = []

    for ref in references:
        if 'category' not in ref or not ref.get('category'):
            tool_name = ref['tool_name']
            category = _infer_category(tool_name)

            if category:
                # Add category to reference
                ref_content = ref['markdown_content']
                lines = ref_content.split('\n')

                # Find where to insert category
                for i, line in enumerate(lines):
                    if line.startswith('# '):
                        # Insert after title
                        lines.insert(i + 1, f"\n**Category**: {category}")
                        ref['markdown_content'] = '\n'.join(lines)
                        ref['category'] = category
                        categories_added += 1
                        break

        enhanced_refs.append(ref)

    if categories_added > 0:
        print(f"  ✓ Added categories to {categories_added} tools")
        return skill_content, enhanced_refs

    return skill_content, None


def _infer_category(tool_name: str) -> Optional[str]:
    """Infer tool category from name."""
    name_lower = tool_name.lower()

    # Category patterns
    patterns = {
        'Data Management': ['create', 'read', 'update', 'delete', 'get', 'set', 'list'],
        'File Operations': ['file', 'directory', 'path', 'read', 'write', 'save'],
        'Network': ['request', 'fetch', 'api', 'http', 'url', 'download', 'upload'],
        'Authentication': ['auth', 'login', 'logout', 'token', 'session', 'password'],
        'Database': ['query', 'database', 'sql', 'table', 'record', 'index'],
        'Processing': ['process', 'transform', 'convert', 'parse', 'format'],
        'Configuration': ['config', 'setting', 'option', 'preference', 'setup'],
        'Utility': ['util', 'helper', 'tool', 'misc'],
    }

    for category, keywords in patterns.items():
        if any(keyword in name_lower for keyword in keywords):
            return category

    return None


def _validate_schemas(references: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    """Validate and fix JSON schemas."""
    schemas_fixed = 0
    enhanced_refs = []

    for ref in references:
        if ref.get('json_schema'):
            schema = ref['json_schema']
            fixed = False

            # Add missing $schema property
            if '$schema' not in schema:
                schema['$schema'] = "http://json-schema.org/draft-07/schema#"
                fixed = True

            # Ensure type property exists
            if 'type' not in schema and '$ref' not in schema:
                schema['type'] = 'object'
                fixed = True

            # Fix common schema issues
            if 'properties' in schema and not isinstance(schema['properties'], dict):
                schema['properties'] = {}
                fixed = True

            if fixed:
                ref['json_schema'] = schema
                schemas_fixed += 1

        enhanced_refs.append(ref)

    if schemas_fixed > 0:
        print(f"  ✓ Fixed {schemas_fixed} JSON schemas")
        return enhanced_refs

    return None