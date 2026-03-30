from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from clawgraph.runtime.case_state import CaseState


@dataclass(slots=True)
class CaseListItem:
    case_id: str
    key: str | None
    current_state: CaseState


@dataclass(slots=True)
class TransitionView:
    transition_id: str
    from_state: CaseState
    to_state: CaseState
    reason: str
    actor: str | None
    actor_id: str | None
    timestamp: str
    source_ref: str | None
    source_ref_id: str | None


@dataclass(slots=True)
class ApprovalTaskView:
    task_id: str
    case_id: str
    status: Literal["PENDING", "APPROVED", "REJECTED"]
    actor: str | None
    actor_id: str | None
    created_at: str
    updated_at: str
    source_ref: str | None
    source_ref_id: str | None


@dataclass(slots=True)
class ActionTaskView:
    task_id: str
    case_id: str
    status: Literal["PENDING", "COMPLETED", "FAILED"]
    action_type: str | None
    actor: str | None
    actor_id: str | None
    created_at: str
    updated_at: str
    source_ref: str | None
    source_ref_id: str | None


@dataclass(slots=True)
class ActionReceiptView:
    receipt_id: str
    case_id: str
    action_id: str | None
    success: bool
    actor: str | None
    actor_id: str | None
    timestamp: str
    source_ref: str | None
    source_ref_id: str | None
    summary: str | None


@dataclass(slots=True)
class TimelineItemView:
    kind: str
    ref_id: str
    payload: dict


@dataclass(slots=True)
class CaseView:
    case_id: str
    key: str | None
    current_state: CaseState
    transitions: list[TransitionView]
    approval_tasks: list[ApprovalTaskView]
    action_tasks: list[ActionTaskView]
    receipts: list[ActionReceiptView]
    timeline: list[TimelineItemView]
    latest_transition: TransitionView | None = None
    pending_summary: dict | None = None
    last_receipt: ActionReceiptView | None = None


@dataclass(slots=True)
class PendingView:
    case_id: str
    approval_tasks: list[ApprovalTaskView]
    action_tasks: list[ActionTaskView]
