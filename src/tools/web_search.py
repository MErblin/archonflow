"""
ArchonFlow — MCP Web Search Tool Server.

Provides web search capabilities to agents via the Model Context Protocol.
In production, this connects to search APIs like Brave Search, Tavily,
or Google Custom Search.

MCP Integration:
    Agents access this tool via the MCP protocol. The Supervisor and
    Research agents can discover and invoke this tool at runtime.
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger("archonflow.tools.web_search")


class WebSearchResult(BaseModel):
    """A single web search result."""

    title: str = Field(..., description="Page title")
    url: str = Field(..., description="Page URL")
    snippet: str = Field(..., description="Text snippet from the page")
    relevance_score: float = Field(default=0.0, description="Relevance score 0-1")


class WebSearchResponse(BaseModel):
    """Response from a web search query."""

    query: str
    results: list[WebSearchResult]
    total_results: int


async def search_web(
    query: str,
    num_results: int = 5,
    search_provider: str = "mock",
) -> WebSearchResponse:
    """
    Execute a web search query.

    This is the MCP tool server endpoint. In production, this would
    connect to a real search API. For development, it returns a mock
    response that demonstrates the data flow.

    MCP Tool Metadata:
        name: web_search
        description: Search the web for information
        input_schema:
            query: str - The search query
            num_results: int - Number of results (1-20)

    Args:
        query: Search query string.
        num_results: Number of results to return.
        search_provider: Search backend ('mock', 'brave', 'tavily').

    Returns:
        WebSearchResponse with search results.
    """
    logger.info(
        "MCP Web Search — query='%s' provider=%s num=%d",
        query[:50],
        search_provider,
        num_results,
    )

    if search_provider == "mock":
        return _mock_search(query, num_results)

    # Production integrations would go here:
    # if search_provider == "brave":
    #     return await _brave_search(query, num_results)
    # if search_provider == "tavily":
    #     return await _tavily_search(query, num_results)

    return _mock_search(query, num_results)


def _mock_search(query: str, num_results: int) -> WebSearchResponse:
    """Return mock search results for development."""
    mock_results = [
        WebSearchResult(
            title=f"Result {i+1} for: {query}",
            url=f"https://example.com/result-{i+1}",
            snippet=f"This is a mock search result #{i+1} for the query '{query}'. "
            "In production, this connects to Brave Search, Tavily, or Google Custom Search via MCP.",
            relevance_score=round(1.0 - (i * 0.15), 2),
        )
        for i in range(min(num_results, 5))
    ]
    return WebSearchResponse(
        query=query,
        results=mock_results,
        total_results=len(mock_results),
    )


def get_mcp_tool_definition() -> dict[str, Any]:
    """
    Return the MCP tool definition for web search.

    This metadata is published to agents so they can discover
    and invoke this tool via the MCP protocol.
    """
    return {
        "name": "web_search",
        "description": "Search the web for information on any topic.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query",
                },
                "num_results": {
                    "type": "integer",
                    "description": "Number of results to return (1-20)",
                    "default": 5,
                    "minimum": 1,
                    "maximum": 20,
                },
            },
            "required": ["query"],
        },
    }
