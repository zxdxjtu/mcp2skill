"""
TypeScript parser for MCP specifications.

This module provides a parser for extracting MCP specifications from TypeScript source code.
Uses regex-based parsing since we don't have a TypeScript AST parser in Python.
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from ..models.mcp_spec import MCPSpecification, SourceType
from ..models.tool_definition import ToolDefinition, Parameter, Example


class TypeScriptParser:
    """
    Parse MCP specifications from TypeScript source code.

    Uses regex-based parsing to extract tool definitions from TypeScript files.
    Supports both class-based and function-based MCP tool definitions.
    """

    def parse_mcp_spec(self, source_path: str) -> MCPSpecification:
        """
        Parse an MCP specification from a TypeScript source file.

        Args:
            source_path: Path to the TypeScript source file

        Returns:
            MCPSpecification: Parsed MCP specification

        Raises:
            FileNotFoundError: If source file doesn't exist
            ValueError: If no tools found or invalid TypeScript structure
        """
        source_file = Path(source_path)
        if not source_file.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except UnicodeDecodeError:
            raise ValueError(f"Cannot decode file as UTF-8: {source_path}")

        # Extract MCP metadata
        metadata = self._extract_metadata(source_code, source_file)

        # Parse tools from the source code
        tools = self._parse_tools(source_code)

        if not tools:
            raise ValueError(f"No MCP tools found in: {source_path}")

        return MCPSpecification(
            name=metadata['name'],
            description=metadata['description'],
            version=metadata.get('version'),
            author=metadata.get('author'),
            tools=tools,
            source_type=SourceType.TYPESCRIPT,
            source_path=str(source_path),
            metadata=metadata.get('extra', {})
        )

    def _extract_metadata(self, source_code: str, source_file: Path) -> Dict[str, Any]:
        """Extract MCP metadata from TypeScript source."""
        metadata = {}

        # Look for metadata constants or exports
        patterns = [
            (r'export\s+const\s+MCP_NAME\s*=\s*["\']([^"\']+)["\']', 'name'),
            (r'export\s+const\s+MCP_VERSION\s*=\s*["\']([^"\']+)["\']', 'version'),
            (r'export\s+const\s+MCP_AUTHOR\s*=\s*["\']([^"\']+)["\']', 'author'),
            (r'export\s+const\s+MCP_DESCRIPTION\s*=\s*["\']([^"\']+)["\']', 'description'),
        ]

        for pattern, key in patterns:
            match = re.search(pattern, source_code)
            if match:
                metadata[key] = match.group(1)

        # Look for package metadata in comments
        package_comment = re.search(r'/\*\*[\s\S]*?@package\s+(\S+)[\s\S]*?\*/', source_code)
        if package_comment and 'name' not in metadata:
            metadata['name'] = package_comment.group(1)

        # Extract from file header comment
        header_comment = re.search(r'^/\*\*[\s\S]*?\*/', source_code)
        if header_comment:
            comment_text = header_comment.group(0)
            # Extract description from first line of comment
            desc_match = re.search(r'/\*\*\s*\n?\s*\*?\s*([^@\n]+)', comment_text)
            if desc_match and 'description' not in metadata:
                metadata['description'] = desc_match.group(1).strip()

        # Fallback values
        if 'name' not in metadata:
            metadata['name'] = source_file.stem.replace('_', '-')

        if 'description' not in metadata:
            metadata['description'] = f"MCP server from {source_file.name}"

        return metadata

    def _parse_tools(self, source_code: str) -> List[ToolDefinition]:
        """Parse tool definitions from TypeScript source."""
        tools = []

        # Parse class-based tools
        tools.extend(self._parse_class_tools(source_code))

        # Parse function-based tools
        tools.extend(self._parse_function_tools(source_code))

        # Parse exported tool objects
        tools.extend(self._parse_tool_objects(source_code))

        return tools

    def _parse_class_tools(self, source_code: str) -> List[ToolDefinition]:
        """Parse tools from TypeScript classes."""
        tools = []

        # Find MCP tool classes
        class_pattern = r'(?:export\s+)?class\s+(\w+)(?:\s+extends\s+\w+)?(?:\s+implements\s+\w+)?\s*\{([\s\S]*?)\n\}'

        for class_match in re.finditer(class_pattern, source_code):
            class_name = class_match.group(1)
            class_body = class_match.group(2)

            # Check if this is an MCP class
            if not self._is_mcp_class(class_name, class_body, source_code):
                continue

            # Parse methods as tools
            method_pattern = r'(?:public\s+)?(?:async\s+)?(\w+)\s*\([^)]*\)(?:\s*:\s*[^{]+)?\s*\{[^}]*\}'

            for method_match in re.finditer(method_pattern, class_body):
                method_name = method_match.group(1)

                # Skip constructor and private methods
                if method_name in ['constructor'] or method_name.startswith('_'):
                    continue

                # Extract method details
                method_text = method_match.group(0)
                tool = self._parse_method_as_tool(method_name, method_text, class_name)
                if tool:
                    tools.append(tool)

        return tools

    def _parse_function_tools(self, source_code: str) -> List[ToolDefinition]:
        """Parse standalone function tools."""
        tools = []

        # Find decorated or exported functions that look like tools
        func_pattern = r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)(?:\s*:\s*([^{]+))?\s*\{([\s\S]*?)\n\}'

        for func_match in re.finditer(func_pattern, source_code):
            func_name = func_match.group(1)
            params = func_match.group(2)
            return_type = func_match.group(3)
            func_body = func_match.group(4)

            # Check if this looks like an MCP tool
            if self._is_tool_function(func_name, source_code):
                tool = self._parse_function_as_tool(
                    func_name,
                    params,
                    return_type,
                    func_body,
                    source_code
                )
                if tool:
                    tools.append(tool)

        return tools

    def _parse_tool_objects(self, source_code: str) -> List[ToolDefinition]:
        """Parse tool definitions from exported objects."""
        tools = []

        # Find tool definition objects
        tool_obj_pattern = r'(?:export\s+)?const\s+(\w+)(?::\s*Tool(?:Definition)?)?\s*=\s*\{([^}]+)\}'

        for obj_match in re.finditer(tool_obj_pattern, source_code):
            obj_name = obj_match.group(1)
            obj_body = obj_match.group(2)

            # Parse tool from object literal
            tool = self._parse_tool_object(obj_name, obj_body)
            if tool:
                tools.append(tool)

        # Also look for arrays of tools
        array_pattern = r'(?:export\s+)?const\s+tools\s*(?::\s*Tool(?:Definition)?\[\])?\s*=\s*\[([\s\S]*?)\]'
        array_match = re.search(array_pattern, source_code)
        if array_match:
            array_content = array_match.group(1)
            # Parse each tool in the array
            for tool_obj in re.finditer(r'\{([^}]+)\}', array_content):
                tool = self._parse_tool_object("tool", tool_obj.group(1))
                if tool:
                    tools.append(tool)

        return tools

    def _is_mcp_class(self, class_name: str, class_body: str, source_code: str) -> bool:
        """Check if a class is an MCP tool class."""
        # Check class name
        if 'Tool' in class_name or 'MCP' in class_name or 'Handler' in class_name:
            return True

        # Check if extends/implements MCP interfaces
        if re.search(rf'class\s+{class_name}\s+extends\s+.*MCP', source_code):
            return True
        if re.search(rf'class\s+{class_name}.*implements\s+.*Tool', source_code):
            return True

        # Check for tool-like decorators (TypeScript decorators)
        if re.search(rf'@(?:Tool|MCP|Handler)\s*(?:\([^)]*\))?\s*class\s+{class_name}', source_code):
            return True

        return False

    def _is_tool_function(self, func_name: str, source_code: str) -> bool:
        """Check if a function is an MCP tool."""
        # Check function name patterns
        if func_name.startswith('tool_') or func_name.startswith('handle'):
            return True

        # Check for decorators
        if re.search(rf'@(?:tool|mcp|handler)\s*(?:\([^)]*\))?\s*(?:export\s+)?(?:async\s+)?function\s+{func_name}', source_code):
            return True

        # Check if function is in a tools export
        if re.search(rf'tools\s*(?::|=)\s*\{{[^}}]*{func_name}[^}}]*\}}', source_code):
            return True

        return False

    def _parse_method_as_tool(self, method_name: str, method_text: str, class_name: str) -> Optional[ToolDefinition]:
        """Parse a class method as a tool."""
        try:
            # Extract JSDoc comment if exists
            jsdoc = self._extract_jsdoc_before(method_text)
            description, detailed = self._parse_jsdoc_description(jsdoc)

            # Parse parameters
            params_match = re.search(r'\(([^)]*)\)', method_text)
            parameters = []
            if params_match:
                params_str = params_match.group(1)
                parameters = self._parse_parameters(params_str, jsdoc)

            # Extract return type
            return_type = self._extract_return_type(method_text, jsdoc)

            # Build tool name
            tool_name = f"{class_name.lower()}_{method_name}" if not method_name.startswith(class_name.lower()) else method_name

            return ToolDefinition(
                name=tool_name,
                description=description[:500],
                detailed_description=detailed,
                parameters=parameters,
                return_type=return_type
            )
        except Exception as e:
            print(f"Warning: Failed to parse method '{method_name}': {e}")
            return None

    def _parse_function_as_tool(
        self,
        func_name: str,
        params: str,
        return_type: Optional[str],
        func_body: str,
        source_code: str
    ) -> Optional[ToolDefinition]:
        """Parse a function as a tool."""
        try:
            # Find JSDoc comment for this function
            jsdoc_pattern = rf'/\*\*[\s\S]*?\*/\s*(?:export\s+)?(?:async\s+)?function\s+{func_name}'
            jsdoc_match = re.search(jsdoc_pattern, source_code)
            jsdoc = jsdoc_match.group(0) if jsdoc_match else ""

            description, detailed = self._parse_jsdoc_description(jsdoc)

            # Parse parameters
            parameters = self._parse_parameters(params, jsdoc)

            # Parse return type
            if not return_type:
                return_type = self._extract_return_type_from_jsdoc(jsdoc)

            return ToolDefinition(
                name=func_name,
                description=description[:500],
                detailed_description=detailed,
                parameters=parameters,
                return_type=self._normalize_ts_type(return_type) if return_type else None
            )
        except Exception as e:
            print(f"Warning: Failed to parse function '{func_name}': {e}")
            return None

    def _parse_tool_object(self, obj_name: str, obj_body: str) -> Optional[ToolDefinition]:
        """Parse a tool from an object literal."""
        try:
            # Extract properties
            name = self._extract_obj_property(obj_body, 'name') or obj_name
            description = self._extract_obj_property(obj_body, 'description') or f"Tool: {name}"

            # Parse parameters
            params_str = self._extract_obj_property(obj_body, 'parameters', is_object=True)
            parameters = []
            if params_str:
                parameters = self._parse_parameters_from_object(params_str)

            # Extract other properties
            category = self._extract_obj_property(obj_body, 'category')

            return ToolDefinition(
                name=name,
                description=description[:500],
                parameters=parameters,
                category=category
            )
        except Exception as e:
            print(f"Warning: Failed to parse tool object '{obj_name}': {e}")
            return None

    def _parse_parameters(self, params_str: str, jsdoc: str = "") -> List[Parameter]:
        """Parse parameters from TypeScript parameter list."""
        parameters = []

        if not params_str.strip():
            return parameters

        # Parse JSDoc @param tags
        param_docs = self._extract_param_docs_from_jsdoc(jsdoc)

        # Split parameters (handle nested types)
        params = self._split_parameters(params_str)

        for param in params:
            param = param.strip()
            if not param:
                continue

            # Parse parameter
            param_info = self._parse_single_parameter(param)
            if param_info:
                # Add description from JSDoc if available
                if param_info['name'] in param_docs:
                    param_info['description'] = param_docs[param_info['name']]

                parameters.append(Parameter(
                    name=param_info['name'],
                    type=param_info['type'],
                    description=param_info.get('description', f"Parameter: {param_info['name']}")[:300],
                    required=param_info.get('required', True),
                    default=param_info.get('default')
                ))

        return parameters

    def _split_parameters(self, params_str: str) -> List[str]:
        """Split parameter string handling nested types."""
        params = []
        current = []
        depth = 0

        for char in params_str:
            if char in '<[{(':
                depth += 1
            elif char in '>]})':
                depth -= 1
            elif char == ',' and depth == 0:
                params.append(''.join(current).strip())
                current = []
                continue

            current.append(char)

        if current:
            params.append(''.join(current).strip())

        return params

    def _parse_single_parameter(self, param_str: str) -> Optional[Dict[str, Any]]:
        """Parse a single TypeScript parameter."""
        # Handle destructured parameters
        if param_str.startswith('{'):
            # Simplified: treat as object parameter
            return {
                'name': 'options',
                'type': 'object',
                'required': '?' not in param_str
            }

        # Parse parameter with type annotation
        # Pattern: name(?)(:type)(=default)
        pattern = r'^(\w+)(\?)?\s*(?::\s*([^=]+))?\s*(?:=\s*(.+))?$'
        match = re.match(pattern, param_str)

        if match:
            name = match.group(1)
            optional = bool(match.group(2))
            type_str = match.group(3)
            default_str = match.group(4)

            return {
                'name': name,
                'type': self._normalize_ts_type(type_str) if type_str else 'string',
                'required': not optional and default_str is None,
                'default': self._parse_default_value(default_str) if default_str else None
            }

        return None

    def _normalize_ts_type(self, ts_type: str) -> str:
        """Convert TypeScript type to JSON Schema type."""
        if not ts_type:
            return 'string'

        ts_type = ts_type.strip()

        # Basic type mappings
        type_map = {
            'string': 'string',
            'number': 'number',
            'boolean': 'boolean',
            'bool': 'boolean',
            'object': 'object',
            'any': 'object',
            'unknown': 'object',
            'void': 'null',
            'null': 'null',
            'undefined': 'null',
        }

        # Check for array types
        if '[]' in ts_type or ts_type.startswith('Array<'):
            return 'array'

        # Check for object-like types
        if ts_type.startswith('{') or 'Record<' in ts_type:
            return 'object'

        # Check for union types (simplified)
        if '|' in ts_type:
            # Pick the first non-null type
            types = ts_type.split('|')
            for t in types:
                t = t.strip()
                if t != 'null' and t != 'undefined':
                    return self._normalize_ts_type(t)

        # Direct mapping
        for key, value in type_map.items():
            if key in ts_type.lower():
                return value

        return 'string'  # Default

    def _parse_default_value(self, default_str: str) -> Any:
        """Parse default value from string."""
        default_str = default_str.strip()

        # Boolean values
        if default_str == 'true':
            return True
        elif default_str == 'false':
            return False

        # Null/undefined
        elif default_str in ['null', 'undefined']:
            return None

        # Numbers
        elif default_str.replace('.', '').replace('-', '').isdigit():
            return float(default_str) if '.' in default_str else int(default_str)

        # Strings
        elif default_str.startswith('"') or default_str.startswith("'"):
            return default_str[1:-1]

        # Arrays
        elif default_str == '[]':
            return []

        # Objects
        elif default_str == '{}':
            return {}

        return None

    def _extract_jsdoc_before(self, text: str) -> str:
        """Extract JSDoc comment before a function/method."""
        # Look for /** ... */ pattern
        jsdoc_match = re.search(r'/\*\*([\s\S]*?)\*/', text)
        return jsdoc_match.group(0) if jsdoc_match else ""

    def _parse_jsdoc_description(self, jsdoc: str) -> Tuple[str, Optional[str]]:
        """Parse description from JSDoc comment."""
        if not jsdoc:
            return ("Tool function", None)

        # Extract main description (everything before first @tag)
        desc_match = re.search(r'/\*\*\s*\n?\s*\*?\s*([^@]+)', jsdoc)
        if desc_match:
            full_desc = desc_match.group(1)
            # Clean up asterisks and whitespace
            lines = []
            for line in full_desc.split('\n'):
                line = re.sub(r'^\s*\*\s?', '', line)
                if line.strip():
                    lines.append(line.strip())

            if lines:
                description = lines[0]
                detailed = '\n'.join(lines[1:]) if len(lines) > 1 else None
                return (description, detailed)

        return ("Tool function", None)

    def _extract_param_docs_from_jsdoc(self, jsdoc: str) -> Dict[str, str]:
        """Extract parameter documentation from JSDoc."""
        param_docs = {}

        # Find all @param tags
        param_pattern = r'@param\s+(?:\{[^}]+\}\s+)?(\w+)(?:\s+-?\s+(.+))?'
        for match in re.finditer(param_pattern, jsdoc):
            param_name = match.group(1)
            param_desc = match.group(2)
            if param_desc:
                # Clean up description
                param_desc = re.sub(r'^\s*\*\s?', '', param_desc)
                param_docs[param_name] = param_desc.strip()

        return param_docs

    def _extract_return_type(self, method_text: str, jsdoc: str) -> Optional[str]:
        """Extract return type from method signature or JSDoc."""
        # Try to extract from TypeScript signature
        return_match = re.search(r'\):\s*([^{]+)\s*\{', method_text)
        if return_match:
            return self._normalize_ts_type(return_match.group(1))

        # Try to extract from JSDoc
        return self._extract_return_type_from_jsdoc(jsdoc)

    def _extract_return_type_from_jsdoc(self, jsdoc: str) -> Optional[str]:
        """Extract return type from JSDoc @returns tag."""
        returns_match = re.search(r'@returns?\s+(?:\{([^}]+)\})?', jsdoc)
        if returns_match and returns_match.group(1):
            return self._normalize_ts_type(returns_match.group(1))
        return None

    def _extract_obj_property(self, obj_body: str, prop: str, is_object: bool = False) -> Optional[str]:
        """Extract property value from object literal."""
        if is_object:
            # Look for nested object
            pattern = rf'{prop}\s*:\s*\{{([^}}]+)\}}'
        else:
            # Look for string or simple value
            pattern = rf'{prop}\s*:\s*["\']?([^,"\']+)["\']?'

        match = re.search(pattern, obj_body)
        return match.group(1) if match else None

    def _parse_parameters_from_object(self, params_str: str) -> List[Parameter]:
        """Parse parameters from an object definition."""
        parameters = []

        # Simple parsing of object properties
        prop_pattern = r'(\w+)\s*:\s*\{([^}]+)\}'
        for match in re.finditer(prop_pattern, params_str):
            param_name = match.group(1)
            param_def = match.group(2)

            # Extract type and required
            type_match = re.search(r'type\s*:\s*["\'](\w+)["\']', param_def)
            req_match = re.search(r'required\s*:\s*(true|false)', param_def)
            desc_match = re.search(r'description\s*:\s*["\']([^"\']+)["\']', param_def)

            parameters.append(Parameter(
                name=param_name,
                type=type_match.group(1) if type_match else 'string',
                description=(desc_match.group(1) if desc_match else f"Parameter: {param_name}")[:300],
                required=req_match.group(1) == 'true' if req_match else False
            ))

        return parameters