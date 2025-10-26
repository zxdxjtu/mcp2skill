"""
Package generator for Claude Skills.

This module handles the complete generation and packaging of Claude Skills,
including directory structure creation, file writing, and ZIP archive generation.
"""

import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from ..models.mcp_spec import MCPSpecification
from ..models.skill_package import SkillPackage, SkillMetadata, ToolReference
from ..utils.file_utils import (
    ensure_directory, write_file, create_zip_archive,
    delete_directory, get_directory_size
)
from ..utils.text_utils import generate_slug
from .skill_generator import SkillGenerator
from .reference_generator import ReferenceGenerator


class PackageGenerator:
    """
    Generate complete Claude Skill packages.

    Orchestrates the generation of all Skill components and creates
    the final package structure ready for upload to Claude.
    """

    def __init__(
        self,
        output_dir: str = "output",
        output_mode: str = 'concise',
        include_json_schemas: bool = True,
        create_zip: bool = True
    ):
        """
        Initialize the package generator.

        Args:
            output_dir: Base directory for output
            output_mode: 'concise' or 'detailed' documentation mode
            include_json_schemas: Whether to include JSON schema files
            create_zip: Whether to create a ZIP archive
        """
        self.output_dir = Path(output_dir)
        self.output_mode = output_mode
        self.include_json_schemas = include_json_schemas
        self.create_zip = create_zip

        # Initialize sub-generators
        self.skill_generator = SkillGenerator(output_mode)
        self.reference_generator = ReferenceGenerator(include_json_schemas)

    def generate_package(
        self,
        spec: MCPSpecification,
        metadata_overrides: Optional[Dict[str, Any]] = None,
        output_name: Optional[str] = None
    ) -> SkillPackage:
        """
        Generate a complete Skill package from an MCP specification.

        Args:
            spec: MCP specification to convert
            metadata_overrides: Optional metadata overrides
            output_name: Optional custom output directory name

        Returns:
            SkillPackage object with all generated content

        Raises:
            ValueError: If package generation fails
        """
        try:
            # Determine output directory name
            if not output_name:
                output_name = generate_slug(spec.name)

            # Create package directory
            package_dir = self.output_dir / output_name
            self._prepare_package_directory(package_dir)

            # Generate SKILL.md
            skill_md_content = self.skill_generator.generate_skill_md(
                spec,
                metadata_overrides
            )

            # Write SKILL.md
            skill_md_path = package_dir / "SKILL.md"
            write_file(str(skill_md_path), skill_md_content)

            # Generate and write references
            references = self.reference_generator.generate_references(spec)
            self._write_references(package_dir, references)

            # Create additional metadata files
            self._create_metadata_files(package_dir, spec)

            # Calculate package size
            size_bytes = get_directory_size(str(package_dir))

            # Create ZIP archive if requested
            zip_path = None
            if self.create_zip:
                zip_path = self._create_zip_package(package_dir, output_name)

            # Extract metadata from generated content
            metadata = self._extract_metadata_from_content(skill_md_content)

            # Create SkillPackage object
            package = SkillPackage(
                metadata=metadata,
                skill_md_content=skill_md_content,
                references=references,
                output_dir=str(package_dir),
                zip_path=zip_path,
                size_bytes=size_bytes,
                created_at=datetime.utcnow(),
                source_mcp=spec
            )

            return package

        except Exception as e:
            raise ValueError(f"Failed to generate package: {e}")

    def generate_batch(
        self,
        specs: List[MCPSpecification],
        metadata_overrides: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> List[SkillPackage]:
        """
        Generate multiple Skill packages in batch.

        Args:
            specs: List of MCP specifications
            metadata_overrides: Optional per-spec metadata overrides

        Returns:
            List of generated SkillPackage objects
        """
        packages = []
        failed = []

        for spec in specs:
            try:
                # Get overrides for this spec
                overrides = None
                if metadata_overrides and spec.name in metadata_overrides:
                    overrides = metadata_overrides[spec.name]

                # Generate package
                package = self.generate_package(spec, overrides)
                packages.append(package)

            except Exception as e:
                failed.append((spec.name, str(e)))
                print(f"Failed to generate package for {spec.name}: {e}")

        # Report failures
        if failed:
            print(f"\nFailed to generate {len(failed)} packages:")
            for name, error in failed:
                print(f"  - {name}: {error}")

        return packages

    def _prepare_package_directory(self, package_dir: Path) -> None:
        """Prepare the package directory structure."""
        # Clean existing directory if it exists
        if package_dir.exists():
            print(f"Cleaning existing directory: {package_dir}")
            delete_directory(str(package_dir), ignore_errors=True)

        # Create fresh directory structure
        ensure_directory(str(package_dir))
        ensure_directory(str(package_dir / "references"))

    def _write_references(self, package_dir: Path, references: List[ToolReference]) -> None:
        """Write reference files to the package directory."""
        refs_dir = package_dir / "references"

        for ref in references:
            # Write markdown file
            md_path = package_dir / ref.file_path_md
            write_file(str(md_path), ref.markdown_content)

            # Write JSON schema if available
            if ref.json_schema and ref.file_path_json:
                json_path = package_dir / ref.file_path_json
                json_content = json.dumps(ref.json_schema, indent=2)
                write_file(str(json_path), json_content)

    def _create_metadata_files(self, package_dir: Path, spec: MCPSpecification) -> None:
        """Create additional metadata files for the package."""
        # Create metadata.json with package information
        metadata = {
            "generator": "mcp2skill",
            "generator_version": "1.0.0",
            "generated_at": datetime.utcnow().isoformat(),
            "source": {
                "type": spec.source_type.value,
                "path": spec.source_path,
                "name": spec.name,
                "version": spec.version
            },
            "options": {
                "output_mode": self.output_mode,
                "include_json_schemas": self.include_json_schemas
            },
            "statistics": {
                "tools_count": len(spec.tools),
                "parameters_total": sum(len(t.parameters or []) for t in spec.tools),
                "examples_total": sum(len(t.examples or []) for t in spec.tools)
            }
        }

        metadata_path = package_dir / "metadata.json"
        write_file(str(metadata_path), json.dumps(metadata, indent=2))

        # Create README if in detailed mode
        if self.output_mode == 'detailed':
            readme = self._generate_readme(spec)
            readme_path = package_dir / "README.md"
            write_file(str(readme_path), readme)

    def _generate_readme(self, spec: MCPSpecification) -> str:
        """Generate a README file for the package."""
        content = [
            f"# {spec.name} Claude Skill",
            "",
            f"Generated from: `{spec.source_path}`",
            "",
            "## Description",
            "",
            spec.description,
            "",
            "## Installation",
            "",
            "1. Upload the SKILL.md file to Claude",
            "2. The skill will be available for use in your conversations",
            "",
            "## Tools",
            "",
            f"This skill provides {len(spec.tools)} tools:",
            ""
        ]

        for tool in spec.tools[:10]:  # List first 10 tools
            content.append(f"- **{tool.name}**: {tool.description[:80]}")

        if len(spec.tools) > 10:
            content.append(f"- ...and {len(spec.tools) - 10} more")

        content.extend([
            "",
            "## Usage",
            "",
            "Once uploaded, you can use this skill by mentioning the tool names",
            "or describing tasks that match the skill's capabilities.",
            "",
            "## Generated By",
            "",
            "This skill was automatically generated by mcp2skill",
            f"Generated at: {datetime.utcnow().isoformat()}",
            ""
        ])

        return "\n".join(content)

    def _create_zip_package(self, package_dir: Path, name: str) -> str:
        """Create a ZIP archive of the package."""
        zip_name = f"{name}.skill.zip"
        zip_path = self.output_dir / zip_name

        # Files to exclude from ZIP
        exclude_patterns = [
            '*.pyc',
            '__pycache__',
            '.DS_Store',
            'metadata.json',  # Exclude our internal metadata
            'README.md'  # Exclude README from ZIP
        ]

        # Create ZIP
        create_zip_archive(
            str(package_dir),
            str(zip_path),
            exclude_patterns
        )

        return str(zip_path)

    def _extract_metadata_from_content(self, skill_md_content: str) -> SkillMetadata:
        """Extract metadata from generated SKILL.md content."""
        import yaml

        # Extract YAML frontmatter
        if not skill_md_content.startswith('---'):
            raise ValueError("Invalid SKILL.md content: no frontmatter")

        # Find end of frontmatter
        end_marker = skill_md_content.find('\n---', 4)
        if end_marker == -1:
            raise ValueError("Invalid SKILL.md content: incomplete frontmatter")

        # Parse YAML
        yaml_content = skill_md_content[4:end_marker]
        data = yaml.safe_load(yaml_content)

        # Create SkillMetadata
        return SkillMetadata(**data)

    def validate_output_size(self, package_dir: Path) -> Dict[str, Any]:
        """
        Validate that the package meets size requirements.

        Args:
            package_dir: Path to package directory

        Returns:
            Validation result with size information
        """
        result = {
            'valid': True,
            'warnings': [],
            'sizes': {}
        }

        # Check SKILL.md size
        skill_md = package_dir / "SKILL.md"
        if skill_md.exists():
            skill_size = skill_md.stat().st_size
            result['sizes']['skill_md'] = skill_size

            if skill_size > 50_000:  # 50KB limit
                result['valid'] = False
                result['warnings'].append(
                    f"SKILL.md exceeds 50KB limit: {skill_size:,} bytes"
                )
            elif skill_size > 40_000:  # Warning at 80%
                result['warnings'].append(
                    f"SKILL.md approaching limit: {skill_size:,} bytes"
                )

        # Check references size
        refs_dir = package_dir / "references"
        if refs_dir.exists():
            total_refs_size = 0
            for ref_file in refs_dir.glob("*"):
                if ref_file.is_file():
                    file_size = ref_file.stat().st_size
                    total_refs_size += file_size

                    # Check individual reference size
                    if file_size > 20_000:  # 20KB per reference
                        result['warnings'].append(
                            f"Reference {ref_file.name} exceeds 20KB: {file_size:,} bytes"
                        )

            result['sizes']['references'] = total_refs_size

        # Check total package size
        total_size = get_directory_size(str(package_dir))
        result['sizes']['total'] = total_size

        if total_size > 10_000_000:  # 10MB limit
            result['valid'] = False
            result['warnings'].append(
                f"Package exceeds 10MB limit: {total_size:,} bytes"
            )
        elif total_size > 8_000_000:  # Warning at 80%
            result['warnings'].append(
                f"Package approaching 10MB limit: {total_size:,} bytes"
            )

        return result