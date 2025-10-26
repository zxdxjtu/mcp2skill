"""
Skill package validator.

This module provides validation for generated Claude Skills to ensure they meet
the requirements for upload and usage.
"""

import re
from pathlib import Path
from typing import List, Dict, Optional, Any
from ..models.skill_package import SkillPackage, SkillMetadata, ToolReference


class SkillValidator:
    """
    Validate Claude Skill packages for compliance.

    Ensures generated Skills meet Claude's requirements for structure,
    size, and content.
    """

    # Validation constraints based on Claude Skill requirements
    MAX_SKILL_SIZE = 10_000_000  # 10MB maximum package size
    MAX_SKILL_MD_SIZE = 50_000   # 50KB maximum for SKILL.md
    MAX_REFERENCE_SIZE = 20_000  # 20KB per reference file
    MAX_REFERENCES = 100          # Maximum reference files
    MAX_NAME_LENGTH = 50
    MAX_DESCRIPTION_LENGTH = 300
    MAX_TAG_COUNT = 10

    # Required files and structure
    REQUIRED_FILES = ['SKILL.md']
    OPTIONAL_DIRS = ['references']

    def validate(self, package: SkillPackage) -> Dict[str, Any]:
        """
        Validate a Skill package.

        Args:
            package: Skill package to validate

        Returns:
            Validation result with 'valid' boolean and any errors/warnings

        Example:
            {
                'valid': True,
                'errors': [],
                'warnings': ['Package size approaching limit'],
                'stats': {'size_bytes': 45000, 'references': 15}
            }
        """
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'stats': {}
        }

        # Validate metadata
        self._validate_metadata(package.metadata, result)

        # Validate SKILL.md content
        self._validate_skill_md(package.skill_md_content, result)

        # Validate references
        self._validate_references(package.references, result)

        # Validate package structure
        self._validate_package_structure(package, result)

        # Validate size constraints
        self._validate_size_constraints(package, result)

        # Collect statistics
        result['stats'] = self._collect_stats(package)

        # Set overall validity
        result['valid'] = len(result['errors']) == 0

        return result

    def validate_directory(self, directory: str) -> Dict[str, Any]:
        """
        Validate a Skill directory structure.

        Args:
            directory: Path to Skill directory

        Returns:
            Validation result
        """
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'stats': {}
        }

        dir_path = Path(directory)
        if not dir_path.exists():
            result['errors'].append(f"Directory not found: {directory}")
            result['valid'] = False
            return result

        # Check for required files
        skill_md = dir_path / 'SKILL.md'
        if not skill_md.exists():
            result['errors'].append("SKILL.md file not found")

        # Check references directory
        refs_dir = dir_path / 'references'
        if refs_dir.exists():
            ref_files = list(refs_dir.glob('*.md')) + list(refs_dir.glob('*.json'))
            if not ref_files:
                result['warnings'].append("References directory exists but is empty")
            elif len(ref_files) > self.MAX_REFERENCES * 2:  # .md and .json pairs
                result['errors'].append(f"Too many reference files: {len(ref_files)}")

        # Calculate total size
        total_size = self._calculate_directory_size(dir_path)
        if total_size > self.MAX_SKILL_SIZE:
            result['errors'].append(
                f"Package size ({total_size:,} bytes) exceeds maximum ({self.MAX_SKILL_SIZE:,} bytes)"
            )

        result['stats'] = {
            'size_bytes': total_size,
            'has_skill_md': skill_md.exists(),
            'reference_files': len(ref_files) if refs_dir.exists() else 0
        }

        result['valid'] = len(result['errors']) == 0
        return result

    def _validate_metadata(self, metadata: SkillMetadata, result: Dict[str, Any]) -> None:
        """Validate Skill metadata."""
        # Validate name
        if not metadata.name:
            result['errors'].append("Skill must have a name")
        elif len(metadata.name) > self.MAX_NAME_LENGTH:
            result['errors'].append(f"Skill name exceeds {self.MAX_NAME_LENGTH} characters")
        elif not re.match(r'^[a-z0-9-]+$', metadata.name):
            result['errors'].append(
                f"Skill name '{metadata.name}' must contain only lowercase letters, numbers, and hyphens"
            )

        # Validate description
        if not metadata.description:
            result['errors'].append("Skill must have a description")
        elif len(metadata.description) < 50:
            result['warnings'].append("Skill description should be at least 50 characters")
        elif len(metadata.description) > self.MAX_DESCRIPTION_LENGTH:
            result['errors'].append(f"Skill description exceeds {self.MAX_DESCRIPTION_LENGTH} characters")

        # Validate description content (best practice)
        if metadata.description and not any(
            metadata.description.lower().startswith(prefix)
            for prefix in ['use when', 'use this', 'provides', 'enables', 'helps']
        ):
            result['warnings'].append(
                "Skill description should start with 'Use when' or similar action phrase"
            )

        # Validate version
        if metadata.version and not self._is_valid_semver(metadata.version):
            result['warnings'].append(f"Version '{metadata.version}' is not in semver format")

        # Validate tags
        if metadata.tags:
            if len(metadata.tags) > self.MAX_TAG_COUNT:
                result['warnings'].append(f"Too many tags (maximum {self.MAX_TAG_COUNT})")

            for tag in metadata.tags:
                if not tag.islower() or ' ' in tag:
                    result['warnings'].append(f"Tag '{tag}' should be lowercase without spaces")

    def _validate_skill_md(self, content: str, result: Dict[str, Any]) -> None:
        """Validate SKILL.md content."""
        if not content:
            result['errors'].append("SKILL.md content is empty")
            return

        # Check for YAML frontmatter
        if not content.startswith('---'):
            result['errors'].append("SKILL.md must start with YAML frontmatter (---)")
            return

        # Extract and validate frontmatter
        frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not frontmatter_match:
            result['errors'].append("Invalid YAML frontmatter format")
        else:
            # Check that frontmatter contains required fields
            frontmatter = frontmatter_match.group(1)
            if 'name:' not in frontmatter:
                result['errors'].append("YAML frontmatter missing 'name' field")
            if 'description:' not in frontmatter:
                result['errors'].append("YAML frontmatter missing 'description' field")

        # Check content size
        content_bytes = len(content.encode('utf-8'))
        if content_bytes > self.MAX_SKILL_MD_SIZE:
            result['errors'].append(
                f"SKILL.md size ({content_bytes:,} bytes) exceeds maximum ({self.MAX_SKILL_MD_SIZE:,} bytes)"
            )
        elif content_bytes > self.MAX_SKILL_MD_SIZE * 0.8:
            result['warnings'].append(
                f"SKILL.md size ({content_bytes:,} bytes) approaching limit ({self.MAX_SKILL_MD_SIZE:,} bytes)"
            )

        # Check for required sections
        if '## Tools' not in content and '## Functions' not in content:
            result['warnings'].append("SKILL.md should have a '## Tools' or '## Functions' section")

        # Check for tool documentation
        tool_count = content.count('### ')  # Assuming tools are documented as ### headers
        if tool_count == 0:
            result['warnings'].append("No tools documented in SKILL.md")

    def _validate_references(self, references: List[ToolReference], result: Dict[str, Any]) -> None:
        """Validate reference files."""
        if not references:
            result['warnings'].append("No reference files provided")
            return

        if len(references) > self.MAX_REFERENCES:
            result['errors'].append(f"Too many references ({len(references)}, maximum {self.MAX_REFERENCES})")

        # Check each reference
        seen_names = set()
        for ref in references:
            # Check for duplicate tool names
            if ref.tool_name in seen_names:
                result['errors'].append(f"Duplicate reference for tool '{ref.tool_name}'")
            seen_names.add(ref.tool_name)

            # Check markdown content
            if not ref.markdown_content:
                result['warnings'].append(f"Reference for tool '{ref.tool_name}' has no markdown content")
            elif len(ref.markdown_content.encode('utf-8')) > self.MAX_REFERENCE_SIZE:
                result['warnings'].append(
                    f"Reference for tool '{ref.tool_name}' exceeds size limit"
                )

            # Check file paths
            if not ref.file_path_md.startswith('references/'):
                result['errors'].append(
                    f"Reference markdown path should start with 'references/': {ref.file_path_md}"
                )

            if ref.file_path_json and not ref.file_path_json.startswith('references/'):
                result['errors'].append(
                    f"Reference JSON path should start with 'references/': {ref.file_path_json}"
                )

            # Validate JSON schema if provided
            if ref.json_schema:
                self._validate_json_schema(ref.tool_name, ref.json_schema, result)

    def _validate_json_schema(self, tool_name: str, schema: Dict[str, Any], result: Dict[str, Any]) -> None:
        """Validate JSON schema structure."""
        # Basic JSON Schema validation
        if not isinstance(schema, dict):
            result['errors'].append(f"Tool '{tool_name}' JSON schema must be an object")
            return

        # Check for common schema properties
        if 'type' not in schema and '$ref' not in schema:
            result['warnings'].append(f"Tool '{tool_name}' JSON schema should have 'type' property")

        # Validate nested schemas if present
        if 'properties' in schema and not isinstance(schema['properties'], dict):
            result['errors'].append(f"Tool '{tool_name}' schema 'properties' must be an object")

    def _validate_package_structure(self, package: SkillPackage, result: Dict[str, Any]) -> None:
        """Validate overall package structure."""
        # Check output directory exists
        if package.output_dir:
            output_path = Path(package.output_dir)
            if not output_path.exists():
                result['warnings'].append(f"Output directory does not exist yet: {package.output_dir}")

        # Check for size limit
        if package.size_bytes:
            if package.size_bytes > self.MAX_SKILL_SIZE:
                result['errors'].append(
                    f"Package size ({package.size_bytes:,} bytes) exceeds maximum ({self.MAX_SKILL_SIZE:,} bytes)"
                )
            elif package.size_bytes > self.MAX_SKILL_SIZE * 0.8:
                result['warnings'].append(
                    f"Package size ({package.size_bytes:,} bytes) approaching limit"
                )

        # Validate relationship between metadata and content
        if package.metadata.name:
            # Check if name appears in SKILL.md
            if f"name: {package.metadata.name}" not in package.skill_md_content:
                result['warnings'].append(
                    "Metadata name doesn't match name in SKILL.md frontmatter"
                )

    def _validate_size_constraints(self, package: SkillPackage, result: Dict[str, Any]) -> None:
        """Validate size constraints for the package."""
        # Calculate total estimated size
        total_size = len(package.skill_md_content.encode('utf-8'))

        for ref in package.references:
            total_size += len(ref.markdown_content.encode('utf-8'))
            if ref.json_schema:
                import json
                total_size += len(json.dumps(ref.json_schema).encode('utf-8'))

        # Update package size if not set
        if not package.size_bytes:
            package.size_bytes = total_size

        # Check against limits
        if total_size > self.MAX_SKILL_SIZE:
            result['errors'].append(
                f"Total package size ({total_size:,} bytes) exceeds maximum ({self.MAX_SKILL_SIZE:,} bytes)"
            )

    def _collect_stats(self, package: SkillPackage) -> Dict[str, Any]:
        """Collect statistics about the Skill package."""
        stats = {
            'skill_md_size': len(package.skill_md_content.encode('utf-8')),
            'references_count': len(package.references),
            'total_size': package.size_bytes or 0,
            'has_version': bool(package.metadata.version),
            'has_author': bool(package.metadata.author),
            'tag_count': len(package.metadata.tags) if package.metadata.tags else 0,
        }

        # Count tools in references
        stats['tools_documented'] = len(set(ref.tool_name for ref in package.references))

        # Check for JSON schemas
        stats['references_with_json'] = sum(
            1 for ref in package.references if ref.json_schema
        )

        # Categories used
        categories = set()
        for ref in package.references:
            if ref.category:
                categories.add(ref.category)
        stats['categories'] = list(categories)

        return stats

    def _is_valid_semver(self, version: str) -> bool:
        """Check if version string is in semver format."""
        pattern = r'^\d+\.\d+\.\d+(?:-[\w.]+)?(?:\+[\w.]+)?$'
        return bool(re.match(pattern, version))

    def _calculate_directory_size(self, directory: Path) -> int:
        """Calculate total size of directory in bytes."""
        total = 0
        for file in directory.rglob('*'):
            if file.is_file():
                total += file.stat().st_size
        return total