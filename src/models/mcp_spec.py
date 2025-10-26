"""
MCP Specification data models.

This module defines the Pydantic models for representing MCP (Model Context Protocol)
server specifications, including metadata, tools, and source information.
"""

from enum import Enum
from typing import List, Dict, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


class SourceType(str, Enum):
    """Type of source from which MCP specification was extracted."""

    JSON_SCHEMA = "json_schema"
    PYTHON = "python"
    TYPESCRIPT = "typescript"


class MCPSpecification(BaseModel):
    """
    Complete specification of an MCP server.

    Represents all metadata, tools, and configuration for an MCP server,
    extracted from JSON Schema, Python code, or TypeScript code.
    """

    model_config = ConfigDict(strict=True)

    name: str = Field(..., min_length=1, max_length=50, pattern=r'^[a-zA-Z0-9-]+$',
                     description="MCP server name (alphanumeric with hyphens)")
    description: str = Field(..., min_length=1, max_length=500,
                           description="Human-readable description of the MCP server")
    version: Optional[str] = Field(None, pattern=r'^\d+\.\d+\.\d+$',
                                  description="MCP server version (semver format)")
    author: Optional[str] = Field(None, max_length=100,
                                 description="MCP server author or organization")
    tools: List['ToolDefinition'] = Field(..., min_length=1, max_length=100,
                                         description="List of tool definitions")
    source_type: SourceType = Field(..., description="How the spec was extracted")
    source_path: str = Field(..., min_length=1,
                           description="Original source file location")
    metadata: Optional[Dict[str, any]] = Field(None,
                                              description="Additional MCP-specific metadata")

    @field_validator('tools')
    @classmethod
    def validate_unique_tool_names(cls, tools: List['ToolDefinition']) -> List['ToolDefinition']:
        """Ensure all tool names are unique within the MCP."""
        names = [tool.name for tool in tools]
        if len(names) != len(set(names)):
            raise ValueError("Tool names must be unique within MCP")
        return tools

    @field_validator('source_path')
    @classmethod
    def validate_source_path_extension(cls, v: str, info) -> str:
        """Validate source_path matches source_type."""
        source_type = info.data.get('source_type')
        if source_type == SourceType.JSON_SCHEMA and not v.endswith('.json'):
            raise ValueError("JSON Schema source_path must end with .json")
        elif source_type == SourceType.PYTHON and not v.endswith('.py'):
            raise ValueError("Python source_path must end with .py")
        elif source_type == SourceType.TYPESCRIPT and not (v.endswith('.ts') or v.endswith('.js')):
            raise ValueError("TypeScript source_path must end with .ts or .js")
        return v


# Import ToolDefinition to resolve forward reference
from .tool_definition import ToolDefinition  # noqa: E402
MCPSpecification.model_rebuild()
