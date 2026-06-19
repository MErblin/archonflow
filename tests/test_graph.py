"""Tests for the workflow graph orchestration."""

from __future__ import annotations

import pytest

from src.core.models import TaskStatus, WorkflowState
from src.graph.workflow import (
    GraphContext,
    intake_node,
    plan_node,
    delegate_node,
    synthesize_node,
)


class TestGraphNodes:
    """Tests for individual graph nodes."""

    @pytest.fixture
    def context(self) -> GraphContext:
        """Create a basic graph context for testing."""
        workflow = WorkflowState(user_query="Test query for workflow")
        return GraphContext(workflow=workflow)

    @pytest.mark.asyncio
    async def test_intake_node(self, context: GraphContext) -> None:
        """Intake node should transition to plan step."""
        result = await intake_node(context)
        assert result.context.current_step == "plan"
        assert result.context.workflow.status == TaskStatus.IN_PROGRESS

    @pytest.mark.asyncio
    async def test_plan_node(self, context: GraphContext) -> None:
        """Plan node should transition to delegate step."""
        result = await plan_node(context)
        assert result.context.current_step == "delegate"
        assert result.context.iteration == 1

    @pytest.mark.asyncio
    async def test_delegate_node(self, context: GraphContext) -> None:
        """Delegate node should transition to execute step."""
        result = await delegate_node(context)
        assert result.context.current_step == "execute"

    @pytest.mark.asyncio
    async def test_synthesize_node(self, context: GraphContext) -> None:
        """Synthesize node should complete the workflow."""
        result = await synthesize_node(context)
        assert result.context.current_step == "complete"
        assert result.context.workflow.status == TaskStatus.COMPLETED


class TestGraphContext:
    """Tests for the GraphContext model."""

    def test_context_creation(self) -> None:
        """GraphContext should initialize with default values."""
        workflow = WorkflowState(user_query="Test")
        ctx = GraphContext(workflow=workflow)
        assert ctx.current_step == "intake"
        assert ctx.iteration == 0
        assert ctx.max_iterations == 10

    def test_safety_limit(self) -> None:
        """GraphContext should enforce a maximum iteration limit."""
        workflow = WorkflowState(user_query="Test")
        ctx = GraphContext(workflow=workflow, max_iterations=3)
        assert ctx.max_iterations == 3
