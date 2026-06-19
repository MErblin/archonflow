"""
ArchonFlow — MCP File System Tool Server.

Provides sandboxed file system access to agents via MCP.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger("archonflow.tools.file_system")


class FileContent(BaseModel):
    """Contents of a file read from the file system."""

    path: str = Field(..., description="File path")
    content: str = Field(..., description="File contents")
    size_bytes: int = Field(default=0)
    exists: bool = Field(default=True)


class DirectoryListing(BaseModel):
    """Listing of files in a directory."""

    path: str
    entries: list[str]
    total: int


async def read_file(file_path: str, sandbox_root: str = ".") -> FileContent:
    """
    Read a file from the sandboxed file system.

    MCP Tool Metadata:
        name: read_file
        description: Read the contents of a file

    Args:
        file_path: Relative path to the file.
        sandbox_root: Root directory for sandboxed access.

    Returns:
        FileContent with the file's contents.
    """
    logger.info("MCP File Read — path='%s'", file_path)

    full_path = Path(sandbox_root) / file_path

    # Security: ensure the path doesn't escape the sandbox
    try:
        full_path = full_path.resolve()
        sandbox_resolved = Path(sandbox_root).resolve()
        if not str(full_path).startswith(str(sandbox_resolved)):
            return FileContent(
                path=file_path,
                content="Error: Path escapes sandbox boundary",
                exists=False,
            )
    except (OSError, ValueError):
        return FileContent(
            path=file_path,
            content="Error: Invalid path",
            exists=False,
        )

    if not full_path.exists():
        return FileContent(path=file_path, content="", exists=False)

    if not full_path.is_file():
        return FileContent(
            path=file_path,
            content="Error: Path is not a file",
            exists=True,
        )

    try:
        content = full_path.read_text(encoding="utf-8")
        return FileContent(
            path=file_path,
            content=content,
            size_bytes=full_path.stat().st_size,
            exists=True,
        )
    except UnicodeDecodeError:
        return FileContent(
            path=file_path,
            content="Error: Binary file, cannot read as text",
            size_bytes=full_path.stat().st_size,
            exists=True,
        )


async def list_directory(dir_path: str = ".", sandbox_root: str = ".") -> DirectoryListing:
    """
    List contents of a directory within the sandbox.

    MCP Tool Metadata:
        name: list_directory
        description: List files and folders in a directory

    Args:
        dir_path: Relative path to the directory.
        sandbox_root: Root directory for sandboxed access.

    Returns:
        DirectoryListing with file/folder names.
    """
    full_path = Path(sandbox_root) / dir_path
    if not full_path.is_dir():
        return DirectoryListing(path=dir_path, entries=[], total=0)

    entries = [p.name for p in sorted(full_path.iterdir())]
    return DirectoryListing(path=dir_path, entries=entries, total=len(entries))


def get_mcp_tool_definitions() -> list[dict[str, Any]]:
    """Return MCP tool definitions for file system operations."""
    return [
        {
            "name": "read_file",
            "description": "Read the contents of a file from the file system.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Relative path to the file",
                    },
                },
                "required": ["file_path"],
            },
        },
        {
            "name": "list_directory",
            "description": "List files and folders in a directory.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "dir_path": {
                        "type": "string",
                        "description": "Relative path to the directory",
                        "default": ".",
                    },
                },
            },
        },
    ]
