"""
Tests for MCP parsers.

This module contains unit tests for JSON Schema, Python, and TypeScript parsers.
"""

import json
import pytest
from pathlib import Path
from src.parsers import JSONSchemaParser, PythonParser, TypeScriptParser, ParserFactory
from src.models.mcp_spec import SourceType


class TestJSONSchemaParser:
    """Tests for JSON Schema parser."""

    def test_parse_valid_schema(self, tmp_path):
        """Test parsing a valid JSON schema."""
        schema = {
            "name": "test-mcp",
            "description": "Test MCP server",
            "version": "1.0.0",
            "tools": {
                "test_tool": {
                    "description": "A test tool",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "input": {
                                "type": "string",
                                "description": "Input parameter"
                            }
                        },
                        "required": ["input"]
                    }
                }
            }
        }

        schema_file = tmp_path / "test.json"
        schema_file.write_text(json.dumps(schema))

        parser = JSONSchemaParser()
        spec = parser.parse_mcp_spec(str(schema_file))

        assert spec.name == "test-mcp"
        assert spec.description == "Test MCP server"
        assert spec.version == "1.0.0"
        assert len(spec.tools) == 1
        assert spec.tools[0].name == "test_tool"
        assert len(spec.tools[0].parameters) == 1

    def test_parse_missing_file(self):
        """Test parsing a non-existent file."""
        parser = JSONSchemaParser()

        with pytest.raises(FileNotFoundError):
            parser.parse_mcp_spec("/nonexistent/file.json")

    def test_parse_invalid_json(self, tmp_path):
        """Test parsing invalid JSON."""
        invalid_file = tmp_path / "invalid.json"
        invalid_file.write_text("{ invalid json }")

        parser = JSONSchemaParser()

        with pytest.raises(ValueError, match="Invalid JSON"):
            parser.parse_mcp_spec(str(invalid_file))


class TestPythonParser:
    """Tests for Python parser."""

    def test_parse_python_module(self, tmp_path):
        """Test parsing a Python module with MCP tools."""
        python_code = '''
"""Test MCP server module."""

__mcp_name__ = "test-mcp"
__mcp_version__ = "1.0.0"
__mcp_description__ = "Test MCP server"

def tool_hello(name: str = "World") -> str:
    """
    Say hello to someone.

    Args:
        name: Name to greet

    Returns:
        str: Greeting message
    """
    return f"Hello, {name}!"

@mcp_tool
def tool_add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
        '''

        python_file = tmp_path / "test_mcp.py"
        python_file.write_text(python_code)

        parser = PythonParser()
        spec = parser.parse_mcp_spec(str(python_file))

        assert spec.name == "test-mcp"
        assert spec.version == "1.0.0"
        assert len(spec.tools) >= 1

        # Find the hello tool
        hello_tool = next((t for t in spec.tools if t.name == "hello"), None)
        assert hello_tool is not None
        assert "hello" in hello_tool.description.lower() or "Say hello" in hello_tool.description

    def test_parse_invalid_python(self, tmp_path):
        """Test parsing invalid Python code."""
        invalid_file = tmp_path / "invalid.py"
        invalid_file.write_text("def invalid syntax")

        parser = PythonParser()

        with pytest.raises(SyntaxError):
            parser.parse_mcp_spec(str(invalid_file))


class TestTypeScriptParser:
    """Tests for TypeScript parser."""

    def test_parse_typescript_file(self, tmp_path):
        """Test parsing a TypeScript file with MCP tools."""
        ts_code = '''
/**
 * Test MCP server
 */

export const MCP_NAME = "test-mcp";
export const MCP_VERSION = "1.0.0";

export class TestTools {
    /**
     * Say hello to someone
     * @param name - Name to greet
     * @returns Greeting message
     */
    public hello(name: string = "World"): string {
        return `Hello, ${name}!`;
    }

    /**
     * Add two numbers
     * @param a - First number
     * @param b - Second number
     * @returns Sum of the numbers
     */
    public add(a: number, b: number): number {
        return a + b;
    }
}
        '''

        ts_file = tmp_path / "test_mcp.ts"
        ts_file.write_text(ts_code)

        parser = TypeScriptParser()
        spec = parser.parse_mcp_spec(str(ts_file))

        assert spec.name == "test-mcp"
        assert spec.version == "1.0.0"
        assert len(spec.tools) >= 1

    def test_parse_function_based_tools(self, tmp_path):
        """Test parsing function-based TypeScript tools."""
        ts_code = '''
// MCP Tools

export function tool_hello(name: string): string {
    /** Say hello */
    return `Hello, ${name}!`;
}

export async function tool_fetch(url: string): Promise<any> {
    /** Fetch data from URL */
    return fetch(url);
}
        '''

        ts_file = tmp_path / "tools.ts"
        ts_file.write_text(ts_code)

        parser = TypeScriptParser()
        spec = parser.parse_mcp_spec(str(ts_file))

        assert len(spec.tools) >= 1
        tool_names = [t.name for t in spec.tools]
        assert any("hello" in name for name in tool_names)


class TestParserFactory:
    """Tests for ParserFactory."""

    def test_create_parser_by_extension(self):
        """Test creating parser based on file extension."""
        json_parser = ParserFactory.create_parser("test.json")
        assert isinstance(json_parser, JSONSchemaParser)

        py_parser = ParserFactory.create_parser("test.py")
        assert isinstance(py_parser, PythonParser)

        ts_parser = ParserFactory.create_parser("test.ts")
        assert isinstance(ts_parser, TypeScriptParser)

    def test_create_parser_by_source_type(self):
        """Test creating parser by explicit source type."""
        json_parser = ParserFactory.create_parser(source_type=SourceType.JSON_SCHEMA)
        assert isinstance(json_parser, JSONSchemaParser)

        py_parser = ParserFactory.create_parser(source_type=SourceType.PYTHON)
        assert isinstance(py_parser, PythonParser)

        ts_parser = ParserFactory.create_parser(source_type=SourceType.TYPESCRIPT)
        assert isinstance(ts_parser, TypeScriptParser)

    def test_unsupported_extension(self):
        """Test unsupported file extension."""
        with pytest.raises(ValueError, match="Unsupported file extension"):
            ParserFactory.create_parser("test.xyz")

    def test_detect_source_type(self):
        """Test source type detection."""
        assert ParserFactory.detect_source_type("test.json") == SourceType.JSON_SCHEMA
        assert ParserFactory.detect_source_type("test.py") == SourceType.PYTHON
        assert ParserFactory.detect_source_type("test.ts") == SourceType.TYPESCRIPT
        assert ParserFactory.detect_source_type("test.js") == SourceType.TYPESCRIPT
        assert ParserFactory.detect_source_type("test.unknown") is None