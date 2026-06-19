"""
ArchonFlow — Agent Framework.

Multi-agent orchestration with A2A-style delegation and MCP tool access.
Provides a registry of agents, each with an AgentCard describing its capabilities.
"""

from __future__ import annotations

from src.agents.supervisor import create_supervisor_agent
from src.agents.researcher import create_researcher_agent
from src.agents.analyst import create_analyst_agent
from src.agents.writer import create_writer_agent

__all__ = [
    "create_supervisor_agent",
    "create_researcher_agent",
    "create_analyst_agent",
    "create_writer_agent",
]
