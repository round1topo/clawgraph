from __future__ import annotations

from clawgraph.core.relations import Relation
from clawgraph.core.timeline import TimelineItem
from clawgraph.core.types import Session, ApprovalTask, ActionTask, ActionReceipt
from clawgraph.runtime.case_reducer import StateReductionResult
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.case_signals import (
    CaseSignal,
    ApprovalTaskCreated,
    ApprovalTaskUpdated,
    ActionTaskCreated,
    ActionReceiptRecorded,
)


def project_case_reduction(
    state: RuntimeState,
    session: Session,
    reduction: StateReductionResult,
) -> None:
    for transition in reduction.transitions:
        state.graph.add_node(transition)
        state.graph.add_edge(transition.id, Relation.BOUND_TO_SESSION, session.id)
        state.timeline.append(
            session.id,
            TimelineItem(
                kind="state_transition",
                ref_id=transition.id,
                payload={
                    "from_state": transition.from_state,
                    "to_state": transition.to_state,
                    "reason": transition.reason,
                    "actor": transition.actor.kind if transition.actor else None,
                    "actor_id": transition.actor.id if transition.actor else None,
                    "source_ref": transition.source_ref.kind if transition.source_ref else None,
                    "source_ref_id": transition.source_ref.id if transition.source_ref else None,
                },
            ),
        )
    session.current_state = reduction.next_state


def project_case_signal(
    state: RuntimeState,
    session: Session,
    signal: CaseSignal,
) -> None:
    if isinstance(signal, ApprovalTaskCreated):
        task = ApprovalTask(
            id=signal.task_id,
            case_id=session.id,
            status=signal.status,
            actor=signal.actor,
            created_at=signal.timestamp,
            updated_at=signal.timestamp,
            source_ref=signal.source_ref,
        )
        state.graph.add_node(task)
        state.graph.add_edge(task.id, Relation.BOUND_TO_SESSION, session.id)
        state.timeline.append(
            session.id,
            TimelineItem(
                kind="approval_task",
                ref_id=task.id,
                payload={"status": task.status, "actor": task.actor.kind if task.actor else None},
            ),
        )
        return

    if isinstance(signal, ApprovalTaskUpdated):
        existing = state.graph.get_node(signal.task_id)
        if isinstance(existing, ApprovalTask):
            existing.status = signal.status
            existing.actor = signal.actor
            existing.updated_at = signal.timestamp
            existing.source_ref = signal.source_ref
            task = existing
        else:
            task = ApprovalTask(
                id=signal.task_id,
                case_id=session.id,
                status=signal.status,
                actor=signal.actor,
                created_at=signal.timestamp,
                updated_at=signal.timestamp,
                source_ref=signal.source_ref,
            )
            state.graph.add_node(task)
            state.graph.add_edge(task.id, Relation.BOUND_TO_SESSION, session.id)
        state.timeline.append(
            session.id,
            TimelineItem(
                kind="approval_task",
                ref_id=task.id,
                payload={"status": task.status, "actor": task.actor.kind if task.actor else None},
            ),
        )
        return

    if isinstance(signal, ActionTaskCreated):
        task = ActionTask(
            id=signal.task_id,
            case_id=session.id,
            status=signal.status,
            action_type=signal.action_type,
            actor=signal.actor,
            created_at=signal.timestamp,
            updated_at=signal.timestamp,
            source_ref=signal.source_ref,
        )
        state.graph.add_node(task)
        state.graph.add_edge(task.id, Relation.BOUND_TO_SESSION, session.id)
        state.timeline.append(
            session.id,
            TimelineItem(
                kind="action_task",
                ref_id=task.id,
                payload={"status": task.status, "action_type": task.action_type},
            ),
        )
        return

    if isinstance(signal, ActionReceiptRecorded):
        receipt_id = signal.source_ref.id if signal.source_ref else signal.action_id
        receipt = ActionReceipt(
            id=receipt_id,
            case_id=session.id,
            action_id=signal.action_id,
            success=signal.status == "COMPLETED",
            actor=signal.actor,
            timestamp=signal.timestamp,
            source_ref=signal.source_ref,
            summary=signal.summary,
        )
        state.graph.add_node(receipt)
        state.graph.add_edge(receipt.id, Relation.BOUND_TO_SESSION, session.id)
        if signal.action_id:
            state.graph.add_edge(signal.action_id, Relation.REPORTS, receipt.id)
        state.timeline.append(
            session.id,
            TimelineItem(
                kind="action_receipt",
                ref_id=receipt.id,
                payload={"status": signal.status, "summary": signal.summary},
            ),
        )
        task_node = state.graph.get_node(signal.action_id)
        if isinstance(task_node, ActionTask):
            task_node.status = "COMPLETED" if signal.status == "COMPLETED" else "FAILED"
            task_node.updated_at = signal.timestamp
            task_node.actor = signal.actor
            task_node.source_ref = signal.source_ref
        return
