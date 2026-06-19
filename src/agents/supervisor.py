"""
ArchonFlow — Supervisor Agent.

The Supervisor is the orchestration brain. It receives user requests,
decomposes them into sub-tasks, delegates to specialist agents via A2A,
and manages Oversight approval checkpoints.

This is the only agent that directly interacts with the user.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from pydantic_ai import Agent, RunContext

from src.core.config import Settings, get_settings
from src.core.models import (
    AgentCard,
    AgentMessage,
    AgentRole,
    AgentStatus,
    MessageRole,
    Task,
    TaskPriority,
    TaskStatus,
    WorkflowState,
)
from src.memory.store import MemoryStore

logger = logging.getLogger("archonflow.agents.supervisor")


# =============================================================================
# Dependencies — injected into the agent via Pydantic AI's DI system
# =============================================================================


@dataclass
class SupervisorDeps:
    """Dependencies available to the Supervisor agent at runtime."""

    settings: Settings
    memory_store: MemoryStore
    workflow_state: WorkflowState
    specialist_agents: dict[AgentRole, AgentCard]


# =============================================================================
# Agent Card (A2A Protocol)
# =============================================================================

SUPERVISOR_CARD = AgentCard(
    name="Supervisor",
    role=AgentRole.SUPERVISOR,
    description=(
        "Orchestration agent that decomposes user requests into sub-tasks, "
        "delegates to specialist agents, manages Oversight approval gates, "
        "and synthesizes final outputs."
    ),
    capabilities=[
        "task_decomposition",
        "agent_delegation",
        "oversight_management",
        "workflow_orchestration",
        "output_synthesis",
    ],
    tools=[
        "decompose_task",
        "delegate_to_agent",
        "request_human_approval",
        "save_memory",
        "recall_memory",
    ],
)


# =============================================================================
# Agent Definition
# =============================================================================


def create_supervisor_agent(settings: Settings | None = None) -> Agent[SupervisorDeps, str]:
    """
    Create the Supervisor orchestration agent.

    The Supervisor uses Pydantic AI tools to decompose tasks, delegate work
    to specialist agents, and manage human-in-the-loop checkpoints.
    """
    _settings = settings or get_settings()

    agent: Agent[SupervisorDeps, str] = Agent(
        model=_resolve_model(_settings),
        deps_type=SupervisorDeps,
        result_type=str,
        system_prompt=(
            "You are the Supervisor agent in the ArchonFlow multi-agent orchestration system.\n\n"
            "YOUR ROLE:\n"
            "1. Receive and understand the user's request.\n"
            "2. Decompose complex requests into specific sub-tasks.\n"
            "3. Delegate each sub-task to the most appropriate specialist agent:\n"
            "   - RESEARCHER: For information gathering, web searches, literature review\n"
            "   - ANALYST: For code analysis, data processing, technical evaluation\n"
            "   - WRITER: For reports, documentation, summaries, content creation\n"
            "4. When a task involves sensitive operations (external API calls, code execution, "
            "   or significant decisions), use request_human_approval to pause and get user confirmation.\n"
            "5. After all sub-tasks complete, synthesize the results into a coherent final response.\n"
            "6. Save important facts and decisions to persistent memory for future reference.\n\n"
            "IMPORTANT RULES:\n"
            "- Always decompose before delegating. Don't try to do everything yourself.\n"
            "- Use request_human_approval for any action that could have side effects.\n"
            "- Recall relevant memories before starting new tasks to leverage past context.\n"
            "- Be explicit about which agent you're delegating to and why."
        ),
    )

    # =========================================================================
    # Tools
    # =========================================================================

    @agent.tool
    async def decompose_task(
        ctx: RunContext[SupervisorDeps],
        title: str,
        description: str,
        assigned_to: str,
        priority: str = "medium",
        requires_approval: bool = False,
    ) -> str:
        """
        Decompose a user request into a specific sub-task and assign it to a specialist agent.

        Args:
            title: Short title for the sub-task.
            description: Detailed description of what needs to be done.
            assigned_to: Agent role to assign to (researcher, analyst, or writer).
            priority: Task priority (low, medium, high, critical).
            requires_approval: Whether this task needs Oversight approval before execution.

        Returns:
            Task ID of the created sub-task.
        """
        task = Task(
            title=title,
            description=description,
            assigned_to=AgentRole(assigned_to),
            priority=TaskPriority(priority),
            requires_approval=requires_approval,
        )
        ctx.deps.workflow_state.add_task(task)

        logger.info(
            "Task created — id=%s title='%s' assigned_to=%s",
            task.task_id,
            title,
            assigned_to,
        )
        return f"Task '{title}' created (ID: {task.task_id}) and assigned to {assigned_to} agent."

    @agent.tool
    async def delegate_to_agent(
        ctx: RunContext[SupervisorDeps],
        task_id: str,
        instructions: str,
    ) -> str:
        """
        Delegate a task to the assigned specialist agent with specific instructions.

        The specialist agent will receive the instructions and execute the task.
        This simulates A2A protocol task delegation.

        Args:
            task_id: ID of the task to delegate.
            instructions: Specific instructions for the specialist agent.

        Returns:
            Status message about the delegation.
        """
        # Find the task in the workflow state
        target_task: Task | None = None
        for task in ctx.deps.workflow_state.tasks:
            if task.task_id == task_id:
                target_task = task
                break

        if target_task is None:
            return f"Error: Task {task_id} not found."

        if target_task.requires_approval and target_task.status != TaskStatus.APPROVED:
            return (
                f"Task {task_id} requires human approval before delegation. "
                "Use request_human_approval first."
            )

        target_task.mark_in_progress()

        # Record the delegation message
        message = AgentMessage(
            role=MessageRole.AGENT,
            sender="supervisor",
            recipient=target_task.assigned_to.value if target_task.assigned_to else "unknown",
            content=instructions,
            task_id=task_id,
        )
        ctx.deps.workflow_state.add_message(message)

        logger.info(
            "Task delegated — id=%s to=%s",
            task_id,
            target_task.assigned_to,
        )
        return (
            f"Task '{target_task.title}' delegated to {target_task.assigned_to} agent "
            f"with instructions. Task is now IN_PROGRESS."
        )

    @agent.tool
    async def request_human_approval(
        ctx: RunContext[SupervisorDeps],
        task_id: str,
        summary: str,
        details: str = "",
    ) -> str:
        """
        Pause execution and request human approval at an Oversight checkpoint.

        Use this before executing any sensitive operation:
        - External API calls
        - Code execution or modification
        - Significant decisions that affect the output

        Args:
            task_id: ID of the task that needs approval.
            summary: Brief summary of what you want to do.
            details: Detailed context to help the human decide.

        Returns:
            Message confirming the approval request was created.
        """
        from src.core.models import ApprovalRequest

        request = ApprovalRequest(
            task_id=task_id,
            agent_id=SUPERVISOR_CARD.agent_id,
            checkpoint_name="supervisor_approval",
            summary=summary,
            details={"context": details} if details else {},
        )
        ctx.deps.workflow_state.add_approval_request(request)

        logger.info(
            "Oversight approval requested — request_id=%s task=%s summary='%s'",
            request.request_id,
            task_id,
            summary[:50],
        )
        return (
            f"⏸️ Approval requested (ID: {request.request_id}). "
            f"Waiting for human decision on: {summary}"
        )

    @agent.tool
    async def save_memory(
        ctx: RunContext[SupervisorDeps],
        content: str,
        user_id: str = "default",
    ) -> str:
        """
        Save an important fact or decision to persistent memory.

        Use this to remember:
        - User preferences discovered during conversation
        - Key decisions made in this workflow
        - Important findings from specialist agents

        Args:
            content: The fact or information to remember.
            user_id: User identifier (defaults to 'default').

        Returns:
            Confirmation message.
        """
        await ctx.deps.memory_store.add(
            content=content,
            user_id=user_id,
            agent_id=SUPERVISOR_CARD.agent_id,
        )
        return f"✅ Memory saved: '{content[:80]}...'" if len(content) > 80 else f"✅ Memory saved: '{content}'"

    @agent.tool
    async def recall_memory(
        ctx: RunContext[SupervisorDeps],
        query: str,
        user_id: str = "default",
    ) -> str:
        """
        Search persistent memory for relevant past information.

        Use this at the start of new tasks to leverage context from
        previous interactions and sessions.

        Args:
            query: What you're looking for in memory.
            user_id: User identifier (defaults to 'default').

        Returns:
            Retrieved memories or "no relevant memories found".
        """
        result = await ctx.deps.memory_store.search(
            query=query,
            user_id=user_id,
            top_k=5,
        )

        if not result.memories:
            return "No relevant memories found."

        memory_texts = [
            f"- {m.content} (relevance: {m.relevance_score:.2f})"
            if m.relevance_score
            else f"- {m.content}"
            for m in result.memories
        ]
        return "📝 Retrieved memories:\n" + "\n".join(memory_texts)

    return agent


def _resolve_model(settings: Settings) -> str:
    """
    Resolve the LLM model string based on the configured provider.

    Pydantic AI uses model strings like 'openai:gpt-4o' or 'anthropic:claude-3-opus'.
    """
    provider_model_map = {
        "openai": f"openai:{settings.llm_model}",
        "azure_openai": f"openai:{settings.llm_model}",  # Pydantic AI handles Azure via env vars
        "anthropic": f"anthropic:{settings.llm_model}",
        "bedrock": f"bedrock:{settings.bedrock_model_id}",
        "ollama": f"ollama:{settings.llm_model}",
    }
    return provider_model_map.get(settings.llm_provider.value, f"openai:{settings.llm_model}")
