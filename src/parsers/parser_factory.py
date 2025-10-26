"""
Parser factory for selecting appropriate MCP parsers.

This module provides a factory class to automatically select and instantiate
the correct parser based on file type or explicit parser type.
"""

from pathlib import Path
from typing import Optional, Union
from ..models.mcp_spec import MCPSpecification, SourceType
from .json_schema_parser import JSONSchemaParser
from .python_parser import PythonParser
from .typescript_parser import TypeScriptParser


class ParserFactory:
    """
    Factory for creating MCP parsers based on source type.

    Automatically detects the appropriate parser type from file extension
    or allows explicit parser selection.
    """

    # Mapping of file extensions to parser classes
    EXTENSION_MAP = {
        '.json': JSONSchemaParser,
        '.py': PythonParser,
        '.ts': TypeScriptParser,
        '.js': TypeScriptParser,  # JavaScript uses same parser as TypeScript
        '.tsx': TypeScriptParser,
        '.jsx': TypeScriptParser,
    }

    # Mapping of source types to parser classes
    SOURCE_TYPE_MAP = {
        SourceType.JSON_SCHEMA: JSONSchemaParser,
        SourceType.PYTHON: PythonParser,
        SourceType.TYPESCRIPT: TypeScriptParser,
    }

    @classmethod
    def create_parser(
        cls,
        source_path: Optional[str] = None,
        source_type: Optional[SourceType] = None
    ) -> Union[JSONSchemaParser, PythonParser, TypeScriptParser]:
        """
        Create an appropriate parser instance.

        Args:
            source_path: Path to source file (used to detect parser type)
            source_type: Explicit source type to use

        Returns:
            Parser instance

        Raises:
            ValueError: If parser type cannot be determined or is unsupported
        """
        # If source type is explicitly provided, use it
        if source_type:
            if source_type not in cls.SOURCE_TYPE_MAP:
                raise ValueError(f"Unsupported source type: {source_type}")
            return cls.SOURCE_TYPE_MAP[source_type]()

        # Otherwise, detect from file extension
        if source_path:
            file_path = Path(source_path)
            extension = file_path.suffix.lower()

            if extension not in cls.EXTENSION_MAP:
                raise ValueError(
                    f"Unsupported file extension: {extension}. "
                    f"Supported extensions: {', '.join(cls.EXTENSION_MAP.keys())}"
                )

            return cls.EXTENSION_MAP[extension]()

        # No way to determine parser type
        raise ValueError(
            "Cannot determine parser type. "
            "Please provide either source_path or source_type."
        )

    @classmethod
    def parse(
        cls,
        source_path: str,
        source_type: Optional[SourceType] = None
    ) -> MCPSpecification:
        """
        Parse an MCP specification using the appropriate parser.

        This is a convenience method that creates a parser and immediately
        uses it to parse the specification.

        Args:
            source_path: Path to source file
            source_type: Optional explicit source type

        Returns:
            MCPSpecification: Parsed MCP specification

        Raises:
            ValueError: If parser type cannot be determined
            FileNotFoundError: If source file doesn't exist
            Various parsing exceptions from specific parsers
        """
        parser = cls.create_parser(source_path, source_type)
        return parser.parse_mcp_spec(source_path)

    @classmethod
    def supports_file(cls, file_path: str) -> bool:
        """
        Check if a file type is supported.

        Args:
            file_path: Path to check

        Returns:
            bool: True if file type is supported
        """
        extension = Path(file_path).suffix.lower()
        return extension in cls.EXTENSION_MAP

    @classmethod
    def get_supported_extensions(cls) -> list[str]:
        """
        Get list of supported file extensions.

        Returns:
            List of supported extensions
        """
        return list(cls.EXTENSION_MAP.keys())

    @classmethod
    def detect_source_type(cls, file_path: str) -> Optional[SourceType]:
        """
        Detect source type from file path.

        Args:
            file_path: Path to analyze

        Returns:
            SourceType if detected, None otherwise
        """
        extension = Path(file_path).suffix.lower()

        if extension == '.json':
            return SourceType.JSON_SCHEMA
        elif extension == '.py':
            return SourceType.PYTHON
        elif extension in ['.ts', '.tsx', '.js', '.jsx']:
            return SourceType.TYPESCRIPT

        return None