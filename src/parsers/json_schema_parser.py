"""
JSON Schema parser for MCP specifications.

This module provides a parser for extracting MCP specifications from JSON Schema files.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from ..models.mcp_spec import MCPSpecification, SourceType
from ..models.tool_definition import ToolDefinition, Parameter, Example


class JSONSchemaParser:
    """
    Parse MCP specifications from JSON Schema format.

    Extracts tool definitions, parameters, and metadata from JSON Schema files
    following the MCP protocol specification.
    """

    def parse_mcp_spec(self, schema_path: str) -> MCPSpecification:
        """
        Parse an MCP specification from a JSON Schema file.

        Args:
            schema_path: Path to the JSON Schema file

        Returns:
            MCPSpecification: Parsed MCP specification

        Raises:
            FileNotFoundError: If schema file doesn't exist
            ValueError: If schema is invalid or missing required fields
            json.JSONDecodeError: If JSON is malformed
        """
        schema_file = Path(schema_path)
        if not schema_file.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")

        try:
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {schema_path}: {e}")

        # Extract MCP metadata
        name = self._extract_name(schema_data, schema_file)
        description = self._extract_description(schema_data)
        version = schema_data.get('version')
        author = schema_data.get('author')

        # Parse tools from the schema
        tools = self._parse_tools(schema_data)

        if not tools:
            raise ValueError(f"No tools found in schema: {schema_path}")

        return MCPSpecification(
            name=name,
            description=description,
            version=version,
            author=author,
            tools=tools,
            source_type=SourceType.JSON_SCHEMA,
            source_path=str(schema_path),
            metadata=schema_data.get('metadata', {})
        )

    def _extract_name(self, schema_data: Dict[str, Any], schema_file: Path) -> str:
        """Extract MCP name from schema or filename."""
        # Try common name fields
        name = (schema_data.get('name') or
                schema_data.get('title') or
                schema_data.get('$id', '').split('/')[-1].replace('.json', ''))

        if not name:
            # Fall back to filename
            name = schema_file.stem.replace('_', '-')

        # Ensure name is valid
        name = name.replace(' ', '-').replace('_', '-')
        return name[:50]  # Truncate to max length

    def _extract_description(self, schema_data: Dict[str, Any]) -> str:
        """Extract MCP description from schema."""
        description = schema_data.get('description', '')

        if not description:
            # Try to build from title and other fields
            title = schema_data.get('title', '')
            if title:
                description = f"MCP server for {title}"
            else:
                description = "MCP server with tools"

        return description[:500]  # Truncate to max length

    def _parse_tools(self, schema_data: Dict[str, Any]) -> List[ToolDefinition]:
        """Parse tool definitions from schema."""
        tools = []

        # Check for tools in various schema structures
        tools_data = self._find_tools_in_schema(schema_data)

        for tool_name, tool_schema in tools_data.items():
            tool = self._parse_single_tool(tool_name, tool_schema)
            if tool:
                tools.append(tool)

        return tools

    def _find_tools_in_schema(self, schema_data: Dict[str, Any]) -> Dict[str, Any]:
        """Find tool definitions within the schema structure."""
        tools = {}

        # Common patterns for tool definitions in JSON Schema

        # Pattern 1: Direct tools property
        if 'tools' in schema_data:
            if isinstance(schema_data['tools'], dict):
                tools.update(schema_data['tools'])
            elif isinstance(schema_data['tools'], list):
                # Convert list to dict
                for tool in schema_data['tools']:
                    if isinstance(tool, dict) and 'name' in tool:
                        tools[tool['name']] = tool

        # Pattern 2: Properties with tool-like structure
        if 'properties' in schema_data:
            props = schema_data['properties']
            if 'tools' in props and 'properties' in props['tools']:
                tools.update(props['tools']['properties'])
            # Also check for direct tool properties
            for key, value in props.items():
                if self._is_tool_like(value):
                    tools[key] = value

        # Pattern 3: Definitions/components section
        for def_key in ['definitions', '$defs', 'components']:
            if def_key in schema_data:
                defs = schema_data[def_key]
                if 'tools' in defs:
                    if isinstance(defs['tools'], dict):
                        if 'properties' in defs['tools']:
                            tools.update(defs['tools']['properties'])
                        else:
                            tools.update(defs['tools'])
                # Check each definition
                for key, value in defs.items():
                    if self._is_tool_like(value):
                        tools[key] = value

        # Pattern 4: Methods or functions property
        for method_key in ['methods', 'functions', 'operations']:
            if method_key in schema_data:
                methods = schema_data[method_key]
                if isinstance(methods, dict):
                    tools.update(methods)
                elif isinstance(methods, list):
                    for method in methods:
                        if isinstance(method, dict) and 'name' in method:
                            tools[method['name']] = method

        return tools

    def _is_tool_like(self, schema: Any) -> bool:
        """Check if a schema object looks like a tool definition."""
        if not isinstance(schema, dict):
            return False

        # Check for tool-like properties
        has_params = any(key in schema for key in ['parameters', 'params', 'arguments', 'args'])
        has_description = 'description' in schema
        has_properties = 'properties' in schema

        # Tool-like if it has parameters or looks like a function schema
        return has_params or (has_description and has_properties)

    def _parse_single_tool(self, tool_name: str, tool_schema: Dict[str, Any]) -> Optional[ToolDefinition]:
        """Parse a single tool definition."""
        try:
            # Extract basic info
            description = tool_schema.get('description', f"Tool: {tool_name}")
            detailed_description = tool_schema.get('detailed_description')

            # Parse parameters
            parameters = self._parse_parameters(tool_schema)

            # Parse return type
            return_type = self._extract_return_type(tool_schema)
            return_schema = tool_schema.get('returns', tool_schema.get('return'))

            # Parse examples
            examples = self._parse_examples(tool_schema)

            # Extract category
            category = tool_schema.get('category', tool_schema.get('group'))

            # Extract annotations
            annotations = {}
            for key in ['readOnly', 'destructive', 'deprecated', 'experimental']:
                if key in tool_schema:
                    annotations[key] = tool_schema[key]

            return ToolDefinition(
                name=tool_name,
                description=description[:500],  # Limit to max length
                detailed_description=detailed_description,
                parameters=parameters,
                return_type=return_type,
                return_schema=return_schema,
                examples=examples,
                category=category,
                annotations=annotations if annotations else None
            )
        except Exception as e:
            # Log warning but don't fail entire parsing
            print(f"Warning: Failed to parse tool '{tool_name}': {e}")
            return None

    def _parse_parameters(self, tool_schema: Dict[str, Any]) -> List[Parameter]:
        """Parse parameters from tool schema."""
        parameters = []

        # Find parameters in various locations
        params_data = (tool_schema.get('parameters') or
                      tool_schema.get('params') or
                      tool_schema.get('arguments') or
                      tool_schema.get('args') or
                      {})

        if not params_data:
            # Check if properties exist at root level
            if 'properties' in tool_schema and 'type' in tool_schema:
                if tool_schema['type'] == 'object':
                    params_data = tool_schema

        # Handle different parameter structures
        if 'properties' in params_data:
            # JSON Schema style
            required_params = params_data.get('required', [])
            for param_name, param_schema in params_data['properties'].items():
                param = self._parse_single_parameter(
                    param_name,
                    param_schema,
                    param_name in required_params
                )
                if param:
                    parameters.append(param)
        elif isinstance(params_data, list):
            # Array of parameter objects
            for param_obj in params_data:
                if isinstance(param_obj, dict) and 'name' in param_obj:
                    param = self._parse_single_parameter(
                        param_obj['name'],
                        param_obj,
                        param_obj.get('required', False)
                    )
                    if param:
                        parameters.append(param)
        elif isinstance(params_data, dict):
            # Direct parameter definitions
            for param_name, param_schema in params_data.items():
                if param_name not in ['type', 'required', 'properties']:
                    param = self._parse_single_parameter(
                        param_name,
                        param_schema,
                        False  # Assume optional if not specified
                    )
                    if param:
                        parameters.append(param)

        return parameters

    def _parse_single_parameter(self, name: str, schema: Any, required: bool) -> Optional[Parameter]:
        """Parse a single parameter."""
        try:
            # Handle simple type strings
            if isinstance(schema, str):
                schema = {'type': schema}

            if not isinstance(schema, dict):
                return None

            # Extract parameter info
            param_type = schema.get('type', 'string')

            # Handle array types
            if isinstance(param_type, list):
                # Use first non-null type
                param_type = next((t for t in param_type if t != 'null'), 'string')

            description = schema.get('description', f"Parameter: {name}")
            default = schema.get('default')

            # Build constraints
            constraints = {}
            for key in ['minimum', 'maximum', 'minLength', 'maxLength', 'pattern',
                       'enum', 'format', 'minItems', 'maxItems']:
                if key in schema:
                    constraints[key] = schema[key]

            # Get nested schema for complex types
            nested_schema = None
            if param_type in ['object', 'array']:
                nested_schema = schema

            return Parameter(
                name=name,
                type=param_type,
                description=description[:300],  # Limit to max length
                required=required,
                default=default,
                constraints=constraints if constraints else None,
                schema=nested_schema
            )
        except Exception as e:
            print(f"Warning: Failed to parse parameter '{name}': {e}")
            return None

    def _extract_return_type(self, tool_schema: Dict[str, Any]) -> Optional[str]:
        """Extract return type from tool schema."""
        # Check various return type locations
        return_info = (tool_schema.get('returns') or
                      tool_schema.get('return') or
                      tool_schema.get('response') or
                      tool_schema.get('output'))

        if return_info:
            if isinstance(return_info, str):
                return return_info
            elif isinstance(return_info, dict):
                return return_info.get('type', 'object')

        return None

    def _parse_examples(self, tool_schema: Dict[str, Any]) -> List[Example]:
        """Parse examples from tool schema."""
        examples = []

        examples_data = tool_schema.get('examples', [])
        if not isinstance(examples_data, list):
            examples_data = [examples_data]

        for i, example_data in enumerate(examples_data):
            if isinstance(example_data, dict):
                example = Example(
                    title=example_data.get('title', f"Example {i+1}"),
                    input=example_data.get('input', example_data.get('params', {})),
                    output=example_data.get('output', example_data.get('result')),
                    description=example_data.get('description')
                )
                examples.append(example)
            elif isinstance(example_data, str):
                # Simple string example
                example = Example(
                    title=f"Example {i+1}",
                    input={},
                    description=example_data
                )
                examples.append(example)

        return examples[:5]  # Limit to max 5 examples