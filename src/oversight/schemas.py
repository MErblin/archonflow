"""
ArchonFlow — Oversight Schemas.

Request/response models for the Human Oversight API endpoints.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.core.models import ApprovalDecision, ApprovalRequest, TaskStatus


class SubmitWorkflowRequest(BaseModel):
    """Request to submit a new workflow for orchestration."""

    query: str = Field(..., description="User's natural language request", min_length=1)
    user_id: str = Field(default="default", description="User identifier")
    session_id: str | None = Field(default=None, description="Session identifier")


class WorkflowStatusResponse(BaseModel):
    """Response with the current status of a workflow."""

    workflow_id: str
    status: TaskStatus
    current_step: str
    task_count: int
    completed_tasks: int
    pending_approvals: int
    final_output: str | None = None


class ApprovalListResponse(BaseModel):
    """Response with all pending approval requests."""

    approvals: list[ApprovalRequest]
    total: int


class SubmitApprovalRequest(BaseModel):
    """Request to submit a human decision on an approval request."""

    request_id: str = Field(..., description="Approval request ID")
    decision: ApprovalDecision = Field(..., description="Human decision")
    feedback: str | None = Field(default=None, description="Optional feedback")


class SubmitApprovalResponse(BaseModel):
    """Response after submitting an approval decision."""

    request_id: str
    decision: ApprovalDecision
    message: str
