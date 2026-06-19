"""Tests for the Oversight checkpoint manager."""

from __future__ import annotations

import pytest

from src.core.models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalResponse,
    TaskStatus,
    WorkflowState,
)
from src.graph.workflow import GraphContext
from src.oversight.checkpoints import CheckpointManager


class TestCheckpointManager:
    """Tests for Oversight checkpoint management."""

    @pytest.fixture
    def manager(self) -> CheckpointManager:
        """Create a fresh CheckpointManager."""
        return CheckpointManager()

    @pytest.fixture
    def context(self) -> GraphContext:
        """Create a graph context with pending approvals."""
        workflow = WorkflowState(user_query="Test query")
        ctx = GraphContext(workflow=workflow)

        approval = ApprovalRequest(
            task_id="task-1",
            agent_id="agent-1",
            checkpoint_name="test_checkpoint",
            summary="Should we proceed with this action?",
        )
        ctx.workflow.pending_approvals.append(approval)
        return ctx

    def test_register_workflow(self, manager: CheckpointManager, context: GraphContext) -> None:
        """Should register a workflow for tracking."""
        manager.register_workflow(context)
        result = manager.get_workflow(context.workflow.workflow_id)
        assert result is not None
        assert result.workflow.workflow_id == context.workflow.workflow_id

    def test_get_pending_approvals(self, manager: CheckpointManager, context: GraphContext) -> None:
        """Should return pending approval requests."""
        manager.register_workflow(context)
        approvals = manager.get_pending_approvals()
        assert len(approvals) == 1
        assert approvals[0].summary == "Should we proceed with this action?"

    @pytest.mark.asyncio
    async def test_submit_decision(self, manager: CheckpointManager, context: GraphContext) -> None:
        """Should update an approval request with a decision."""
        manager.register_workflow(context)
        request_id = context.workflow.pending_approvals[0].request_id

        response = ApprovalResponse(
            request_id=request_id,
            decision=ApprovalDecision.APPROVED,
            feedback="Looks good, proceed!",
        )

        result = await manager.submit_decision(response)
        assert result is not None
        assert result.decision == ApprovalDecision.APPROVED
        assert result.feedback == "Looks good, proceed!"
        assert result.decided_at is not None

    @pytest.mark.asyncio
    async def test_submit_rejection(self, manager: CheckpointManager, context: GraphContext) -> None:
        """Should handle rejection decisions."""
        manager.register_workflow(context)
        request_id = context.workflow.pending_approvals[0].request_id

        response = ApprovalResponse(
            request_id=request_id,
            decision=ApprovalDecision.REJECTED,
            feedback="Too risky, don't proceed.",
        )

        result = await manager.submit_decision(response)
        assert result is not None
        assert result.decision == ApprovalDecision.REJECTED

    @pytest.mark.asyncio
    async def test_submit_decision_not_found(self, manager: CheckpointManager) -> None:
        """Should return None for unknown request IDs."""
        response = ApprovalResponse(
            request_id="nonexistent",
            decision=ApprovalDecision.APPROVED,
        )
        result = await manager.submit_decision(response)
        assert result is None

    def test_get_all_workflows(self, manager: CheckpointManager) -> None:
        """Should return all registered workflows."""
        wf1 = GraphContext(workflow=WorkflowState(user_query="Query 1"))
        wf2 = GraphContext(workflow=WorkflowState(user_query="Query 2"))
        manager.register_workflow(wf1)
        manager.register_workflow(wf2)
        assert len(manager.get_all_workflows()) == 2
