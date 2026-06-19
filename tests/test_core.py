"""Tests for core models and configuration."""

from __future__ import annotations

import pytest

from src.core.config import Environment, LLMProvider, Settings, VectorStoreProvider
from src.core.models import (
    AgentCard,
    AgentMessage,
    AgentRole,
    AgentStatus,
    ApprovalDecision,
    ApprovalRequest,
    MessageRole,
    Task,
    TaskPriority,
    TaskStatus,
    WorkflowState,
)


class TestSettings:
    """Tests for the Settings configuration."""

    def test_default_settings(self) -> None:
        """Settings should load with sensible defaults."""
        settings = Settings()
        assert settings.app_name == "archonflow"
        assert settings.app_env == Environment.DEVELOPMENT
        assert settings.debug is True
        assert settings.llm_provider == LLMProvider.OPENAI

    def test_environment_detection(self) -> None:
        """Settings should correctly detect development vs production."""
        dev_settings = Settings(app_env="development")
        assert dev_settings.is_development is True
        assert dev_settings.is_production is False

        prod_settings = Settings(app_env="production")
        assert prod_settings.is_production is True
        assert prod_settings.is_development is False


class TestAgentCard:
    """Tests for the A2A Agent Card model."""

    def test_agent_card_creation(self) -> None:
        """Agent cards should generate a unique ID and timestamp."""
        card = AgentCard(
            name="TestAgent",
            role=AgentRole.RESEARCHER,
            description="A test agent",
        )
        assert card.agent_id is not None
        assert card.name == "TestAgent"
        assert card.role == AgentRole.RESEARCHER
        assert card.status == AgentStatus.IDLE
        assert card.created_at is not None

    def test_agent_card_with_capabilities(self) -> None:
        """Agent cards should store capabilities and tools."""
        card = AgentCard(
            name="FullAgent",
            role=AgentRole.ANALYST,
            description="Full-featured agent",
            capabilities=["code_analysis", "architecture_review"],
            tools=["read_file", "analyze_code"],
        )
        assert len(card.capabilities) == 2
        assert "code_analysis" in card.capabilities
        assert len(card.tools) == 2


class TestTask:
    """Tests for the Task model lifecycle."""

    def test_task_creation(self) -> None:
        """Tasks should initialize with PENDING status."""
        task = Task(title="Test Task", description="A test task")
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.MEDIUM
        assert task.completed_at is None

    def test_task_lifecycle(self) -> None:
        """Tasks should transition through their lifecycle correctly."""
        task = Task(title="Lifecycle Test", description="Test")

        task.mark_in_progress()
        assert task.status == TaskStatus.IN_PROGRESS

        task.mark_awaiting_approval()
        assert task.status == TaskStatus.AWAITING_APPROVAL

        task.mark_completed({"result": "done"})
        assert task.status == TaskStatus.COMPLETED
        assert task.output_data == {"result": "done"}
        assert task.completed_at is not None

    def test_task_failure(self) -> None:
        """Tasks should record error details on failure."""
        task = Task(title="Fail Test", description="Test")
        task.mark_failed("Something went wrong")
        assert task.status == TaskStatus.FAILED
        assert task.error == "Something went wrong"


class TestWorkflowState:
    """Tests for the WorkflowState model."""

    def test_workflow_creation(self) -> None:
        """Workflows should initialize with the user query."""
        wf = WorkflowState(user_query="test query")
        assert wf.user_query == "test query"
        assert wf.status == TaskStatus.PENDING
        assert len(wf.tasks) == 0

    def test_add_task(self) -> None:
        """Workflows should track added tasks."""
        wf = WorkflowState(user_query="test")
        task = Task(title="Sub-task 1", description="Do something")
        wf.add_task(task)
        assert len(wf.tasks) == 1
        assert wf.tasks[0].title == "Sub-task 1"

    def test_add_message(self) -> None:
        """Workflows should track agent messages."""
        wf = WorkflowState(user_query="test")
        msg = AgentMessage(
            role=MessageRole.AGENT,
            sender="supervisor",
            recipient="researcher",
            content="Please research this",
        )
        wf.add_message(msg)
        assert len(wf.messages) == 1

    def test_pending_and_completed_tasks(self) -> None:
        """Workflows should filter tasks by status."""
        wf = WorkflowState(user_query="test")

        task1 = Task(title="T1", description="First")
        task2 = Task(title="T2", description="Second")
        wf.add_task(task1)
        wf.add_task(task2)

        assert len(wf.get_pending_tasks()) == 2
        assert len(wf.get_completed_tasks()) == 0

        task1.mark_completed()
        assert len(wf.get_pending_tasks()) == 1
        assert len(wf.get_completed_tasks()) == 1

    def test_approval_request(self) -> None:
        """Workflows should handle oversight approval requests."""
        wf = WorkflowState(user_query="test")
        task = Task(title="Sensitive Task", description="Needs approval")
        wf.add_task(task)

        approval = ApprovalRequest(
            task_id=task.task_id,
            agent_id="agent-1",
            checkpoint_name="test_checkpoint",
            summary="Should I proceed?",
        )
        wf.add_approval_request(approval)

        assert len(wf.pending_approvals) == 1
        assert wf.status == TaskStatus.AWAITING_APPROVAL
        assert task.status == TaskStatus.AWAITING_APPROVAL
