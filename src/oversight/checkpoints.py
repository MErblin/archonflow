"""
ArchonFlow — Oversight Checkpoint Management.

Manages the lifecycle of human oversight approval gates:
creating checkpoints, storing decisions, and resuming workflows.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from src.core.models import (
    ApprovalDecision,
    ApprovalRequest,
    ApprovalResponse,
    WorkflowState,
)
from src.graph.workflow import GraphContext

logger = logging.getLogger("archonflow.oversight")


class CheckpointManager:
    """
    Manages Human Oversight approval checkpoints.

    In production, this would be backed by a durable store (PostgreSQL).
    For now, it uses an in-memory store for simplicity.
    """

    def __init__(self) -> None:
        # In-memory store: workflow_id → GraphContext
        self._workflows: dict[str, GraphContext] = {}
        # Event signals for approval resolution
        self._approval_events: dict[str, asyncio.Event] = {}

    def register_workflow(self, context: GraphContext) -> None:
        """Register a workflow context for Human Oversight tracking."""
        self._workflows[context.workflow.workflow_id] = context
        logger.info("Workflow registered — id=%s", context.workflow.workflow_id)

    def get_workflow(self, workflow_id: str) -> GraphContext | None:
        """Get a registered workflow context by ID."""
        return self._workflows.get(workflow_id)

    def get_all_workflows(self) -> list[GraphContext]:
        """Get all registered workflow contexts."""
        return list(self._workflows.values())

    def get_pending_approvals(self, workflow_id: str | None = None) -> list[ApprovalRequest]:
        """
        Get all pending approval requests, optionally filtered by workflow.

        Args:
            workflow_id: Filter to a specific workflow. If None, returns all.

        Returns:
            List of pending ApprovalRequest objects.
        """
        approvals: list[ApprovalRequest] = []

        workflows = (
            [self._workflows[workflow_id]]
            if workflow_id and workflow_id in self._workflows
            else self._workflows.values()
        )

        for ctx in workflows:
            for req in ctx.workflow.pending_approvals:
                if req.is_pending:
                    approvals.append(req)

        return approvals

    async def submit_decision(
        self,
        response: ApprovalResponse,
    ) -> ApprovalRequest | None:
        """
        Submit a human decision for an approval request.

        Finds the approval request across all workflows, updates it with
        the decision, and signals the workflow to resume.

        Args:
            response: The human's decision.

        Returns:
            The updated ApprovalRequest, or None if not found.
        """
        # Search all workflows for the approval request
        for ctx in self._workflows.values():
            for req in ctx.workflow.pending_approvals:
                if req.request_id == response.request_id:
                    # Update the approval request
                    req.decision = response.decision
                    req.feedback = response.feedback
                    req.decided_at = datetime.now(timezone.utc)

                    logger.info(
                        "Approval decision — request=%s decision=%s feedback='%s'",
                        req.request_id,
                        response.decision.value,
                        response.feedback[:50] if response.feedback else "none",
                    )

                    # Signal the workflow to resume
                    event_key = f"{ctx.workflow.workflow_id}:{req.request_id}"
                    if event_key in self._approval_events:
                        self._approval_events[event_key].set()

                    return req

        logger.warning("Approval request not found — id=%s", response.request_id)
        return None

    async def wait_for_approval(
        self,
        workflow_id: str,
        request_id: str,
        timeout: float = 3600.0,
    ) -> ApprovalRequest | None:
        """
        Wait for a specific approval request to be resolved.

        Creates an asyncio Event and blocks until the human submits
        their decision (or the timeout expires).

        Args:
            workflow_id: The workflow containing the approval.
            request_id: The specific approval request to wait for.
            timeout: Maximum time to wait in seconds (default: 1 hour).

        Returns:
            The resolved ApprovalRequest, or None if timed out.
        """
        event_key = f"{workflow_id}:{request_id}"
        self._approval_events[event_key] = asyncio.Event()

        try:
            await asyncio.wait_for(
                self._approval_events[event_key].wait(),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            logger.warning(
                "Approval timed out — workflow=%s request=%s",
                workflow_id,
                request_id,
            )
            return None
        finally:
            self._approval_events.pop(event_key, None)

        # Return the updated approval request
        ctx = self._workflows.get(workflow_id)
        if ctx:
            for req in ctx.workflow.pending_approvals:
                if req.request_id == request_id:
                    return req

        return None


# Singleton instance
_checkpoint_manager: CheckpointManager | None = None


def get_checkpoint_manager() -> CheckpointManager:
    """Get or create the global CheckpointManager singleton."""
    global _checkpoint_manager  # noqa: PLW0603
    if _checkpoint_manager is None:
        _checkpoint_manager = CheckpointManager()
    return _checkpoint_manager
