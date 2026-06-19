"""
ArchonFlow — Shared Pydantic Models.

These models define the core data structures used across the entire system:
agents, tasks, messages, memory, and Human Oversight interactions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from uuid import uuid4

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _new_id() -> str:
    """Generate a unique ID string."""
    return str(uuid4())


# =============================================================================
# Agent Models
# =============================================================================


class AgentRole(StrEnum):
    """Roles that agents can take in the orchestration system."""

    SUPERVISOR = "supervisor"
    RESEARCHER = "researcher"
    ANALYST = "analyst"
    WRITER = "writer"


class AgentStatus(StrEnum):
    """Lifecycle status of an agent."""

    IDLE = "idle"
    RUNNING = "running"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentCard(BaseModel):
    """
    A2A Agent Card — public metadata describing an agent's capabilities.

    Based on the Agent-to-Agent (A2A) protocol specification.
    Agents publish their cards so other agents can discover and delegate tasks.
    """

    agent_id: str = Field(default_factory=_new_id, description="Unique agent identifier")
    name: str = Field(..., description="Human-readable agent name")
    role: AgentRole = Field(..., description="Agent's designated role")
    description: str = Field(..., description="What this agent specializes in")
    capabilities: list[str] = Field(default_factory=list, description="List of capabilities")
    tools: list[str] = Field(default_factory=list, description="Available MCP tools")
    version: str = Field(default="0.1.0", description="Agent version")
    status: AgentStatus = Field(default=AgentStatus.IDLE, description="Current status")
    created_at: datetime = Field(default_factory=_utcnow)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# =============================================================================
# Task Models
# =============================================================================


class TaskStatus(StrEnum):
    """Lifecycle status of a task within the orchestration system."""

    PENDING = "pending"
    DELEGATED = "delegated"
    IN_PROGRESS = "in_progress"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(StrEnum):
    """Priority levels for task execution."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Task(BaseModel):
    """
    A unit of work within the orchestration system.

    Tasks are created by the supervisor, delegated to specialist agents,
    and can be paused at Oversight checkpoints for human approval.
    """

    task_id: str = Field(default_factory=_new_id, description="Unique task identifier")
    title: str = Field(..., description="Short task title")
    description: str = Field(..., description="Detailed task description")
    assigned_to: AgentRole | None = Field(default=None, description="Agent role responsible")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="Current task status")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Task priority")
    parent_task_id: str | None = Field(default=None, description="Parent task for sub-tasks")
    input_data: dict[str, Any] = Field(default_factory=dict, description="Input context for the task")
    output_data: dict[str, Any] = Field(default_factory=dict, description="Results produced by the agent")
    error: str | None = Field(default=None, description="Error message if task failed")
    requires_approval: bool = Field(default=False, description="Whether Oversight approval is needed")
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)
    completed_at: datetime | None = Field(default=None)

    def mark_in_progress(self) -> None:
        """Mark the task as in progress."""
        self.status = TaskStatus.IN_PROGRESS
        self.updated_at = _utcnow()

    def mark_awaiting_approval(self) -> None:
        """Mark the task as waiting for Oversight approval."""
        self.status = TaskStatus.AWAITING_APPROVAL
        self.updated_at = _utcnow()

    def mark_completed(self, output: dict[str, Any] | None = None) -> None:
        """Mark the task as completed with optional output data."""
        self.status = TaskStatus.COMPLETED
        if output:
            self.output_data = output
        self.completed_at = _utcnow()
        self.updated_at = _utcnow()

    def mark_failed(self, error: str) -> None:
        """Mark the task as failed with an error message."""
        self.status = TaskStatus.FAILED
        self.error = error
        self.updated_at = _utcnow()


# =============================================================================
# Message Models (Inter-Agent Communication)
# =============================================================================


class MessageRole(StrEnum):
    """Role of the message sender in agent communication."""

    SYSTEM = "system"
    USER = "user"
    AGENT = "agent"
    TOOL = "tool"


