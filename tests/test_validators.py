"""
Tests for validators.

This module contains unit tests for MCP and Skill validators.
"""

import pytest
from src.validators import MCPValidator, SkillValidator
from src.models.mcp_spec import MCPSpecification, SourceType
from src.models.tool_definition import ToolDefinition, Parameter
from src.models.skill_package import SkillPackage, SkillMetadata, ToolReference


class TestMCPValidator:
    """Tests for MCP specification validator."""

    def test_validate_valid_spec(self):
        """Test validating a valid MCP specification."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP server",
            tools=[
                ToolDefinition(
                    name="test_tool",
                    description="A test tool",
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

        validator = MCPValidator()
        result = validator.validate(spec)

        assert result['valid'] is True
        assert len(result['errors']) == 0

    def test_validate_no_tools(self):
        """Test validating spec with no tools."""
        spec = MCPSpecification(
            name="empty-mcp",
            description="Empty MCP",
            tools=[],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        validator = MCPValidator()
        result = validator.validate(spec)

        assert result['valid'] is False
        assert any("must have at least one tool" in e for e in result['errors'])

    def test_validate_invalid_tool_name(self):
        """Test validating spec with invalid tool name."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP",
            tools=[
                ToolDefinition(
                    name="Invalid-Tool-Name!",
                    description="Tool with invalid name"
                )
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        validator = MCPValidator()
        result = validator.validate(spec)

        assert result['valid'] is False
        assert any("not a valid identifier" in e for e in result['errors'])

    def test_validate_duplicate_tool_names(self):
        """Test validating spec with duplicate tool names."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP",
            tools=[
                ToolDefinition(name="duplicate", description="First tool"),
                ToolDefinition(name="duplicate", description="Second tool")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        validator = MCPValidator()
        result = validator.validate(spec)

        assert result['valid'] is False
        assert any("Duplicate tool names" in e for e in result['errors'])

    def test_validate_reserved_tool_name(self):
        """Test validating spec with reserved tool name."""
        spec = MCPSpecification(
            name="test-mcp",
            description="Test MCP",
            tools=[
                ToolDefinition(name="constructor", description="Reserved name")
            ],
            source_type=SourceType.JSON_SCHEMA,
            source_path="test.json"
        )

        validator = MCPValidator()
        result = validator.validate(spec)

        assert result['valid'] is False
        assert any("reserved" in e for e in result['errors'])


class TestSkillValidator:
    """Tests for Skill package validator."""

    def test_validate_valid_package(self):
        """Test validating a valid Skill package."""
        package = SkillPackage(
            metadata=SkillMetadata(
                name="test-skill",
                description="Use when you need to test something with this skill"
            ),
            skill_md_content="""---
name: test-skill
description: Use when you need to test something with this skill
---

# Test Skill

## Tools

### test_tool

A test tool for testing.
""",
            references=[
                ToolReference(
                    tool_name="test_tool",
                    markdown_content="# test_tool\n\nA test tool.",
                    file_path_md="references/test_tool.md"
                )
            ],
            output_dir="./output/test-skill",
            source_mcp=MCPSpecification(
                name="test-mcp",
                description="Test MCP",
                tools=[
                    ToolDefinition(name="test_tool", description="Test tool")
                ],
                source_type=SourceType.JSON_SCHEMA,
                source_path="test.json"
            )
        )

        validator = SkillValidator()
        result = validator.validate(package)

        assert result['valid'] is True
        assert len(result['errors']) == 0

    def test_validate_invalid_metadata(self):
        """Test validating package with invalid metadata."""
        package = SkillPackage(
            metadata=SkillMetadata(
                name="Invalid Name!",  # Invalid characters
                description="Too short"  # Less than 50 chars
            ),
            skill_md_content="---\nname: Invalid Name!\ndescription: Too short\n---\n# Test",
            references=[],
            output_dir="./output",
            source_mcp=MCPSpecification(
                name="test",
                description="Test",
                tools=[ToolDefinition(name="test", description="Test")],
                source_type=SourceType.JSON_SCHEMA,
                source_path="test.json"
            )
        )

        validator = SkillValidator()
        result = validator.validate(package)

        assert result['valid'] is False
        # Should have error about invalid name
        assert any("lowercase letters, numbers, and hyphens" in str(e) for e in result['errors'])

    def test_validate_no_frontmatter(self):
        """Test validating SKILL.md without frontmatter."""
        package = SkillPackage(
            metadata=SkillMetadata(
                name="test-skill",
                description="Use when you need to test something"
            ),
            skill_md_content="# Test Skill\n\nNo frontmatter here!",
            references=[],
            output_dir="./output",
            source_mcp=MCPSpecification(
                name="test",
                description="Test",
                tools=[ToolDefinition(name="test", description="Test")],
                source_type=SourceType.JSON_SCHEMA,
                source_path="test.json"
            )
        )

        validator = SkillValidator()
        result = validator.validate(package)

        assert result['valid'] is False
        assert any("must start with YAML frontmatter" in e for e in result['errors'])

    def test_validate_size_limit(self):
        """Test validating package exceeding size limit."""
        # Create a very large SKILL.md content
        large_content = "---\nname: test\ndescription: Test skill for testing\n---\n"
        large_content += "# Test\n" + ("x" * 60_000)  # Exceed 50KB limit

        package = SkillPackage(
            metadata=SkillMetadata(
                name="test-skill",
                description="Use when you need to test something with size"
            ),
            skill_md_content=large_content,
            references=[],
            output_dir="./output",
            source_mcp=MCPSpecification(
                name="test",
                description="Test",
                tools=[ToolDefinition(name="test", description="Test")],
                source_type=SourceType.JSON_SCHEMA,
                source_path="test.json"
            )
        )

        validator = SkillValidator()
        result = validator.validate(package)

        assert result['valid'] is False
        assert any("exceeds maximum" in e for e in result['errors'])

    def test_validate_directory(self, tmp_path):
        """Test validating a Skill directory."""
        # Create a minimal Skill directory
        skill_dir = tmp_path / "test-skill"
        skill_dir.mkdir()

        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: test-skill
description: Use when you need to test directory validation
---

# Test Skill

## Tools

### test_tool

A test tool.
""")

        refs_dir = skill_dir / "references"
        refs_dir.mkdir()

        ref_file = refs_dir / "test_tool.md"
        ref_file.write_text("# test_tool\n\nA test tool.")

        validator = SkillValidator()
        result = validator.validate_directory(str(skill_dir))

        assert result['valid'] is True
        assert result['stats']['has_skill_md'] is True
        assert result['stats']['reference_files'] > 0