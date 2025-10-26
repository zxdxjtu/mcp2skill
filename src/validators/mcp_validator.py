"""
MCP specification validator.

This module provides validation for MCP specifications to ensure they meet
the requirements for conversion to Claude Skills.
"""

from typing import List, Dict, Optional, Any
from ..models.mcp_spec import MCPSpecification
from ..models.tool_definition import ToolDefinition, Parameter


class MCPValidator:
    """
    Validate MCP specifications for Claude Skill compatibility.

    Performs validation checks to ensure MCP specifications can be
    successfully converted to Claude Skills.
    """

    # Validation configuration
    MAX_TOOLS = 50  # Maximum tools per skill
    MAX_TOOL_NAME_LENGTH = 50
    MAX_PARAM_NAME_LENGTH = 30
    MAX_DESCRIPTION_LENGTH = 500
    RESERVED_TOOL_NAMES = [
        'constructor', 'prototype', '__proto__', 'hasOwnProperty',
        'toString', 'valueOf', 'toJSON'
    ]

    def validate(self, spec: MCPSpecification) -> Dict[str, Any]:
        """
        Validate an MCP specification.

        Args:
            spec: MCP specification to validate

        Returns:
            Validation result with 'valid' boolean and any errors/warnings

        Example:
            {
                'valid': True,
                'errors': [],
                'warnings': ['Tool X has no examples'],
                'stats': {'tools': 10, 'total_params': 45}
            }
        """
        result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'stats': {}
        }

        # Validate basic specification
        self._validate_spec_metadata(spec, result)

        # Validate tools
        self._validate_tools(spec.tools, result)

        # Collect statistics
        result['stats'] = self._collect_stats(spec)

        # Set overall validity
        result['valid'] = len(result['errors']) == 0

        return result

    def _validate_spec_metadata(self, spec: MCPSpecification, result: Dict[str, Any]) -> None:
        """Validate MCP specification metadata."""
        # Check name
        if not spec.name:
            result['errors'].append("MCP specification must have a name")
        elif len(spec.name) > self.MAX_TOOL_NAME_LENGTH:
            result['errors'].append(
                f"MCP name '{spec.name}' exceeds {self.MAX_TOOL_NAME_LENGTH} characters"
            )
        elif not self._is_valid_identifier(spec.name):
            result['errors'].append(
                f"MCP name '{spec.name}' is not a valid identifier (use alphanumeric and hyphens)"
            )

        # Check description
        if not spec.description:
            result['warnings'].append("MCP specification should have a description")
        elif len(spec.description) > self.MAX_DESCRIPTION_LENGTH:
            result['warnings'].append(
                f"MCP description exceeds {self.MAX_DESCRIPTION_LENGTH} characters and will be truncated"
            )

        # Check version format if provided
        if spec.version and not self._is_valid_semver(spec.version):
            result['warnings'].append(f"Version '{spec.version}' is not in semver format (e.g., 1.0.0)")

    def _validate_tools(self, tools: List[ToolDefinition], result: Dict[str, Any]) -> None:
        """Validate all tools in the specification."""
        if not tools:
            result['errors'].append("MCP specification must have at least one tool")
            return

        if len(tools) > self.MAX_TOOLS:
            result['errors'].append(
                f"MCP has {len(tools)} tools, exceeds maximum of {self.MAX_TOOLS}"
            )

        # Check for duplicate tool names
        tool_names = [tool.name for tool in tools]
        duplicates = self._find_duplicates(tool_names)
        if duplicates:
            result['errors'].append(f"Duplicate tool names found: {', '.join(duplicates)}")

        # Validate each tool
        for tool in tools:
            self._validate_single_tool(tool, result)

    def _validate_single_tool(self, tool: ToolDefinition, result: Dict[str, Any]) -> None:
        """Validate a single tool definition."""
        # Check tool name
        if not tool.name:
            result['errors'].append("Tool must have a name")
        elif len(tool.name) > self.MAX_TOOL_NAME_LENGTH:
            result['errors'].append(
                f"Tool name '{tool.name}' exceeds {self.MAX_TOOL_NAME_LENGTH} characters"
            )
        elif not self._is_valid_identifier(tool.name):
            result['errors'].append(
                f"Tool name '{tool.name}' is not a valid identifier (use snake_case)"
            )
        elif tool.name in self.RESERVED_TOOL_NAMES:
            result['errors'].append(
                f"Tool name '{tool.name}' is reserved and cannot be used"
            )

        # Check description
        if not tool.description and not tool.detailed_description:
            result['errors'].append(f"Tool '{tool.name}' must have a description")
        elif tool.description and len(tool.description) > self.MAX_DESCRIPTION_LENGTH:
            result['warnings'].append(
                f"Tool '{tool.name}' description exceeds {self.MAX_DESCRIPTION_LENGTH} characters"
            )

        # Validate parameters
        if tool.parameters:
            self._validate_parameters(tool.name, tool.parameters, result)

        # Check for examples
        if not tool.examples:
            result['warnings'].append(f"Tool '{tool.name}' has no usage examples")

        # Check annotations
        if tool.annotations:
            self._validate_annotations(tool.name, tool.annotations, result)

    def _validate_parameters(self, tool_name: str, params: List[Parameter], result: Dict[str, Any]) -> None:
        """Validate tool parameters."""
        # Check for duplicate parameter names
        param_names = [p.name for p in params]
        duplicates = self._find_duplicates(param_names)
        if duplicates:
            result['errors'].append(
                f"Tool '{tool_name}' has duplicate parameter names: {', '.join(duplicates)}"
            )

        # Validate each parameter
        for param in params:
            self._validate_single_parameter(tool_name, param, result)

        # Check required parameters come before optional ones
        found_optional = False
        for param in params:
            if not param.required:
                found_optional = True
            elif found_optional:
                result['warnings'].append(
                    f"Tool '{tool_name}': Required parameter '{param.name}' "
                    f"comes after optional parameters"
                )

    def _validate_single_parameter(self, tool_name: str, param: Parameter, result: Dict[str, Any]) -> None:
        """Validate a single parameter."""
        # Check parameter name
        if not param.name:
            result['errors'].append(f"Tool '{tool_name}': Parameter must have a name")
        elif len(param.name) > self.MAX_PARAM_NAME_LENGTH:
            result['errors'].append(
                f"Tool '{tool_name}': Parameter name '{param.name}' "
                f"exceeds {self.MAX_PARAM_NAME_LENGTH} characters"
            )
        elif not self._is_valid_identifier(param.name):
            result['errors'].append(
                f"Tool '{tool_name}': Parameter name '{param.name}' "
                f"is not a valid identifier (use snake_case)"
            )

        # Check parameter type
        valid_types = ['string', 'number', 'integer', 'boolean', 'object', 'array', 'null']
        if param.type not in valid_types:
            result['warnings'].append(
                f"Tool '{tool_name}': Parameter '{param.name}' "
                f"has non-standard type '{param.type}'"
            )

        # Check description
        if not param.description:
            result['warnings'].append(
                f"Tool '{tool_name}': Parameter '{param.name}' has no description"
            )

        # Validate constraints
        if param.constraints:
            self._validate_constraints(tool_name, param, result)

        # Check for complex types without schema
        if param.type in ['object', 'array'] and not param.schema:
            result['warnings'].append(
                f"Tool '{tool_name}': Parameter '{param.name}' of type '{param.type}' "
                f"should have a schema definition"
            )

        # Check default value type matches parameter type
        if param.default is not None and not param.required:
            self._validate_default_value(tool_name, param, result)

    def _validate_constraints(self, tool_name: str, param: Parameter, result: Dict[str, Any]) -> None:
        """Validate parameter constraints."""
        constraints = param.constraints

        # Type-specific constraint validation
        if param.type in ['string']:
            valid_constraints = ['minLength', 'maxLength', 'pattern', 'enum', 'format']
        elif param.type in ['number', 'integer']:
            valid_constraints = ['minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum', 'multipleOf']
        elif param.type == 'array':
            valid_constraints = ['minItems', 'maxItems', 'uniqueItems']
        else:
            valid_constraints = []

        # Check for invalid constraints for the type
        for key in constraints.keys():
            if valid_constraints and key not in valid_constraints and key != 'enum':
                result['warnings'].append(
                    f"Tool '{tool_name}': Parameter '{param.name}' "
                    f"has constraint '{key}' which may not apply to type '{param.type}'"
                )

    def _validate_default_value(self, tool_name: str, param: Parameter, result: Dict[str, Any]) -> None:
        """Validate that default value matches parameter type."""
        default = param.default
        param_type = param.type

        # Type checking
        type_valid = False
        if param_type == 'string' and isinstance(default, str):
            type_valid = True
        elif param_type == 'number' and isinstance(default, (int, float)):
            type_valid = True
        elif param_type == 'integer' and isinstance(default, int):
            type_valid = True
        elif param_type == 'boolean' and isinstance(default, bool):
            type_valid = True
        elif param_type == 'array' and isinstance(default, list):
            type_valid = True
        elif param_type == 'object' and isinstance(default, dict):
            type_valid = True
        elif param_type == 'null' and default is None:
            type_valid = True

        if not type_valid:
            result['warnings'].append(
                f"Tool '{tool_name}': Parameter '{param.name}' "
                f"default value type doesn't match parameter type '{param_type}'"
            )

    def _validate_annotations(self, tool_name: str, annotations: Dict[str, Any], result: Dict[str, Any]) -> None:
        """Validate tool annotations."""
        known_annotations = ['readOnly', 'destructive', 'deprecated', 'experimental', 'beta']

        for key, value in annotations.items():
            if key not in known_annotations:
                result['warnings'].append(
                    f"Tool '{tool_name}': Unknown annotation '{key}'"
                )

            # Validate annotation values
            if key in ['readOnly', 'destructive', 'deprecated', 'experimental', 'beta']:
                if not isinstance(value, bool):
                    result['warnings'].append(
                        f"Tool '{tool_name}': Annotation '{key}' should be boolean, got {type(value).__name__}"
                    )

    def _collect_stats(self, spec: MCPSpecification) -> Dict[str, Any]:
        """Collect statistics about the MCP specification."""
        stats = {
            'tools': len(spec.tools),
            'total_params': sum(len(tool.parameters or []) for tool in spec.tools),
            'tools_with_examples': sum(1 for tool in spec.tools if tool.examples),
            'tools_with_categories': sum(1 for tool in spec.tools if tool.category),
            'deprecated_tools': sum(
                1 for tool in spec.tools
                if tool.annotations and tool.annotations.get('deprecated')
            ),
        }

        # Parameter type distribution
        type_counts = {}
        for tool in spec.tools:
            if tool.parameters:
                for param in tool.parameters:
                    type_counts[param.type] = type_counts.get(param.type, 0) + 1

        stats['param_types'] = type_counts

        return stats

    def _is_valid_identifier(self, name: str) -> bool:
        """Check if a name is a valid identifier."""
        if not name:
            return False

        # For MCP names (with hyphens)
        if '-' in name:
            return all(
                part.replace('_', '').isalnum()
                for part in name.split('-')
                if part
            )

        # For tool/parameter names (snake_case)
        return name.replace('_', '').isalnum() and not name[0].isdigit()

    def _is_valid_semver(self, version: str) -> bool:
        """Check if version string is in semver format."""
        import re
        pattern = r'^\d+\.\d+\.\d+(?:-[\w.]+)?(?:\+[\w.]+)?$'
        return bool(re.match(pattern, version))

    def _find_duplicates(self, items: List[str]) -> List[str]:
        """Find duplicate items in a list."""
        seen = set()
        duplicates = set()
        for item in items:
            if item in seen:
                duplicates.add(item)
            seen.add(item)
        return list(duplicates)