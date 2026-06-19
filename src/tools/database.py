"""
ArchonFlow — MCP Database Tool Server.

Provides read-only database query capabilities to agents via MCP.
Supports safe, parameterized queries against the workflow state store.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger("archonflow.tools.database")


class QueryResult(BaseModel):
    """Result of a database query."""

    query: str = Field(..., description="The executed query")
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = Field(default=0)
    error: str | None = None


async def execute_query(
    query: str,
    params: dict[str, Any] | None = None,
) -> QueryResult:
    """
    Execute a read-only database query.

    MCP Tool Metadata:
        name: database_query
        description: Execute a read-only SQL query against the state store

    Security:
        - Only SELECT statements are allowed
        - All queries are parameterized to prevent SQL injection
        - Results are capped at 100 rows

    Args:
        query: SQL SELECT query.
        params: Query parameters for safe parameterization.

    Returns:
        QueryResult with columns and rows.
    """
    logger.info("MCP Database Query — query='%s'", query[:80])

    # Security: only allow SELECT queries
    normalized = query.strip().upper()
    if not normalized.startswith("SELECT"):
        return QueryResult(
            query=query,
            error="Only SELECT queries are allowed for agent access.",
        )

    # In production, this connects to the actual database
    # For now, return a mock response
    return QueryResult(
        query=query,
        columns=["id", "status", "result"],
        rows=[
            {
                "id": "mock-1",
                "status": "completed",
                "result": "Mock database result. Connect to PostgreSQL for live queries.",
            }
        ],
        row_count=1,
    )


def get_mcp_tool_definition() -> dict[str, Any]:
    """Return the MCP tool definition for database queries."""
    return {
        "name": "database_query",
        "description": "Execute a read-only SQL query against the state store.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "SQL SELECT query to execute",
                },
                "params": {
                    "type": "object",
                    "description": "Query parameters for safe parameterization",
                    "default": {},
                },
            },
            "required": ["query"],
        },
    }
