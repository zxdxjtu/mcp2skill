"""
Tests for generators.

This module contains unit tests for Skill, Reference, and Package generators.
"""

import pytest
import json
from pathlib import Path
from src.generators import SkillGenerator, ReferenceGenerator, PackageGenerator
from src.models.mcp_spec import MCPSpecification, SourceType
from src.models.tool_definition import ToolDefinition, Parameter, Example


class TestSkillGenerator:
    """Tests for SKILL.md generator."""

    def test_generate_skill_md_concise(self):
        """Test generating SKILL.md in concise mode."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP server",
            version="1.0.0",
            author="Test Author",
            tools=[
                ToolDefinition(
                    name="test_tool",
                    description="A test tool for testing",
                    parameters=[
                        Parameter(
                            name="input",
                            type="string",
                            description="Input parameter",
                            required=True
                        )
                    ]
                )
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = SkillGenerator(output_mode='concise')
        skill_md = generator.generate_skill_md(spec)

        # Check frontmatter
        assert skill_md.startswith('---')
        assert 'name: test-mcp' in skill_md
        assert 'description:' in skill_md
        assert 'version: 1.0.0' in skill_md
        assert 'author: Test Author' in skill_md

        # Check content
        assert '# test-mcp' in skill_md
        assert '## Tools Overview' in skill_md
        assert 'test_tool' in skill_md

    def test_generate_skill_md_detailed(self):
        """Test generating SKILL.md in detailed mode."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP server",
            tools=[
                ToolDefinition(
                    name="test_tool",
                    description="A test tool",
                    detailed_description="This is a detailed description of the test tool.",
                    parameters=[
                        Parameter(
                            name="input",
                            type="string",
                            description="Input parameter",
                            required=True
                        )
                    ],
                    examples=[
                        Example(
                            title="Basic usage",
                            input={"input": "test"},
                            output={"result": "success"}
                        )
                    ]
                )
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = SkillGenerator(output_mode='detailed')
        skill_md = generator.generate_skill_md(spec)

        # Check for detailed content
        assert 'This is a detailed description' in skill_md
        assert '**Examples**' in skill_md or 'Examples' in skill_md
        assert 'Basic usage' in skill_md

    def test_generate_skill_description(self):
        """Test skill description generation."""
        spec = MCPSpecification(
            name="api-client",
            description="HTTP API client for making requests",
            tools=[
                ToolDefinition(name="get", description="GET request"),
                ToolDefinition(name="post", description="POST request"),
                ToolDefinition(name="put", description="PUT request"),
                ToolDefinition(name="delete", description="DELETE request")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = SkillGenerator()
        skill_md = generator.generate_skill_md(spec)

        # Check that description starts with "Use when"
        assert 'Use when' in skill_md

    def test_generate_with_metadata_overrides(self):
        """Test generating with metadata overrides."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP",
            tools=[
                ToolDefinition(name="tool1", description="Tool 1")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        overrides = {
            'name': 'custom-name',
            'description': 'Use when you need custom functionality',
            'version': '2.0.0',
            'tags': ['custom', 'test']
        }

        generator = SkillGenerator()
        skill_md = generator.generate_skill_md(spec, overrides)

        assert 'name: custom-name' in skill_md
        assert 'Use when you need custom functionality' in skill_md
        assert 'version: 2.0.0' in skill_md
        assert 'custom' in skill_md


class TestReferenceGenerator:
    """Tests for reference documentation generator."""

    def test_generate_tool_reference(self):
        """Test generating reference for a single tool."""
        tool = ToolDefinition(
            name="test_tool",
            description="A test tool",
            detailed_description="Detailed description of the test tool.",
            category="Testing",
            parameters=[
                Parameter(
                    name="input",
                    type="string",
                    description="Input parameter",
                    required=True
                ),
                Parameter(
                    name="optional",
                    type="number",
                    description="Optional parameter",
                    required=False,
                    default=42
                )
            ],
            return_type="object",
            examples=[
                Example(
                    title="Basic example",
                    input={"input": "test"},
                    output={"success": True}
                )
            ]
        )

        spec = MCPSpecification(
            name="test",
            description="Test",
            tools=[tool],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = ReferenceGenerator()
        reference = generator.generate_tool_reference(tool, spec)

        assert reference.tool_name == "test_tool"
        assert reference.category == "Testing"
        assert "# test_tool" in reference.markdown_content
        assert "**Category**: Testing" in reference.markdown_content
        assert "## Parameters" in reference.markdown_content
        assert "### `input`" in reference.markdown_content
        assert "### `optional` (optional)" in reference.markdown_content
        assert "**Default**: `42`" in reference.markdown_content
        assert "## Examples" in reference.markdown_content

    def test_generate_json_schema(self):
        """Test generating JSON schema for a tool."""
        tool = ToolDefinition(
            name="test_tool",
            description="A test tool",
            parameters=[
                Parameter(
                    name="required_param",
                    type="string",
                    description="Required parameter",
                    required=True
                ),
                Parameter(
                    name="optional_param",
                    type="number",
                    description="Optional parameter",
                    required=False,
                    default=10
                )
            ]
        )

        spec = MCPSpecification(
            name="test",
            description="Test",
            tools=[tool],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = ReferenceGenerator(include_json_schemas=True)
        reference = generator.generate_tool_reference(tool, spec)

        assert reference.json_schema is not None
        assert reference.json_schema['title'] == 'test_tool'
        assert 'properties' in reference.json_schema
        assert 'required_param' in reference.json_schema['properties']
        assert 'required' in reference.json_schema
        assert 'required_param' in reference.json_schema['required']


class TestPackageGenerator:
    """Tests for complete package generator."""

    def test_generate_package(self, tmp_path):
        """Test generating a complete Skill package."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP server",
            version="1.0.0",
            tools=[
                ToolDefinition(
                    name="tool1",
                    description="First tool",
                    parameters=[
                        Parameter(
                            name="param1",
                            type="string",
                            description="Parameter 1",
                            required=True
                        )
                    ]
                ),
                ToolDefinition(
                    name="tool2",
                    description="Second tool"
                )
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = PackageGenerator(
            output_dir=str(tmp_path),
            output_mode='concise',
            include_json_schemas=True,
            create_zip=False
        )

        package = generator.generate_package(spec)

        assert package.metadata.name == "test-mcp"
        assert len(package.references) == 2
        assert package.output_dir == str(tmp_path / "test-mcp")

        # Check files were created
        output_dir = Path(package.output_dir)
        assert output_dir.exists()
        assert (output_dir / "SKILL.md").exists()
        assert (output_dir / "references").exists()
        assert (output_dir / "references" / "tool1.md").exists()
        assert (output_dir / "references" / "tool2.md").exists()

    def test_generate_package_with_zip(self, tmp_path):
        """Test generating package with ZIP archive."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP",
            tools=[
                ToolDefinition(name="tool1", description="Tool 1")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = PackageGenerator(
            output_dir=str(tmp_path),
            create_zip=True
        )

        package = generator.generate_package(spec)

        assert package.zip_path is not None
        assert Path(package.zip_path).exists()
        assert package.zip_path.endswith('.skill.zip')

    def test_validate_output_size(self, tmp_path):
        """Test package size validation."""
        spec = MCPSpecification(
            name="test",
            description="Test",
            tools=[
                ToolDefinition(name="tool", description="Tool")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        generator = PackageGenerator(
            output_dir=str(tmp_path),
            create_zip=False
        )

        package = generator.generate_package(spec)

        # Validate size
        result = generator.validate_output_size(Path(package.output_dir))

        assert result['valid'] is True
        assert 'sizes' in result
        assert result['sizes']['total'] > 0