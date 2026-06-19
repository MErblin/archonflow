"""
ArchonFlow — Oversight API Router.

FastAPI routes for the Human Oversight interface:
- Submit new workflows
- Check workflow status
- List pending approvals
- Submit approval decisions
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from src.core.models import ApprovalResponse
from src.graph.workflow import GraphContext, run_workflow
from src.oversight.checkpoints import get_checkpoint_manager
from src.oversight.schemas import (
    ApprovalListResponse,
    SubmitApprovalRequest,
    SubmitApprovalResponse,
    SubmitWorkflowRequest,
    WorkflowStatusResponse,
)

logger = logging.getLogger("archonflow.oversight.router")

router = APIRouter(prefix="/oversight", tags=["Human Oversight"])


@router.post("/workflows", response_model=WorkflowStatusResponse)
async def submit_workflow(request: SubmitWorkflowRequest) -> WorkflowStatusResponse:
    """
    Submit a new user request for multi-agent orchestration.

    The request enters the workflow graph and is processed through:
    Intake → Plan → Delegate → Execute → [Oversight] → Synthesize → Complete
    """
    logger.info("New workflow submitted — query='%s'", request.query[:80])

    # Run the workflow
    context = await run_workflow(request.query)

    # Register with checkpoint manager for Oversight tracking
    manager = get_checkpoint_manager()
    manager.register_workflow(context)

    return _context_to_status(context)


@router.get("/workflows", response_model=list[WorkflowStatusResponse])
async def list_workflows() -> list[WorkflowStatusResponse]:
    """List all registered workflows and their current status."""
    manager = get_checkpoint_manager()
    contexts = manager.get_all_workflows()
    return [_context_to_status(ctx) for ctx in contexts]


@router.get("/workflows/{workflow_id}", response_model=WorkflowStatusResponse)
async def get_workflow_status(workflow_id: str) -> WorkflowStatusResponse:
    """Get the current status of a specific workflow."""
    manager = get_checkpoint_manager()
    context = manager.get_workflow(workflow_id)
    if context is None:
        raise HTTPException(status_code=404, detail=f"Workflow {workflow_id} not found")
    return _context_to_status(context)


@router.get("/approvals", response_model=ApprovalListResponse)
async def list_pending_approvals(
    workflow_id: str | None = None,
) -> ApprovalListResponse:
    """
    List all pending Human Oversight approval requests.

    Optionally filter by workflow ID.
    """
    manager = get_checkpoint_manager()
    approvals = manager.get_pending_approvals(workflow_id)
    return ApprovalListResponse(approvals=approvals, total=len(approvals))


@router.post("/approvals", response_model=SubmitApprovalResponse)
async def submit_approval(request: SubmitApprovalRequest) -> SubmitApprovalResponse:
    """
    Submit a human decision for a pending approval request.

    Decisions:
    - approved: Allow the agent to proceed
    - rejected: Block the action and provide feedback
    - modified: Allow with modifications (include feedback)
    """
    manager = get_checkpoint_manager()

    response = ApprovalResponse(
        request_id=request.request_id,
        decision=request.decision,
        feedback=request.feedback,
    )

    result = await manager.submit_decision(response)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Approval request {request.request_id} not found",
        )

    # Find and resume the associated workflow context
    target_context = None
    for ctx in manager.get_all_workflows():
        if any(r.request_id == request.request_id for r in ctx.workflow.pending_approvals):
            target_context = ctx
            break

    if target_context:
        from src.graph.workflow import resume_workflow
        await resume_workflow(target_context)

    return SubmitApprovalResponse(
        request_id=result.request_id,
        decision=result.decision,  # type: ignore[arg-type]
        message=f"Decision '{result.decision}' recorded for request {result.request_id}",
    )


def _context_to_status(context: GraphContext) -> WorkflowStatusResponse:
    """Convert a GraphContext to a WorkflowStatusResponse."""
    return WorkflowStatusResponse(
        workflow_id=context.workflow.workflow_id,
        status=context.workflow.status,
        current_step=context.current_step,
        task_count=len(context.workflow.tasks),
        completed_tasks=len(context.workflow.get_completed_tasks()),
        pending_approvals=len([
            r for r in context.workflow.pending_approvals if r.is_pending
        ]),
        final_output=context.workflow.final_output,
    )
