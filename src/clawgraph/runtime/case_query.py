from __future__ import annotations

from typing import Any

from clawgraph.core.timeline import TimelineItem
from clawgraph.core.types import Session, ApprovalTask, ActionTask, ActionReceipt
from clawgraph.runtime.case_state import CaseStateTransition
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.case_views import (
    CaseView,
    CaseListItem,
    PendingView,
    TransitionView,
    ApprovalTaskView,
    ActionTaskView,
    ActionReceiptView,
    TimelineItemView,
)


def query_case(state: RuntimeState, case_id: str) -> CaseView:
    session = state.graph.get_node(case_id)
    if not isinstance(session, Session):
        raise KeyError(f"case session not found: {case_id}")

    current_state = session.current_state or "OPEN"
    transitions = _transitions_for_case(state, case_id)
    approval_tasks = _approval_tasks_for_case(state, case_id)
    action_tasks = _action_tasks_for_case(state, case_id)
    receipts = _receipts_for_case(state, case_id)
    timeline = [_timeline_item_to_dict(item) for item in state.timeline.list(case_id)]

    transition_views = [_transition_to_view(item) for item in transitions]
    approval_views = [_approval_task_to_view(item) for item in approval_tasks]
    action_views = [_action_task_to_view(item) for item in action_tasks]
    receipt_views = [_receipt_to_view(item) for item in receipts]

    pending_summary = {
        "approval_pending": len([task for task in approval_views if task.status == "PENDING"]),
        "action_pending": len([task for task in action_views if task.status == "PENDING"]),
    }
    latest_transition = transition_views[-1] if transition_views else None
    last_receipt = receipt_views[-1] if receipt_views else None

    return CaseView(
        case_id=case_id,
        key=session.key,
        current_state=current_state,
        transitions=transition_views,
        approval_tasks=approval_views,
        action_tasks=action_views,
        receipts=receipt_views,
        timeline=timeline,
        latest_transition=latest_transition,
        pending_summary=pending_summary,
        last_receipt=last_receipt,
    )


def list_cases(state: RuntimeState, status: str | None = None) -> list[CaseListItem]:
    cases: list[CaseListItem] = []
    for node in state.graph.nodes():
        if not isinstance(node, Session):
            continue
        current_state = node.current_state or "OPEN"
        if status and current_state != status:
            continue
        cases.append(CaseListItem(case_id=node.id, key=node.key, current_state=current_state))
    return cases


def list_case_pending(state: RuntimeState, case_id: str) -> PendingView:
    approval_tasks = [
        task for task in _approval_tasks_for_case(state, case_id) if task.status == "PENDING"
    ]
    action_tasks = [
        task for task in _action_tasks_for_case(state, case_id) if task.status == "PENDING"
    ]
    return PendingView(
        case_id=case_id,
        approval_tasks=[_approval_task_to_view(item) for item in approval_tasks],
        action_tasks=[_action_task_to_view(item) for item in action_tasks],
    )


def _transitions_for_case(state: RuntimeState, case_id: str) -> list[CaseStateTransition]:
    transitions = [
        node for node in state.graph.nodes()
        if isinstance(node, CaseStateTransition) and node.case_id == case_id
    ]
    transitions.sort(key=lambda item: item.timestamp)
    return transitions


def _approval_tasks_for_case(state: RuntimeState, case_id: str) -> list[ApprovalTask]:
    tasks = [
        node for node in state.graph.nodes()
        if isinstance(node, ApprovalTask) and node.case_id == case_id
    ]
    tasks.sort(key=lambda item: item.created_at)
    return tasks


def _action_tasks_for_case(state: RuntimeState, case_id: str) -> list[ActionTask]:
    tasks = [
        node for node in state.graph.nodes()
        if isinstance(node, ActionTask) and node.case_id == case_id
    ]
    tasks.sort(key=lambda item: item.created_at)
    return tasks


def _receipts_for_case(state: RuntimeState, case_id: str) -> list[ActionReceipt]:
    receipts = [
        node for node in state.graph.nodes()
        if isinstance(node, ActionReceipt) and node.case_id == case_id
    ]
    receipts.sort(key=lambda item: item.timestamp)
    return receipts


def _transition_to_view(item: CaseStateTransition) -> TransitionView:
    return TransitionView(
        transition_id=item.id,
        from_state=item.from_state,
        to_state=item.to_state,
        reason=item.reason,
        actor=item.actor.kind if item.actor else None,
        actor_id=item.actor.id if item.actor else None,
        timestamp=item.timestamp.isoformat(),
        source_ref=item.source_ref.kind if item.source_ref else None,
        source_ref_id=item.source_ref.id if item.source_ref else None,
    )


def _approval_task_to_view(task: ApprovalTask) -> ApprovalTaskView:
    return ApprovalTaskView(
        task_id=task.id,
        case_id=task.case_id,
        status=task.status,
        actor=task.actor.kind if task.actor else None,
        actor_id=task.actor.id if task.actor else None,
        created_at=task.created_at.isoformat(),
        updated_at=task.updated_at.isoformat(),
        source_ref=task.source_ref.kind if task.source_ref else None,
        source_ref_id=task.source_ref.id if task.source_ref else None,
    )


def _action_task_to_view(task: ActionTask) -> ActionTaskView:
    return ActionTaskView(
        task_id=task.id,
        case_id=task.case_id,
        status=task.status,
        action_type=task.action_type,
        actor=task.actor.kind if task.actor else None,
        actor_id=task.actor.id if task.actor else None,
        created_at=task.created_at.isoformat(),
        updated_at=task.updated_at.isoformat(),
        source_ref=task.source_ref.kind if task.source_ref else None,
        source_ref_id=task.source_ref.id if task.source_ref else None,
    )


def _receipt_to_view(receipt: ActionReceipt) -> ActionReceiptView:
    return ActionReceiptView(
        receipt_id=receipt.id,
        case_id=receipt.case_id,
        action_id=receipt.action_id,
        success=receipt.success,
        actor=receipt.actor.kind if receipt.actor else None,
        actor_id=receipt.actor.id if receipt.actor else None,
        timestamp=receipt.timestamp.isoformat(),
        source_ref=receipt.source_ref.kind if receipt.source_ref else None,
        source_ref_id=receipt.source_ref.id if receipt.source_ref else None,
        summary=receipt.summary,
    )


def _timeline_item_to_dict(item: TimelineItem) -> TimelineItemView:
    return TimelineItemView(kind=item.kind, ref_id=item.ref_id, payload=item.payload)
