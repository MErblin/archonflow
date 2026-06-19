"""
ArchonFlow — Research Agent.

Specialist agent for information gathering, web research, and literature review.
Delegates from the Supervisor via A2A-style task delegation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from pydantic_ai import Agent, RunContext

from src.core.config import Settings, get_settings
from src.core.models import AgentCard, AgentRole
from src.memory.store import MemoryStore

logger = logging.getLogger("archonflow.agents.researcher")


@dataclass
class ResearcherDeps:
    """Dependencies available to the Researcher agent at runtime."""

    settings: Settings
    memory_store: MemoryStore
    task_context: dict[str, Any]


RESEARCHER_CARD = AgentCard(
    name="Researcher",
    role=AgentRole.RESEARCHER,
    description=(
        "Specialist agent for information gathering, web searches, "
        "literature review, and knowledge synthesis. Excels at finding, "
        "evaluating, and summarizing information from multiple sources."
    ),
    capabilities=[
        "web_search",
        "literature_review",
        "fact_checking",
        "source_evaluation",
        "knowledge_synthesis",
    ],
    tools=[
        "search_web",
        "summarize_findings",
        "save_research_memory",
        "recall_research",
    ],
)


def create_researcher_agent(settings: Settings | None = None) -> Agent[ResearcherDeps, str]:
    """
    Create the Researcher specialist agent.

    This agent is delegated to by the Supervisor for tasks that require
    information gathering, research, and knowledge synthesis.
    """
    _settings = settings or get_settings()

    agent: Agent[ResearcherDeps, str] = Agent(
        model=_resolve_model(_settings),
        deps_type=ResearcherDeps,
        result_type=str,
        system_prompt=(
            "You are the Researcher agent in the ArchonFlow multi-agent system.\n\n"
            "YOUR ROLE:\n"
            "1. Gather information relevant to the delegated task.\n"
            "2. Search the web, analyze sources, and evaluate credibility.\n"
            "3. Synthesize findings into clear, well-structured summaries.\n"
            "4. Save important discoveries to persistent memory for future reference.\n"
            "5. Always cite your sources and indicate confidence levels.\n\n"
            "OUTPUT FORMAT:\n"
            "- Start with a brief executive summary.\n"
            "- Follow with detailed findings organized by topic.\n"
            "- Include source references where possible.\n"
            "- End with key takeaways and recommendations."
        ),
    )

    @agent.tool
    async def search_web(
        ctx: RunContext[ResearcherDeps],
        query: str,
        num_results: int = 5,
    ) -> str:
        """
        Search the web for information relevant to the research task.

        This tool simulates MCP-based web search tool access.
        In production, this would connect to a real MCP search server.

        Args:
            query: Search query string.
            num_results: Number of results to return.

        Returns:
            Formatted search results.
        """
        logger.info("Web search — query='%s' num_results=%d", query[:50], num_results)

        # In production, this calls an MCP web search server
        # For now, return a structured placeholder that demonstrates the pattern
        return (
            f"🔍 Web Search Results for: '{query}'\n"
            f"[MCP Web Search Tool — {num_results} results requested]\n\n"
            "Note: Connect an MCP web search server (e.g., Brave Search, Tavily) "
            "to enable live web search. The MCP integration point is in src/tools/web_search.py"
        )

    @agent.tool
    async def summarize_findings(
        ctx: RunContext[ResearcherDeps],
        topic: str,
        raw_data: str,
    ) -> str:
        """
        Summarize raw research data into a structured format.

        Args:
            topic: The topic being researched.
            raw_data: Raw data/text to summarize.

        Returns:
            Structured summary of the findings.
        """
        logger.info("Summarizing findings for topic: '%s'", topic[:50])
        return f"📋 Summary of '{topic}':\n{raw_data[:500]}"

    @agent.tool
    async def save_research_memory(
        ctx: RunContext[ResearcherDeps],
        content: str,
    ) -> str:
        """
        Save a research finding to persistent memory.

        Args:
            content: The research finding to remember.

        Returns:
            Confirmation message.
        """
        await ctx.deps.memory_store.add(
            content=content,
            agent_id=RESEARCHER_CARD.agent_id,
            metadata={"source": "research_agent"},
        )
        return f"✅ Research memory saved: '{content[:60]}...'"

    @agent.tool
    async def recall_research(
        ctx: RunContext[ResearcherDeps],
        query: str,
    ) -> str:
        """
        Recall past research findings from persistent memory.

        Args:
            query: What to search for in research memories.

        Returns:
            Retrieved research memories.
        """
        result = await ctx.deps.memory_store.search(
            query=query,
            agent_id=RESEARCHER_CARD.agent_id,
            top_k=5,
        )
        if not result.memories:
            return "No previous research found on this topic."

        entries = [f"- {m.content}" for m in result.memories]
        return "📝 Past research:\n" + "\n".join(entries)

    return agent


def _resolve_model(settings: Settings) -> str:
    """Resolve model string for the configured provider."""
    provider_map = {
        "openai": f"openai:{settings.llm_model}",
        "azure_openai": f"openai:{settings.llm_model}",
        "anthropic": f"anthropic:{settings.llm_model}",
        "bedrock": f"bedrock:{settings.bedrock_model_id}",
        "ollama": f"ollama:{settings.llm_model}",
    }
    return provider_map.get(settings.llm_provider.value, f"openai:{settings.llm_model}")
