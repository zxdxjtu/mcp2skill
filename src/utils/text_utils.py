"""
Text utilities for MCP to Skill converter.

This module provides utility functions for text processing, including
truncation, slug generation, and markdown formatting.
"""

import re
from typing import Optional


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length, adding suffix if truncated.

    Args:
        text: Text to truncate
        max_length: Maximum length (including suffix)
        suffix: Suffix to add if truncated (default: "...")

    Returns:
        str: Truncated text

    Raises:
        ValueError: If max_length is less than suffix length
    """
    if max_length < len(suffix):
        raise ValueError(f"max_length ({max_length}) must be >= suffix length ({len(suffix)})")

    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def generate_slug(text: str, max_length: Optional[int] = 50) -> str:
    """
    Generate a URL-safe slug from text.

    Args:
        text: Text to convert to slug
        max_length: Maximum slug length (default: 50)

    Returns:
        str: URL-safe slug (lowercase, hyphens, alphanumeric)

    Examples:
        >>> generate_slug("Hello World!")
        'hello-world'
        >>> generate_slug("Create GitHub Issue")
        'create-github-issue'
    """
    # Convert to lowercase
    slug = text.lower()

    # Replace non-alphanumeric characters with hyphens
    slug = re.sub(r'[^a-z0-9]+', '-', slug)

    # Remove leading/trailing hyphens
    slug = slug.strip('-')

    # Collapse multiple hyphens
    slug = re.sub(r'-+', '-', slug)

    # Truncate if needed
    if max_length and len(slug) > max_length:
        slug = slug[:max_length].rstrip('-')

    return slug


def to_snake_case(text: str) -> str:
    """
    Convert text to snake_case.

    Args:
        text: Text to convert

    Returns:
        str: snake_case text

    Examples:
        >>> to_snake_case("HelloWorld")
        'hello_world'
        >>> to_snake_case("createGitHubIssue")
        'create_git_hub_issue'
    """
    # Insert underscore before uppercase letters
    text = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', text)
    text = re.sub(r'([a-z\d])([A-Z])', r'\1_\2', text)

    # Replace spaces and hyphens with underscores
    text = text.replace(' ', '_').replace('-', '_')

    # Convert to lowercase
    text = text.lower()

    # Remove non-alphanumeric characters except underscores
    text = re.sub(r'[^a-z0-9_]+', '_', text)

    # Collapse multiple underscores
    text = re.sub(r'_+', '_', text)

    # Remove leading/trailing underscores
    text = text.strip('_')

    return text


def format_markdown_table(headers: list[str], rows: list[list[str]], alignment: Optional[list[str]] = None) -> str:
    """
    Format data as a markdown table.

    Args:
        headers: List of header names
        rows: List of rows (each row is a list of values)
        alignment: List of alignment indicators ('left', 'center', 'right')

    Returns:
        str: Formatted markdown table

    Examples:
        >>> format_markdown_table(['Name', 'Type'], [['param1', 'string'], ['param2', 'number']])
        '| Name | Type |\\n|------|------|\\n| param1 | string |\\n| param2 | number |'
    """
    if not headers or not rows:
        return ""

    # Calculate column widths
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))

    # Create header row
    header_row = "| " + " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"

    # Create separator row
    if alignment:
        sep_parts = []
        for i, align in enumerate(alignment):
            width = col_widths[i]
            if align == 'center':
                sep_parts.append(':' + '-' * (width - 2) + ':')
            elif align == 'right':
                sep_parts.append('-' * (width - 1) + ':')
            else:  # left or default
                sep_parts.append('-' * width)
    else:
        sep_parts = ['-' * w for w in col_widths]

    sep_row = "| " + " | ".join(sep_parts) + " |"

    # Create data rows
    data_rows = []
    for row in rows:
        formatted_row = "| " + " | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(row)) + " |"
        data_rows.append(formatted_row)

    # Combine all parts
    return "\n".join([header_row, sep_row] + data_rows)


def format_code_block(code: str, language: str = "") -> str:
    """
    Format code as a markdown code block.

    Args:
        code: Code to format
        language: Language identifier for syntax highlighting

    Returns:
        str: Formatted code block

    Examples:
        >>> format_code_block('print("hello")', 'python')
        '```python\\nprint("hello")\\n```'
    """
    return f"```{language}\n{code}\n```"


def escape_markdown(text: str) -> str:
    """
    Escape special markdown characters.

    Args:
        text: Text to escape

    Returns:
        str: Escaped text

    Examples:
        >>> escape_markdown("Use * for emphasis")
        'Use \\\\* for emphasis'
    """
    # Characters that need escaping in markdown
    special_chars = r'\`*_{}[]()#+-.!|'

    for char in special_chars:
        text = text.replace(char, '\\' + char)

    return text


def word_count(text: str) -> int:
    """
    Count words in text.

    Args:
        text: Text to count

    Returns:
        int: Word count
    """
    # Remove extra whitespace and split
    words = text.split()
    return len(words)


def char_count(text: str, include_spaces: bool = True) -> int:
    """
    Count characters in text.

    Args:
        text: Text to count
        include_spaces: Whether to include spaces in count

    Returns:
        int: Character count
    """
    if include_spaces:
        return len(text)
    else:
        return len(text.replace(' ', ''))


def wrap_text(text: str, width: int = 80, indent: str = "") -> str:
    """
    Wrap text to a maximum width.

    Args:
        text: Text to wrap
        width: Maximum line width
        indent: Indentation for wrapped lines

    Returns:
        str: Wrapped text
    """
    import textwrap
    return textwrap.fill(text, width=width, initial_indent=indent, subsequent_indent=indent)


def pluralize(word: str, count: int, plural_form: Optional[str] = None) -> str:
    """
    Return singular or plural form based on count.

    Args:
        word: Singular form
        count: Count to determine singular/plural
        plural_form: Optional custom plural form

    Returns:
        str: Appropriate form with count

    Examples:
        >>> pluralize("tool", 1)
        '1 tool'
        >>> pluralize("tool", 5)
        '5 tools'
    """
    if count == 1:
        return f"{count} {word}"
    else:
        if plural_form:
            return f"{count} {plural_form}"
        else:
            # Simple pluralization (just add 's')
            return f"{count} {word}s"
