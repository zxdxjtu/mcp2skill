"""
Python parser for MCP specifications.

This module provides a parser for extracting MCP specifications from Python source code.
"""

import ast
import inspect
from pathlib import Path
from typing import Dict, List, Optional, Any, Type
from ..models.mcp_spec import MCPSpecification, SourceType
from ..models.tool_definition import ToolDefinition, Parameter, Example


class PythonParser:
    """
    Parse MCP specifications from Python source code.

    Extracts tool definitions from Python functions/methods decorated with
    MCP decorators or following MCP naming conventions.
    """

    def parse_mcp_spec(self, source_path: str) -> MCPSpecification:
        """
        Parse an MCP specification from a Python source file.

        Args:
            source_path: Path to the Python source file

        Returns:
            MCPSpecification: Parsed MCP specification

        Raises:
            FileNotFoundError: If source file doesn't exist
            SyntaxError: If Python code is invalid
            ValueError: If no tools found or invalid MCP structure
        """
        source_file = Path(source_path)
        if not source_file.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except UnicodeDecodeError:
            raise ValueError(f"Cannot decode file as UTF-8: {source_path}")

        try:
            tree = ast.parse(source_code)
        except SyntaxError as e:
            raise SyntaxError(f"Invalid Python syntax in {source_path}: {e}")

        # Extract MCP metadata
        metadata = self._extract_metadata(tree, source_file)

        # Parse tools from the AST
        tools = self._parse_tools(tree, source_code)

        if not tools:
            raise ValueError(f"No MCP tools found in: {source_path}")

        return MCPSpecification(
            name=metadata['name'],
            description=metadata['description'],
            version=metadata.get('version'),
            author=metadata.get('author'),
            tools=tools,
            source_type=SourceType.PYTHON,
            source_path=str(source_path),
            metadata=metadata.get('extra', {})
        )

    def _extract_metadata(self, tree: ast.Module, source_file: Path) -> Dict[str, Any]:
        """Extract MCP metadata from Python module."""
        metadata = {}

        # Extract from module docstring
        if ast.get_docstring(tree):
            metadata['description'] = ast.get_docstring(tree).split('\n')[0][:500]

        # Look for module-level variables
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        if target.id == '__mcp_name__' and isinstance(node.value, ast.Constant):
                            metadata['name'] = node.value.value
                        elif target.id == '__mcp_version__' and isinstance(node.value, ast.Constant):
                            metadata['version'] = node.value.value
                        elif target.id == '__mcp_author__' and isinstance(node.value, ast.Constant):
                            metadata['author'] = node.value.value
                        elif target.id == '__mcp_description__' and isinstance(node.value, ast.Constant):
                            metadata['description'] = node.value.value

        # Fallback values
        if 'name' not in metadata:
            # Try to extract from filename
            metadata['name'] = source_file.stem.replace('_', '-')

        if 'description' not in metadata:
            metadata['description'] = f"MCP server from {source_file.name}"

        return metadata

    def _parse_tools(self, tree: ast.Module, source_code: str) -> List[ToolDefinition]:
        """Parse tool definitions from Python AST."""
        tools = []

        # Find MCP tool functions/methods
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                if self._is_mcp_tool(node):
                    tool = self._parse_function_as_tool(node, source_code)
                    if tool:
                        tools.append(tool)
            elif isinstance(node, ast.ClassDef):
                # Check for tool methods in classes
                tools.extend(self._parse_class_tools(node, source_code))

        return tools

    def _is_mcp_tool(self, node: ast.FunctionDef) -> bool:
        """Check if a function is an MCP tool."""
        # Check for MCP decorators
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name):
                if decorator.id in ['mcp_tool', 'tool', 'mcp_function']:
                    return True
            elif isinstance(decorator, ast.Attribute):
                if decorator.attr in ['tool', 'function']:
                    return True

        # Check for naming conventions
        # Tools might be prefixed with 'tool_' or 'handle_'
        if node.name.startswith('tool_') or node.name.startswith('handle_'):
            return True

        # Check if function has type hints suggesting it's a tool
        if node.returns and hasattr(node, 'args'):
            # Functions with specific signatures might be tools
            if len(node.args.args) > 0:
                # Check for context/request as first parameter
                first_arg = node.args.args[0]
                if first_arg.arg in ['context', 'ctx', 'request', 'params']:
                    return True

        return False

    def _parse_function_as_tool(self, node: ast.FunctionDef, source_code: str) -> Optional[ToolDefinition]:
        """Parse a function definition as an MCP tool."""
        try:
            # Extract basic info
            name = node.name
            # Clean up name if it has prefixes
            if name.startswith('tool_'):
                name = name[5:]
            elif name.startswith('handle_'):
                name = name[7:]

            # Get docstring
            docstring = ast.get_docstring(node) or ""
            description, detailed_description = self._parse_docstring(docstring)

            # Parse parameters
            parameters = self._parse_function_parameters(node)

            # Parse return type
            return_type = self._extract_return_type(node)

            # Parse decorators for additional metadata
            category = None
            annotations = {}
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call):
                    # Parse decorator arguments
                    for keyword in decorator.keywords:
                        if keyword.arg == 'category' and isinstance(keyword.value, ast.Constant):
                            category = keyword.value.value
                        elif keyword.arg in ['readonly', 'destructive', 'deprecated']:
                            if isinstance(keyword.value, ast.Constant):
                                annotations[keyword.arg] = keyword.value.value

            # Parse examples from docstring
            examples = self._parse_examples_from_docstring(docstring)

            return ToolDefinition(
                name=name,
                description=description[:500],
                detailed_description=detailed_description,
                parameters=parameters,
                return_type=return_type,
                examples=examples,
                category=category,
                annotations=annotations if annotations else None
            )
        except Exception as e:
            print(f"Warning: Failed to parse function '{node.name}': {e}")
            return None

    def _parse_class_tools(self, class_node: ast.ClassDef, source_code: str) -> List[ToolDefinition]:
        """Parse tools from a class definition."""
        tools = []

        # Check if this is an MCP tools class
        is_mcp_class = False
        for base in class_node.bases:
            if isinstance(base, ast.Name):
                if 'MCP' in base.id or 'Tool' in base.id:
                    is_mcp_class = True
                    break

        # Parse methods as tools
        for node in class_node.body:
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                # Skip private methods and special methods (except __call__)
                if node.name.startswith('_') and node.name != '__call__':
                    continue

                # Check if method should be treated as a tool
                if is_mcp_class or self._is_mcp_tool(node):
                    tool = self._parse_function_as_tool(node, source_code)
                    if tool:
                        # Prefix with class name if not already prefixed
                        if not tool.name.startswith(class_node.name.lower()):
                            tool.name = f"{class_node.name.lower()}_{tool.name}"
                        tools.append(tool)

        return tools

    def _parse_docstring(self, docstring: str) -> tuple[str, Optional[str]]:
        """Parse docstring into description and detailed description."""
        if not docstring:
            return ("Tool function", None)

        lines = docstring.strip().split('\n')

        # First line is the brief description
        description = lines[0].strip()

        # Rest is detailed description if it exists
        detailed = None
        if len(lines) > 1:
            # Find the content before parameter documentation
            detail_lines = []
            for line in lines[1:]:
                # Stop at parameter documentation
                if line.strip().startswith(':param') or line.strip().startswith('Args:'):
                    break
                if line.strip().startswith('Returns:') or line.strip().startswith('Raises:'):
                    break
                detail_lines.append(line)

            if detail_lines:
                detailed = '\n'.join(detail_lines).strip()

        return (description, detailed)

    def _parse_function_parameters(self, node: ast.FunctionDef) -> List[Parameter]:
        """Parse parameters from function definition."""
        parameters = []

        # Get docstring for parameter descriptions
        docstring = ast.get_docstring(node) or ""
        param_docs = self._extract_param_docs(docstring)

        # Skip 'self' or 'cls' parameters
        args = node.args.args
        if args and args[0].arg in ['self', 'cls']:
            args = args[1:]

        # Parse each parameter
        defaults_offset = len(args) - len(node.args.defaults)

        for i, arg in enumerate(args):
            # Skip context/request parameters that might be internal
            if arg.arg in ['ctx', 'context'] and i == 0:
                continue

            # Determine if required (no default value)
            has_default = i >= defaults_offset
            required = not has_default

            # Get default value if exists
            default = None
            if has_default:
                default_node = node.args.defaults[i - defaults_offset]
                default = self._extract_default_value(default_node)

            # Get type from annotation
            param_type = 'string'  # Default type
            if arg.annotation:
                param_type = self._extract_type_from_annotation(arg.annotation)

            # Get description from docstring
            description = param_docs.get(arg.arg, f"Parameter: {arg.arg}")

            parameters.append(Parameter(
                name=arg.arg,
                type=param_type,
                description=description[:300],
                required=required,
                default=default
            ))

        return parameters

    def _extract_param_docs(self, docstring: str) -> Dict[str, str]:
        """Extract parameter documentation from docstring."""
        param_docs = {}

        lines = docstring.split('\n')
        current_param = None
        current_desc = []

        for line in lines:
            line = line.strip()

            # Google/NumPy style
            if line == 'Args:' or line == 'Parameters:':
                continue
            elif line.startswith('Returns:') or line.startswith('Raises:'):
                break

            # Sphinx style
            if line.startswith(':param '):
                if current_param:
                    param_docs[current_param] = ' '.join(current_desc)
                parts = line[7:].split(':', 1)
                current_param = parts[0].strip()
                current_desc = [parts[1].strip()] if len(parts) > 1 else []
            # Google style
            elif '    ' in line and ':' in line and current_param is None:
                parts = line.split(':', 1)
                if parts[0].strip() and not parts[0].startswith(' '):
                    param_name = parts[0].strip()
                    param_desc = parts[1].strip() if len(parts) > 1 else ""
                    param_docs[param_name] = param_desc
            elif current_param and line:
                current_desc.append(line)

        if current_param:
            param_docs[current_param] = ' '.join(current_desc)

        return param_docs

    def _extract_type_from_annotation(self, annotation: ast.expr) -> str:
        """Extract type string from AST annotation."""
        if isinstance(annotation, ast.Name):
            type_map = {
                'str': 'string',
                'int': 'integer',
                'float': 'number',
                'bool': 'boolean',
                'dict': 'object',
                'list': 'array',
                'Dict': 'object',
                'List': 'array'
            }
            return type_map.get(annotation.id, 'string')
        elif isinstance(annotation, ast.Constant):
            return 'string'
        elif isinstance(annotation, ast.Subscript):
            # Handle List[...], Dict[...], etc.
            if isinstance(annotation.value, ast.Name):
                if annotation.value.id in ['List', 'list']:
                    return 'array'
                elif annotation.value.id in ['Dict', 'dict']:
                    return 'object'

        return 'string'  # Default

    def _extract_default_value(self, node: ast.expr) -> Any:
        """Extract default value from AST node."""
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Name):
            if node.id == 'None':
                return None
            elif node.id == 'True':
                return True
            elif node.id == 'False':
                return False
        elif isinstance(node, ast.List):
            return []
        elif isinstance(node, ast.Dict):
            return {}
        elif isinstance(node, ast.Call):
            # Handle things like dict(), list()
            if isinstance(node.func, ast.Name):
                if node.func.id == 'dict':
                    return {}
                elif node.func.id == 'list':
                    return []

        return None

    def _extract_return_type(self, node: ast.FunctionDef) -> Optional[str]:
        """Extract return type from function."""
        if node.returns:
            return self._extract_type_from_annotation(node.returns)

        # Try to infer from docstring
        docstring = ast.get_docstring(node) or ""
        lines = docstring.split('\n')
        for line in lines:
            if line.strip().startswith('Returns:'):
                # Next line might have type info
                idx = lines.index(line)
                if idx + 1 < len(lines):
                    return_line = lines[idx + 1].strip()
                    if 'dict' in return_line.lower():
                        return 'object'
                    elif 'list' in return_line.lower():
                        return 'array'
                    elif 'str' in return_line.lower():
                        return 'string'
                    elif 'bool' in return_line.lower():
                        return 'boolean'
                    elif 'int' in return_line.lower():
                        return 'integer'

        return None

    def _parse_examples_from_docstring(self, docstring: str) -> List[Example]:
        """Parse examples from docstring."""
        examples = []

        lines = docstring.split('\n')
        in_example = False
        current_example = []

        for line in lines:
            if 'Example' in line or 'Usage' in line:
                in_example = True
                if current_example:
                    # Parse previous example
                    example = self._create_example_from_lines(current_example)
                    if example:
                        examples.append(example)
                current_example = []
            elif in_example:
                if line.strip().startswith('>>>'):
                    current_example.append(line)
                elif line.strip() and not line.strip().startswith('Returns:'):
                    current_example.append(line)
                elif not line.strip():
                    if current_example:
                        example = self._create_example_from_lines(current_example)
                        if example:
                            examples.append(example)
                        current_example = []
                        in_example = False

        # Don't forget last example
        if current_example:
            example = self._create_example_from_lines(current_example)
            if example:
                examples.append(example)

        return examples[:5]  # Limit to 5 examples

    def _create_example_from_lines(self, lines: List[str]) -> Optional[Example]:
        """Create an Example from docstring lines."""
        if not lines:
            return None

        # Try to parse as code example
        code_lines = []
        for line in lines:
            if '>>>' in line:
                code_lines.append(line.split('>>>')[-1].strip())

        if code_lines:
            # Simple example with code
            return Example(
                title="Usage example",
                input={},  # Would need more parsing for actual input
                description=' '.join(code_lines)
            )

        # Otherwise use as description
        return Example(
            title="Example",
            input={},
            description=' '.join(lines).strip()
        )