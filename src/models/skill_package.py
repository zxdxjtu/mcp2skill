"""
Skill Package data models.

This module defines Pydantic models for Claude Skills, including metadata,
tool references, and package structure.
"""

from datetime import datetime
from typing import List, Dict, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator
import yaml


class SkillMetadata(BaseModel):
    """
    YAML frontmatter metadata for SKILL.md.

    Used by Claude to understand when to activate the Skill.
    """

    model_config = ConfigDict(strict=True)

    name: str = Field(..., min_length=1, max_length=50, pattern=r'^[a-z0-9-]+$',
                     description="Skill identifier (lowercase, hyphens only)")
    description: str = Field(..., min_length=50, max_length=300,
                           description="When Claude should use this Skill")
    version: Optional[str] = Field("1.0.0", pattern=r'^\d+\.\d+\.\d+$',
                                  description="Skill version (semver)")
    author: Optional[str] = Field(None, max_length=100, description="Skill author")
    license: Optional[str] = Field(None, max_length=50, description="License identifier (e.g., 'MIT')")
    tags: Optional[List[str]] = Field(default_factory=list, max_length=10,
                                     description="Categorization tags")

    @field_validator('tags')
    @classmethod
    def validate_tags_lowercase(cls, tags: List[str]) -> List[str]:
        """Tags must be lowercase single words."""
        for tag in tags:
            if not tag.islower() or ' ' in tag:
                raise ValueError("Tags must be lowercase single words")
        return tags

    @field_validator('description')
    @classmethod
    def validate_description_starts_with_use(cls, v: str) -> str:
        """Best practice: description should start with 'Use when'."""
        # This is a soft check - we don't enforce it strictly
        return v

    def to_yaml_frontmatter(self) -> str:
        """
        Convert metadata to YAML frontmatter format.

        Returns:
            str: YAML frontmatter with --- delimiters
        """
        data = self.model_dump(exclude_none=True)
        yaml_content = yaml.safe_dump(data, default_flow_style=False, sort_keys=False)
        return f"---\n{yaml_content}---\n"


class ToolReference(BaseModel):
    """
    Reference documentation for a single tool.

    Stored in the references/ directory of a Skill package.
    """

    model_config = ConfigDict(strict=True)

    tool_name: str = Field(..., min_length=1, max_length=50,
                          description="Original tool name from MCP")
    category: Optional[str] = Field(None, max_length=30,
                                   description="Tool category for organization")
    markdown_content: str = Field(..., max_length=20000,
                                 description="Human-readable documentation (Markdown)")
    json_schema: Optional[Dict[str, any]] = Field(None,
                                                  description="Structured tool schema (JSON)")
    file_path_md: str = Field(..., description="Path to .md file in references/")
    file_path_json: Optional[str] = Field(None, description="Path to .json file in references/")

    @field_validator('file_path_md')
    @classmethod
    def validate_md_extension(cls, v: str) -> str:
        """file_path_md must end with .md."""
        if not v.endswith('.md'):
            raise ValueError("file_path_md must end with .md")
        return v

    @field_validator('file_path_json')
    @classmethod
    def validate_json_extension(cls, v: Optional[str]) -> Optional[str]:
        """file_path_json must end with .json if provided."""
        if v is not None and not v.endswith('.json'):
            raise ValueError("file_path_json must end with .json")
        return v


class SkillPackage(BaseModel):
    """
    Complete Claude Skill package.

    Represents a fully generated Skill ready for upload to Claude,
    including metadata, SKILL.md content, and tool references.
    """

    model_config = ConfigDict(strict=True)

    metadata: SkillMetadata = Field(..., description="Skill frontmatter data")
    skill_md_content: str = Field(..., max_length=50000,
                                 description="Full SKILL.md content including frontmatter")
    references: List[ToolReference] = Field(..., min_length=1, max_length=100,
                                           description="Tool reference documents")
    output_dir: str = Field(..., description="Directory where Skill files are written")
    zip_path: Optional[str] = Field(None, description="Path to packaged .zip file")
    size_bytes: Optional[int] = Field(None, le=10_000_000,
                                     description="Total package size in bytes (<10MB limit)")
    created_at: datetime = Field(default_factory=datetime.utcnow,
                                description="When package was created")
    source_mcp: 'MCPSpecification' = Field(..., description="Original MCP specification")

    @field_validator('skill_md_content')
    @classmethod
    def validate_yaml_frontmatter(cls, content: str) -> str:
        """SKILL.md must start with YAML frontmatter (---)."""
        if not content.startswith('---'):
            raise ValueError("SKILL.md must start with YAML frontmatter (---)")
        return content

    @field_validator('size_bytes')
    @classmethod
    def validate_size_limit(cls, v: Optional[int]) -> Optional[int]:
        """Warn if package size exceeds Claude Skill limit."""
        if v is not None and v > 10_000_000:
            raise ValueError(f"Package size {v} bytes exceeds 10MB limit")
        return v


# Import MCPSpecification to resolve forward reference
from .mcp_spec import MCPSpecification  # noqa: E402
SkillPackage.model_rebuild()