class AgentMessage(BaseModel):
    """
    A message exchanged between agents or between an agent and the user.

    Used for A2A protocol communication, Oversight interactions, and internal
    agent conversations.
    """

    message_id: str = Field(default_factory=_new_id, description="Unique message identifier")
    role: MessageRole = Field(..., description="Who sent the message")
    sender: str = Field(..., description="Sender identifier (agent name or 'user')")
    recipient: str = Field(..., description="Recipient identifier")
    content: str = Field(..., description="Message content")
    task_id: str | None = Field(default=None, description="Associated task")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    timestamp: datetime = Field(default_factory=_utcnow)


# =============================================================================
# Oversight Models
# =============================================================================


class ApprovalDecision(StrEnum):
    """Human decision at an approval checkpoint."""

    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"


class ApprovalRequest(BaseModel):
    """
    A request for human approval at an Oversight checkpoint.

    When an agent reaches a checkpoint that requires human oversight,
    it creates an ApprovalRequest and pauses execution.
    """

    request_id: str = Field(default_factory=_new_id, description="Unique request identifier")
    task_id: str = Field(..., description="Task awaiting approval")
    agent_id: str = Field(..., description="Agent requesting approval")
    checkpoint_name: str = Field(..., description="Name of the Oversight checkpoint")
    summary: str = Field(..., description="Summary of what the agent wants to do")
    details: dict[str, Any] = Field(default_factory=dict, description="Detailed context for the decision")
    decision: ApprovalDecision | None = Field(default=None, description="Human's decision")
    feedback: str | None = Field(default=None, description="Human feedback or modifications")
    created_at: datetime = Field(default_factory=_utcnow)
    decided_at: datetime | None = Field(default=None)

    @property
    def is_pending(self) -> bool:
        """Check if this approval request is still pending."""
        return self.decision is None


class ApprovalResponse(BaseModel):
    """Human response to an approval request."""

    request_id: str = Field(..., description="ID of the approval request")
    decision: ApprovalDecision = Field(..., description="The human's decision")
    feedback: str | None = Field(default=None, description="Optional feedback or modifications")


# =============================================================================
# Workflow State
# =============================================================================


class WorkflowState(BaseModel):
    """
    Global state of the orchestration workflow.

    This state is passed through the pydantic-graph state machine and
    checkpointed for durability.
    """

    workflow_id: str = Field(default_factory=_new_id, description="Unique workflow run identifier")
    user_query: str = Field(..., description="Original user request")
    tasks: list[Task] = Field(default_factory=list, description="All tasks in this workflow")
    messages: list[AgentMessage] = Field(default_factory=list, description="Agent conversation history")
    pending_approvals: list[ApprovalRequest] = Field(
        default_factory=list, description="Oversight approvals waiting for user"
    )
    final_output: str | None = Field(default=None, description="Final workflow output")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="Overall workflow status")
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    def add_task(self, task: Task) -> None:
        """Add a task to the workflow."""
        self.tasks.append(task)
        self.updated_at = _utcnow()

    def add_message(self, message: AgentMessage) -> None:
        """Add a message to the conversation history."""
        self.messages.append(message)
        self.updated_at = _utcnow()

    def add_approval_request(self, request: ApprovalRequest) -> None:
        """Add an approval request and pause the relevant task."""
        self.pending_approvals.append(request)
        # Find and update the associated task
        for task in self.tasks:
            if task.task_id == request.task_id:
                task.mark_awaiting_approval()
                break
        self.status = TaskStatus.AWAITING_APPROVAL
        self.updated_at = _utcnow()

    def get_pending_tasks(self) -> list[Task]:
        """Get all tasks that are still pending execution."""
        return [t for t in self.tasks if t.status == TaskStatus.PENDING]

    def get_completed_tasks(self) -> list[Task]:
        """Get all completed tasks."""
        return [t for t in self.tasks if t.status == TaskStatus.COMPLETED]
