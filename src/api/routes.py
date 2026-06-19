"""
ArchonFlow — API Routes.

Additional FastAPI routes beyond the Oversight endpoints.
Includes health checks, agent registry, memory search, and MCP tool listing.
"""

from __future__ import annotations

from fastapi import APIRouter

from src.agents.supervisor import SUPERVISOR_CARD
from src.agents.researcher import RESEARCHER_CARD
from src.agents.analyst import ANALYST_CARD
from src.agents.writer import WRITER_CARD
from src.core.models import AgentCard
from src.tools.web_search import get_mcp_tool_definition as ws_tool_def
from src.tools.file_system import get_mcp_tool_definitions as fs_tool_defs
from src.tools.database import get_mcp_tool_definition as db_tool_def

router = APIRouter(tags=["System"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint for load balancers and monitoring."""
    return {"status": "healthy", "service": "archonflow"}


@router.get("/agents", response_model=list[AgentCard])
async def list_agents() -> list[AgentCard]:
    """
    List all registered agents and their A2A Agent Cards.

    Returns the public metadata for each agent, including capabilities,
    tools, and current status — following the A2A protocol specification.
    """
    return [
        SUPERVISOR_CARD,
        RESEARCHER_CARD,
        ANALYST_CARD,
        WRITER_CARD,
    ]


@router.get("/agents/{agent_role}", response_model=AgentCard)
async def get_agent_card(agent_role: str) -> AgentCard:
    """
    Get the A2A Agent Card for a specific agent by role.

    Agent Cards describe an agent's capabilities, enabling other agents
    to discover and delegate tasks via the A2A protocol.
    """
    cards = {
        "supervisor": SUPERVISOR_CARD,
        "researcher": RESEARCHER_CARD,
        "analyst": ANALYST_CARD,
        "writer": WRITER_CARD,
    }
    card = cards.get(agent_role.lower())
    if card is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Agent role '{agent_role}' not found")
    return card


@router.get("/tools")
async def list_mcp_tools() -> dict[str, list[dict]]:
    """
    List all available MCP tools.

    Returns the MCP tool definitions that agents can discover and invoke.
    This endpoint simulates the MCP tool discovery mechanism.
    """
    return {
        "tools": [
            ws_tool_def(),
            *fs_tool_defs(),
            db_tool_def(),
        ]
    }
