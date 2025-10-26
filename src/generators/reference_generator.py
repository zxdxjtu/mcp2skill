"""
Reference files generator for Claude Skills.

This module generates reference documentation files for each tool in the
references/ directory.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from ..models.mcp_spec import MCPSpecification
from ..models.tool_definition import ToolDefinition, Parameter, Example
from ..models.skill_package import ToolReference
from ..utils.text_utils import (
    generate_slug, format_markdown_table, format_code_block,
    escape_markdown, truncate_text
)


class ReferenceGenerator:
    """
    Generate reference documentation for MCP tools.

    Creates markdown and optional JSON schema files for each tool
    in the references/ directory.
    """

    def __init__(self, include_json_schemas: bool = True):
        """
        Initialize the reference generator.

        Args:
            include_json_schemas: Whether to generate JSON schema files
        """
        self.include_json_schemas = include_json_schemas

    def generate_references(self, spec: MCPSpecification) -> List[ToolReference]:
        """
        Generate all reference documents for an MCP spec.

        Args:
            spec: MCP specification

        Returns:
            List of ToolReference objects
        """
        references = []

        # Group tools by category for better organization
        categorized = self._categorize_tools(spec.tools)

        for tool in spec.tools:
            reference = self.generate_tool_reference(tool, spec)
            references.append(reference)

        return references

    def generate_tool_reference(
        self,
        tool: ToolDefinition,
        spec: MCPSpecification
    ) -> ToolReference:
        """
        Generate reference documentation for a single tool.

        Args:
            tool: Tool definition
            spec: Parent MCP specification

        Returns:
            ToolReference object with markdown and optional JSON
        """
        # Generate markdown documentation
        markdown_content = self._generate_markdown_reference(tool, spec)

        # Generate JSON schema if enabled
        json_schema = None
        json_path = None
        if self.include_json_schemas:
            json_schema = self._generate_json_schema(tool)
            json_path = f"references/{generate_slug(tool.name)}.json"

        # Create file paths
        md_path = f"references/{generate_slug(tool.name)}.md"

        return ToolReference(
            tool_name=tool.name,
            category=tool.category,
            markdown_content=markdown_content,
            json_schema=json_schema,
            file_path_md=md_path,
            file_path_json=json_path
        )

    def _categorize_tools(self, tools: List[ToolDefinition]) -> Dict[str, List[ToolDefinition]]:
        """Categorize tools for organization."""
        categorized = {}

        for tool in tools:
            category = tool.category or "General"
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(tool)

        return categorized

    def _generate_markdown_reference(self, tool: ToolDefinition, spec: MCPSpecification) -> str:
        """Generate markdown reference documentation."""
        sections = []

        # Title
        sections.append(f"# {tool.name}")
        sections.append("")

        # Category badge
        if tool.category:
            sections.append(f"**Category**: {tool.category}")
            sections.append("")

        # Description
        if tool.detailed_description:
            sections.append("## Description")
            sections.append("")
            sections.append(tool.detailed_description)
        else:
            sections.append(tool.description)
        sections.append("")

        # Annotations/metadata
        if tool.annotations:
            sections.append(self._generate_metadata_section(tool.annotations))

        # Function signature
        sections.append(self._generate_signature_section(tool))

        # Parameters
        if tool.parameters:
            sections.append(self._generate_parameters_section(tool.parameters))

        # Return value
        if tool.return_type or tool.return_schema:
            sections.append(self._generate_return_section(tool))

        # Examples
        if tool.examples:
            sections.append(self._generate_examples_section(tool.examples))

        # Implementation notes
        notes = self._generate_implementation_notes(tool, spec)
        if notes:
            sections.append(notes)

        # Related tools
        related = self._find_related_tools(tool, spec.tools)
        if related:
            sections.append(self._generate_related_section(related))

        return "\n".join(sections)

    def _generate_metadata_section(self, annotations: Dict[str, Any]) -> str:
        """Generate metadata/annotations section."""
        content = ["## Metadata", ""]

        if annotations.get('deprecated'):
            content.append("⚠️ **Status**: DEPRECATED")
            if isinstance(annotations['deprecated'], str):
                content.append(f"  - {annotations['deprecated']}")

        if annotations.get('experimental'):
            content.append("🧪 **Status**: EXPERIMENTAL")
            content.append("  - This tool's API may change in future versions")

        if annotations.get('beta'):
            content.append("β **Status**: BETA")

        if annotations.get('readOnly'):
            content.append("📖 **Type**: Read-only operation")
            content.append("  - This tool does not modify any data")

        if annotations.get('destructive'):
            content.append("⚡ **Warning**: DESTRUCTIVE OPERATION")
            content.append("  - This tool performs irreversible changes")
            content.append("  - Use with extreme caution")

        # Custom annotations
        known = ['deprecated', 'experimental', 'beta', 'readOnly', 'destructive']
        for key, value in annotations.items():
            if key not in known:
                content.append(f"**{key}**: {value}")

        content.append("")
        return "\n".join(content)

    def _generate_signature_section(self, tool: ToolDefinition) -> str:
        """Generate function signature section."""
        content = ["## Signature", ""]

        # Build signature
        params = []
        if tool.parameters:
            for param in tool.parameters:
                param_str = param.name
                if not param.required:
                    param_str += "?"
                param_str += f": {param.type}"
                if param.default is not None:
                    param_str += f" = {json.dumps(param.default)}"
                params.append(param_str)

        signature = f"{tool.name}({', '.join(params)})"
        if tool.return_type:
            signature += f" -> {tool.return_type}"

        content.append(format_code_block(signature, "typescript"))
        return "\n".join(content)

    def _generate_parameters_section(self, parameters: List[Parameter]) -> str:
        """Generate detailed parameters documentation."""
        content = ["## Parameters", ""]

        for param in parameters:
            # Parameter header
            param_header = f"### `{param.name}`"
            if not param.required:
                param_header += " (optional)"
            content.append(param_header)
            content.append("")

            # Type
            content.append(f"**Type**: `{param.type}`")
            content.append("")

            # Description
            if param.description:
                content.append(param.description)
                content.append("")

            # Default value
            if param.default is not None:
                content.append(f"**Default**: `{json.dumps(param.default)}`")
                content.append("")

            # Constraints
            if param.constraints:
                content.append("**Constraints**:")
                for key, value in param.constraints.items():
                    if key == 'enum':
                        content.append(f"- Allowed values: {', '.join(f'`{v}`' for v in value)}")
                    elif key == 'pattern':
                        content.append(f"- Pattern: `{value}`")
                    elif key in ['minLength', 'maxLength']:
                        content.append(f"- {key}: {value}")
                    elif key in ['minimum', 'maximum']:
                        content.append(f"- {key}: {value}")
                    else:
                        content.append(f"- {key}: {value}")
                content.append("")

            # Schema for complex types
            if param.schema and param.type in ['object', 'array']:
                content.append("**Schema**:")
                content.append(format_code_block(
                    json.dumps(param.schema, indent=2),
                    "json"
                ))
                content.append("")

        return "\n".join(content)

    def _generate_return_section(self, tool: ToolDefinition) -> str:
        """Generate return value documentation."""
        content = ["## Return Value", ""]

        if tool.return_type:
            content.append(f"**Type**: `{tool.return_type}`")
            content.append("")

        if tool.return_schema:
            content.append("**Schema**:")
            content.append(format_code_block(
                json.dumps(tool.return_schema, indent=2),
                "json"
            ))
            content.append("")

        return "\n".join(content)

    def _generate_examples_section(self, examples: List[Example]) -> str:
        """Generate examples section with detailed examples."""
        content = ["## Examples", ""]

        for i, example in enumerate(examples, 1):
            # Example header
            if example.title:
                content.append(f"### {example.title}")
            else:
                content.append(f"### Example {i}")
            content.append("")

            # Description
            if example.description:
                content.append(example.description)
                content.append("")

            # Input
            if example.input:
                content.append("**Request**:")
                content.append(format_code_block(
                    json.dumps(example.input, indent=2),
                    "json"
                ))
                content.append("")

            # Output
            if example.output is not None:
                content.append("**Response**:")
                content.append(format_code_block(
                    json.dumps(example.output, indent=2),
                    "json"
                ))
                content.append("")

        return "\n".join(content)

    def _generate_implementation_notes(self, tool: ToolDefinition, spec: MCPSpecification) -> str:
        """Generate implementation-specific notes."""
        notes = []

        # Source-specific notes
        if spec.source_type.value == 'python':
            if 'async' in tool.name or 'await' in (tool.detailed_description or ''):
                notes.append("- This is an asynchronous operation")

        # Performance notes
        if any(keyword in tool.name.lower() for keyword in ['bulk', 'batch', 'all']):
            notes.append("- This operation may be resource-intensive for large datasets")

        # Security notes
        if any(keyword in tool.name.lower() for keyword in ['auth', 'login', 'token', 'password']):
            notes.append("- Handle credentials securely, never log or expose sensitive data")

        # Rate limiting notes
        if any(keyword in tool.name.lower() for keyword in ['api', 'request', 'fetch']):
            notes.append("- May be subject to rate limiting")

        if notes:
            return "## Implementation Notes\n\n" + "\n".join(notes) + "\n"

        return ""

    def _find_related_tools(
        self,
        current_tool: ToolDefinition,
        all_tools: List[ToolDefinition]
    ) -> List[ToolDefinition]:
        """Find tools related to the current tool."""
        related = []

        # Same category
        if current_tool.category:
            for tool in all_tools:
                if tool.name != current_tool.name and tool.category == current_tool.category:
                    related.append(tool)
                    if len(related) >= 3:
                        break

        # Similar names (same prefix/suffix)
        if len(related) < 3:
            name_parts = current_tool.name.split('_')
            for tool in all_tools:
                if tool.name != current_tool.name and tool not in related:
                    tool_parts = tool.name.split('_')
                    # Check for common prefix or suffix
                    if (name_parts[0] == tool_parts[0] or
                        (len(name_parts) > 1 and len(tool_parts) > 1 and
                         name_parts[-1] == tool_parts[-1])):
                        related.append(tool)
                        if len(related) >= 3:
                            break

        return related[:3]

    def _generate_related_section(self, related_tools: List[ToolDefinition]) -> str:
        """Generate related tools section."""
        content = ["## Related Tools", ""]

        for tool in related_tools:
            desc = truncate_text(tool.description, 80)
            content.append(f"- **{tool.name}**: {desc}")

        content.append("")
        return "\n".join(content)

    def _generate_json_schema(self, tool: ToolDefinition) -> Dict[str, Any]:
        """Generate JSON Schema for a tool."""
        schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "title": tool.name,
            "description": tool.description,
            "type": "object"
        }

        # Add metadata
        if tool.annotations:
            schema["metadata"] = tool.annotations

        # Parameters schema
        if tool.parameters:
            properties = {}
            required = []

            for param in tool.parameters:
                param_schema = {
                    "type": param.type,
                    "description": param.description
                }

                # Add constraints
                if param.constraints:
                    param_schema.update(param.constraints)

                # Add default
                if param.default is not None:
                    param_schema["default"] = param.default

                # Use full schema for complex types
                if param.schema and param.type in ['object', 'array']:
                    param_schema.update(param.schema)

                properties[param.name] = param_schema

                if param.required:
                    required.append(param.name)

            schema["properties"] = properties
            if required:
                schema["required"] = required
        else:
            # No parameters
            schema["properties"] = {}

        # Return schema
        if tool.return_schema:
            schema["returns"] = tool.return_schema
        elif tool.return_type:
            schema["returns"] = {"type": tool.return_type}

        # Examples
        if tool.examples:
            schema["examples"] = [
                {
                    "input": ex.input,
                    "output": ex.output
                }
                for ex in tool.examples
                if ex.input or ex.output
            ]

        return schema