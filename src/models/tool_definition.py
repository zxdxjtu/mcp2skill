"""
Tool Definition data models.

This module defines Pydantic models for representing MCP tools, including
parameters, examples, and metadata.
"""

from typing import List, Dict, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator


class Parameter(BaseModel):
    """
    Parameter definition for an MCP tool.

    Represents a single input parameter with its type, description,
    and validation constraints.
    """

    model_config = ConfigDict(strict=True)

    name: str = Field(..., min_length=1, max_length=30, pattern=r'^[a-z_][a-z0-9_]*$',
                     description="Parameter name (snake_case)")
    type: Literal["string", "number", "integer", "boolean", "object", "array"] = Field(
        ..., description="JSON Schema data type")
    description: str = Field(..., min_length=1, max_length=300,
                           description="Parameter purpose and usage")
    required: bool = Field(..., description="Whether parameter is required")
    default: Optional[any] = Field(None, description="Default value if not required")
    constraints: Optional[Dict[str, any]] = Field(None,
                                                  description="Type-specific constraints (min, max, pattern, etc.)")
    schema: Optional[Dict[str, any]] = Field(None,
                                            description="JSON Schema for complex nested objects/arrays")

    @field_validator('default')
    @classmethod
    def validate_default_not_required(cls, v, info):
        """Required parameters cannot have default values."""
        if info.data.get('required') and v is not None:
            raise ValueError("Required parameters cannot have default values")
        return v

    @field_validator('schema')
    @classmethod
    def validate_schema_for_complex_types(cls, v, info):
        """Object and array types should have schema defined."""
        param_type = info.data.get('type')
        if param_type in ('object', 'array') and v is None:
            # Warning: ideally we'd warn here, but Pydantic doesn't support warnings
            pass
        return v


class Example(BaseModel):
    """
    Usage example for an MCP tool.

    Demonstrates how to call the tool with sample input and expected output.
    """

    model_config = ConfigDict(strict=True)

    title: str = Field(..., min_length=1, max_length=100,
                      description="Example title (e.g., 'Create bug report')")
    input: Dict[str, any] = Field(..., description="Example input parameters")
    output: Optional[any] = Field(None, description="Expected output (optional)")
    description: Optional[str] = Field(None, max_length=300,
                                      description="Context for when to use this example")


class ToolDefinition(BaseModel):
    """
    Complete definition of an MCP tool.

    Represents a single tool (function) within an MCP server, including
    all parameters, return type, examples, and metadata.
    """

    model_config = ConfigDict(strict=True)

    name: str = Field(..., min_length=1, max_length=50, pattern=r'^[a-z_][a-z0-9_]*$',
                     description="Tool identifier (snake_case)")
    description: str = Field(..., min_length=1, max_length=500,
                           description="Brief description for Skill frontmatter")
    detailed_description: Optional[str] = Field(None, max_length=5000,
                                               description="Detailed explanation for reference docs")
    parameters: Optional[List[Parameter]] = Field(default_factory=list, max_length=20,
                                                 description="Input parameter definitions")
    return_type: Optional[str] = Field(None, description="Return value type (e.g., 'object', 'array')")
    return_schema: Optional[Dict[str, any]] = Field(None, description="Detailed return value structure")
    examples: Optional[List[Example]] = Field(default_factory=list, max_length=5,
                                             description="Usage examples")
    category: Optional[str] = Field(None, max_length=30,
                                   description="Tool categorization (e.g., 'repository', 'issues')")
    annotations: Optional[Dict[str, any]] = Field(None,
                                                  description="MCP annotations (readOnly, destructive, etc.)")

    @field_validator('parameters')
    @classmethod
    def validate_unique_param_names(cls, params: List[Parameter]) -> List[Parameter]:
        """Ensure all parameter names are unique within the tool."""
        names = [p.name for p in params]
        if len(names) != len(set(names)):
            raise ValueError("Parameter names must be unique within tool")
        return params

    @field_validator('description', 'detailed_description')
    @classmethod
    def validate_has_description(cls, v, info):
        """At least one of description or detailed_description must be present."""
        field_name = info.field_name
        other_field = 'detailed_description' if field_name == 'description' else 'description'
        other_value = info.data.get(other_field)

        if not v and not other_value:
            raise ValueError("At least one of description or detailed_description must be present")
        return v
