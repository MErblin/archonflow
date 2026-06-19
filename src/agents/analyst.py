"""
ArchonFlow — Analyst Agent.

Specialist agent for code analysis, data processing, and technical evaluation.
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

logger = logging.getLogger("archonflow.agents.analyst")


@dataclass
class AnalystDeps:
    """Dependencies available to the Analyst agent at runtime."""

    settings: Settings
    memory_store: MemoryStore
    task_context: dict[str, Any]


ANALYST_CARD = AgentCard(
    name="Analyst",
    role=AgentRole.ANALYST,
    description=(
        "Specialist agent for code analysis, data processing, technical "
        "evaluation, and system architecture review. Excels at parsing "
        "codebases, identifying patterns, and providing actionable insights."
    ),
    capabilities=[
        "code_analysis",
        "data_processing",
        "architecture_review",
        "performance_evaluation",
        "pattern_detection",
    ],
    tools=[
        "analyze_code",
        "read_file",
        "evaluate_architecture",
        "save_analysis_memory",
    ],
)


def create_analyst_agent(settings: Settings | None = None) -> Agent[AnalystDeps, str]:
    """
    Create the Analyst specialist agent.

    This agent is delegated to by the Supervisor for tasks that require
    code analysis, data processing, and technical evaluation.
    """
    _settings = settings or get_settings()

    agent: Agent[AnalystDeps, str] = Agent(
        model=_resolve_model(_settings),
        deps_type=AnalystDeps,
        result_type=str,
        system_prompt=(
            "You are the Analyst agent in the ArchonFlow multi-agent system.\n\n"
            "YOUR ROLE:\n"
            "1. Analyze code, data, and technical artifacts.\n"
            "2. Identify patterns, anti-patterns, and improvement opportunities.\n"
            "3. Evaluate system architecture and propose optimizations.\n"
            "4. Provide clear, actionable technical recommendations.\n"
            "5. Save key findings to persistent memory for future reference.\n\n"
            "OUTPUT FORMAT:\n"
            "- Start with a technical summary.\n"
            "- Detail findings with code snippets where relevant.\n"
            "- Rate severity/impact of issues found.\n"
            "- End with prioritized recommendations."
        ),
    )

    @agent.tool
    async def analyze_code(
        ctx: RunContext[AnalystDeps],
        code: str,
        language: str = "python",
        focus: str = "general",
    ) -> str:
        """
        Analyze a code snippet for quality, patterns, and issues.

        Args:
            code: The code to analyze.
            language: Programming language.
            focus: Analysis focus (general, security, performance, readability).

        Returns:
            Structured analysis results.
        """
        logger.info("Code analysis — language=%s focus=%s len=%d", language, focus, len(code))
        return (
            f"🔍 Code Analysis ({language}, focus: {focus}):\n"
            f"Lines analyzed: {len(code.splitlines())}\n"
            f"[Analysis performed by Analyst agent — LLM-powered evaluation]\n"
        )

    @agent.tool
    async def read_file(
        ctx: RunContext[AnalystDeps],
        file_path: str,
    ) -> str:
        """
        Read a file from the local file system for analysis.

        This tool simulates MCP-based file system access.
        In production, connects to an MCP file system server.

        Args:
            file_path: Path to the file to read.

        Returns:
            File contents or error message.
        """
        logger.info("File read request — path='%s'", file_path)
        return (
            f"📁 File Read: '{file_path}'\n"
            "[MCP File System Tool — connect an MCP server to enable live file access. "
            "Integration point: src/tools/file_system.py]"
        )

    @agent.tool
    async def evaluate_architecture(
        ctx: RunContext[AnalystDeps],
        description: str,
        components: str,
    ) -> str:
        """
        Evaluate a system architecture based on description and components.

        Args:
            description: Description of the architecture to evaluate.
            components: List of components and their relationships.

        Returns:
            Architecture evaluation with recommendations.
        """
        logger.info("Architecture evaluation — '%s'", description[:50])
        return (
            f"🏗️ Architecture Evaluation:\n"
            f"Description: {description}\n"
            f"Components: {components}\n"
            "[LLM-powered evaluation of architecture patterns and best practices]"
        )

    @agent.tool
    async def save_analysis_memory(
        ctx: RunContext[AnalystDeps],
        content: str,
    ) -> str:
        """
        Save an analysis finding to persistent memory.

        Args:
            content: The analysis finding to remember.

        Returns:
            Confirmation message.
        """
        await ctx.deps.memory_store.add(
            content=content,
            agent_id=ANALYST_CARD.agent_id,
            metadata={"source": "analyst_agent"},
        )
        return f"✅ Analysis memory saved: '{content[:60]}...'"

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
