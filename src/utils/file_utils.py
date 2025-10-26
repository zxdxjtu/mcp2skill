"""
File utilities for MCP to Skill converter.

This module provides utility functions for file and directory operations,
including path handling, directory creation, and file writing.
"""

import os
import shutil
import zipfile
from pathlib import Path
from typing import Optional, List


def ensure_directory(path: str) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to create

    Returns:
        Path: Path object for the created directory

    Raises:
        OSError: If directory cannot be created
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def write_file(path: str, content: str, encoding: str = 'utf-8') -> None:
    """
    Write content to a file, creating parent directories if needed.

    Args:
        path: File path to write
        content: Content to write
        encoding: Character encoding (default: utf-8)

    Raises:
        OSError: If file cannot be written
    """
    file_path = Path(path)
    ensure_directory(str(file_path.parent))
    file_path.write_text(content, encoding=encoding)


def read_file(path: str, encoding: str = 'utf-8') -> str:
    """
    Read content from a file.

    Args:
        path: File path to read
        encoding: Character encoding (default: utf-8)

    Returns:
        str: File content

    Raises:
        FileNotFoundError: If file does not exist
        OSError: If file cannot be read
    """
    file_path = Path(path)
    return file_path.read_text(encoding=encoding)


def copy_file(src: str, dest: str) -> None:
    """
    Copy a file from source to destination.

    Args:
        src: Source file path
        dest: Destination file path

    Raises:
        FileNotFoundError: If source file does not exist
        OSError: If file cannot be copied
    """
    ensure_directory(str(Path(dest).parent))
    shutil.copy2(src, dest)


def delete_directory(path: str, ignore_errors: bool = False) -> None:
    """
    Recursively delete a directory and its contents.

    Args:
        path: Directory path to delete
        ignore_errors: If True, ignore errors during deletion

    Raises:
        OSError: If directory cannot be deleted (unless ignore_errors=True)
    """
    dir_path = Path(path)
    if dir_path.exists():
        shutil.rmtree(dir_path, ignore_errors=ignore_errors)


def get_directory_size(path: str) -> int:
    """
    Calculate total size of a directory in bytes.

    Args:
        path: Directory path

    Returns:
        int: Total size in bytes

    Raises:
        FileNotFoundError: If directory does not exist
    """
    total_size = 0
    dir_path = Path(path)

    for item in dir_path.rglob('*'):
        if item.is_file():
            total_size += item.stat().st_size

    return total_size


def create_zip_archive(source_dir: str, output_path: str, exclude_patterns: Optional[List[str]] = None) -> str:
    """
    Create a zip archive from a directory.

    Args:
        source_dir: Directory to archive
        output_path: Path for the output .zip file
        exclude_patterns: List of glob patterns to exclude (e.g., ['*.tmp', '__pycache__'])

    Returns:
        str: Path to the created zip file

    Raises:
        FileNotFoundError: If source directory does not exist
        OSError: If zip cannot be created
    """
    source_path = Path(source_dir)
    if not source_path.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    # Ensure output directory exists
    output_file = Path(output_path)
    ensure_directory(str(output_file.parent))

    # Create zip archive
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in source_path.rglob('*'):
            if file_path.is_file():
                # Check if file matches any exclude pattern
                if exclude_patterns:
                    relative_path = file_path.relative_to(source_path)
                    if any(relative_path.match(pattern) for pattern in exclude_patterns):
                        continue

                # Add file to archive with relative path
                arcname = file_path.relative_to(source_path)
                zipf.write(file_path, arcname=arcname)

    return str(output_path)


def list_files(directory: str, pattern: str = '*', recursive: bool = False) -> List[Path]:
    """
    List files in a directory matching a pattern.

    Args:
        directory: Directory to search
        pattern: Glob pattern to match (default: '*')
        recursive: If True, search recursively

    Returns:
        List[Path]: List of matching file paths

    Raises:
        FileNotFoundError: If directory does not exist
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    if recursive:
        return [p for p in dir_path.rglob(pattern) if p.is_file()]
    else:
        return [p for p in dir_path.glob(pattern) if p.is_file()]


def get_file_extension(path: str) -> str:
    """
    Get file extension from path.

    Args:
        path: File path

    Returns:
        str: File extension including dot (e.g., '.py'), or empty string if no extension
    """
    return Path(path).suffix


def path_exists(path: str) -> bool:
    """
    Check if a path exists.

    Args:
        path: Path to check

    Returns:
        bool: True if path exists, False otherwise
    """
    return Path(path).exists()


def is_file(path: str) -> bool:
    """
    Check if a path is a file.

    Args:
        path: Path to check

    Returns:
        bool: True if path is a file, False otherwise
    """
    return Path(path).is_file()


def is_directory(path: str) -> bool:
    """
    Check if a path is a directory.

    Args:
        path: Path to check

    Returns:
        bool: True if path is a directory, False otherwise
    """
    return Path(path).is_dir()
