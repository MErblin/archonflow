"""
ArchonFlow — Workflow Orchestration Graph.

Defines the state machine for the multi-agent workflow using
pydantic-graph. The graph models the lifecycle of a user request
from intake through agent delegation, Oversight checkpoints, and
final synthesis.

Nodes:
    IntakeNode     → Receives and validates the user request
    PlanNode       → Supervisor decomposes the request into sub-tasks
    DelegateNode   → Delegates sub-tasks to specialist agents
    ExecuteNode    → Specialist agents execute their tasks
    OversightNode  → Pauses for human approval
    SynthesizeNode → Combines results into a final output
    CompleteNode   → Terminal node — workflow is done

Edges follow the pattern:
    Intake → Plan → Delegate → Execute → [Oversight?] → Synthesize → Complete
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Union

from pydantic import BaseModel

from src.core.models import (
    AgentRole,
    TaskStatus,
    WorkflowState,
)

logger = logging.getLogger("archonflow.graph")


# =============================================================================
# Graph State — shared across all nodes
# =============================================================================


class GraphContext(BaseModel):
    """
    Shared context that flows through the workflow graph.

    Contains the WorkflowState plus orchestration-specific metadata.
    """

    workflow: WorkflowState
    current_step: str = "intake"
    iteration: int = 0
    max_iterations: int = 10  # Safety limit to prevent infinite loops


# =============================================================================
# Node Results — Each node returns one of these to determine the next edge
# =============================================================================


@dataclass
class IntakeResult:
    """Result of the Intake node — user request validated."""

    context: GraphContext


@dataclass
class PlanResult:
    """Result of the Plan node — tasks decomposed."""

    context: GraphContext
    task_count: int


@dataclass
class DelegateResult:
    """Result of the Delegate node — tasks assigned to agents."""

    context: GraphContext


@dataclass
class ExecuteResult:
    """Result of the Execute node — agents have run."""

    context: GraphContext
    needs_approval: bool = False


@dataclass
class OversightResult:
    """Result of the Oversight node — human has made a decision."""

    context: GraphContext
    approved: bool = True
    feedback: str | None = None


@dataclass
class SynthesizeResult:
    """Result of the Synthesize node — final output generated."""

    context: GraphContext
    final_output: str = ""


@dataclass
class CompleteResult:
    """Terminal result — workflow is done."""

    context: GraphContext
    final_output: str = ""


# Edge type — union of all possible transitions
Edge = Union[
    IntakeResult,
    PlanResult,
    DelegateResult,
    ExecuteResult,
    OversightResult,
    SynthesizeResult,
    CompleteResult,
]


# =============================================================================
# Node Functions — implement the logic for each step
# =============================================================================


async def intake_node(context: GraphContext) -> PlanResult:
    """
    INTAKE → PLAN

    Validates the user request and initializes the workflow.
    This is the entry point of the graph.
    """
    logger.info(
        "📥 Intake — workflow=%s query='%s'",
        context.workflow.workflow_id,
        context.workflow.user_query[:50],
    )
    context.current_step = "plan"
    context.workflow.status = TaskStatus.IN_PROGRESS
    return PlanResult(context=context, task_count=0)


async def plan_node(context: GraphContext) -> DelegateResult:
    """
    PLAN → DELEGATE

    The Supervisor agent decomposes the user request into sub-tasks.
    In a full implementation, this runs the Supervisor agent and
    extracts decomposed tasks from its output.
    """
    logger.info(
        "🗺️ Plan — decomposing request into sub-tasks (iteration=%d)",
        context.iteration,
    )
    
    # Simulate decomposition for testing/local run
    if not context.workflow.tasks:
        from src.core.models import Task, AgentRole, TaskPriority, ApprovalRequest
        
        # Create a mock research task that requires human approval
        task1 = Task(
            title="Scan network ports",
            description="Identify open ports and running services on target network segment 192.168.1.0/24.",
            assigned_to=AgentRole.RESEARCHER,
            priority=TaskPriority.HIGH,
            requires_approval=True
        )
        
        # Create a mock analyst task
        task2 = Task(
            title="Analyze security logs",
            description="Review logs for suspicious connection patterns.",
            assigned_to=AgentRole.ANALYST,
            priority=TaskPriority.MEDIUM,
            requires_approval=False
        )
        
        context.workflow.add_task(task1)
        context.workflow.add_task(task2)
        
        # Add a pending approval request for the sensitive operation
        approval = ApprovalRequest(
            task_id=task1.task_id,
            agent_id="supervisor-agent",
            checkpoint_name="Network Scan Authorization",
            summary="Authorize researcher agent to run port scan tool against 192.168.1.0/24.",
            details={"safety_impact": "Medium", "port_range": "1-1024"}
        )
        context.workflow.add_approval_request(approval)
        logger.info("➕ Created mock tasks and Oversight approval request for local simulation")
        
    context.current_step = "delegate"
    context.iteration += 1
    return DelegateResult(context=context)


async def delegate_node(context: GraphContext) -> ExecuteResult:
    """
    DELEGATE → EXECUTE

    Assigns pending tasks to specialist agents via A2A delegation.
    """
    pending = context.workflow.get_pending_tasks()
    logger.info(
        "📋 Delegate — assigning %d pending tasks to specialist agents",
        len(pending),
    )

    for task in pending:
        task.mark_in_progress()

    context.current_step = "execute"

    # Check if any task requires approval
    needs_approval = any(t.requires_approval for t in pending)
    return ExecuteResult(context=context, needs_approval=needs_approval)


async def execute_node(context: GraphContext) -> OversightResult | SynthesizeResult:
    """
    EXECUTE → OVERSIGHT (if approval needed) or SYNTHESIZE (if all done)

    Specialist agents execute their assigned tasks.
    If any task requires human approval, routes to Oversight node.
    """
    logger.info("⚡ Execute — running specialist agents")

    # Simulate completion of standard tasks that do not require approval
    for task in context.workflow.tasks:
        if not task.requires_approval and task.status == TaskStatus.IN_PROGRESS:
            if task.assigned_to == AgentRole.ANALYST:
                task.mark_completed({"result": "Analyst Agent completed logs review. Identified no external connections but flagged multiple SSH login attempts."})
            elif task.assigned_to == AgentRole.WRITER:
                task.mark_completed({"result": "Writer Agent compiled documentation report."})
            else:
                task.mark_completed({"result": f"Completed standard simulation task for {task.assigned_to} agent."})

    # Check if we have pending approvals
    has_pending_approvals = any(
        req.is_pending for req in context.workflow.pending_approvals
    )

    if has_pending_approvals:
        context.current_step = "oversight"
        return OversightResult(context=context, approved=False)

    # All tasks completed — move to synthesis
    context.current_step = "synthesize"
    return SynthesizeResult(context=context)


async def oversight_node(context: GraphContext) -> ExecuteResult | SynthesizeResult:
    """
    OVERSIGHT → EXECUTE (re-run with feedback) or SYNTHESIZE (if approved)

    Pauses the workflow and waits for human decision.
    In the API layer, this surfaces approval requests to the dashboard.
    """
    logger.info(
        "⏸️ Oversight — %d approval(s) pending",
        len([r for r in context.workflow.pending_approvals if r.is_pending]),
    )

    # Check if all approvals are resolved
    all_resolved = all(
        not req.is_pending for req in context.workflow.pending_approvals
    )

    if all_resolved:
        # Check if any were rejected
        rejected = [
            req for req in context.workflow.pending_approvals
            if req.decision and req.decision.value == "rejected"
        ]
        if rejected:
            logger.info("❌ Oversight — %d approval(s) rejected, returning to execute", len(rejected))
            context.current_step = "execute"
            return ExecuteResult(context=context, needs_approval=False)

        context.current_step = "synthesize"
        return SynthesizeResult(context=context)

    # Still waiting — return to Oversight (in practice, the API polls this)
    return OversightResult(context=context, approved=False)


async def synthesize_node(context: GraphContext) -> CompleteResult:
    """
    SYNTHESIZE → COMPLETE

    Combines all task results into a final, coherent output.
    The Writer agent is typically invoked here for polished output.
    """
    completed_tasks = context.workflow.get_completed_tasks()
    logger.info(
        "🔄 Synthesize — combining results from %d completed tasks",
        len(completed_tasks),
    )

    # Collect all outputs
    outputs = []
    for task in completed_tasks:
        if task.output_data:
            outputs.append(f"## {task.title}\n{task.output_data.get('result', '')}")

    final_output = "\n\n".join(outputs) if outputs else "No results generated."
    context.workflow.final_output = final_output
    context.workflow.status = TaskStatus.COMPLETED
    context.current_step = "complete"

    return CompleteResult(context=context, final_output=final_output)


# =============================================================================
# Workflow Runner — executes the graph step by step
# =============================================================================


async def run_workflow(user_query: str) -> GraphContext:
    """
    Execute the full orchestration workflow for a user query.

    This is the main entry point for running the graph. It steps
    through the nodes sequentially, routing based on each node's
    return type.

    Args:
        user_query: The user's natural language request.

    Returns:
        Final GraphContext with workflow results.
    """
    workflow = WorkflowState(user_query=user_query)
    context = GraphContext(workflow=workflow)

    logger.info(
        "🚀 Workflow started — id=%s query='%s'",
        workflow.workflow_id,
        user_query[:80],
    )

    # Step through the graph
    # Intake → Plan
    plan_result = await intake_node(context)
    context = plan_result.context

    # Plan → Delegate
    delegate_result = await plan_node(context)
    context = delegate_result.context

    # Delegate → Execute
    execute_result = await delegate_node(context)
    context = execute_result.context

    # Execute → Oversight or Synthesize
    result = await execute_node(context)
    context = result.context

    # If Oversight, wait (in practice, the API handles async approval)
    if isinstance(result, OversightResult):
        logger.info("⏸️ Workflow paused at Oversight checkpoint")
        return context

    # Synthesize → Complete
    if isinstance(result, SynthesizeResult):
        complete_result = await synthesize_node(context)
        context = complete_result.context

    logger.info(
        "✅ Workflow completed — id=%s status=%s",
        workflow.workflow_id,
        context.workflow.status,
    )
    return context


async def resume_workflow(context: GraphContext) -> GraphContext:
    """
    Resume execution of an existing workflow context from its current step.
    
    If the workflow is currently paused at an Oversight node, checks if the
    approval requests have been resolved, and transitions appropriately.
    """
    logger.info(
        "🚀 Resuming workflow — id=%s step=%s",
        context.workflow.workflow_id,
        context.current_step,
    )
    
    if context.current_step == "oversight":
        result = await oversight_node(context)
        context = result.context
        
        # If it returned ExecuteResult (due to rejection), handle the rejection output
        if isinstance(result, ExecuteResult):
            # Mark the awaiting tasks as failed or rejected
            for task in context.workflow.tasks:
                if task.status == TaskStatus.AWAITING_APPROVAL:
                    task.mark_failed(f"Rejected by human: {context.workflow.pending_approvals[-1].feedback}")
            context.workflow.status = TaskStatus.FAILED
            context.workflow.final_output = f"Workflow halted: rejected by human.\nFeedback: {context.workflow.pending_approvals[-1].feedback}"
            logger.info("❌ Workflow resumed and failed due to human rejection")
            return context
            
        # If SynthesizeResult (approved), proceed to synthesize and complete
        if isinstance(result, SynthesizeResult):
            # Mark approved tasks as completed
            for task in context.workflow.tasks:
                if task.status == TaskStatus.AWAITING_APPROVAL:
                    task.mark_completed({"result": "Executed network scan tool. Found 3 open ports: 80 (HTTP), 443 (HTTPS), 8080 (Alternative Web)."})
            
            # Synthesize → Complete
            complete_result = await synthesize_node(context)
            context = complete_result.context
            
    logger.info(
        "✅ Workflow completed after resume — id=%s status=%s",
        context.workflow.workflow_id,
        context.workflow.status,
    )
    return context
