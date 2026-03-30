from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from clawgraph.runtime.case_signals import (
    CaseSignal,
    CaseOpened,
    ApprovalTaskCreated,
    ApprovalTaskUpdated,
    ActionTaskCreated,
    ActionReceiptRecorded,
)
from clawgraph.runtime.case_state import CaseState, CaseStateTransition, TransitionReason


@dataclass(slots=True)
class CaseSnapshot:
    case_id: str
    current_state: CaseState = "OPEN"


@dataclass(slots=True)
class StateReductionResult:
    next_state: CaseState
    transitions: list[CaseStateTransition] = field(default_factory=list)


def reduce_case_state(case: CaseSnapshot, signal: CaseSignal) -> StateReductionResult:
    current = case.current_state
    transitions: list[CaseStateTransition] = []

    if isinstance(signal, CaseOpened):
        transition = _transition(
            case_id=signal.case_id,
            from_state=current,
            to_state="OPEN",
            reason="CASE_OPENED",
            actor=signal.actor,
            source_ref=signal.source_ref,
        )
        transitions.append(transition)
        return StateReductionResult(next_state="OPEN", transitions=transitions)

    if isinstance(signal, ApprovalTaskCreated):
        if current == "OPEN":
            transition = _transition(
                case_id=signal.case_id,
                from_state=current,
                to_state="PENDING_REVIEW",
                reason="APPROVAL_REQUESTED",
                actor=signal.actor,
                source_ref=signal.source_ref,
            )
            transitions.append(transition)
            return StateReductionResult(next_state="PENDING_REVIEW", transitions=transitions)
        return StateReductionResult(next_state=current)

    if isinstance(signal, ApprovalTaskUpdated):
        if current == "PENDING_REVIEW":
            if signal.status == "APPROVED":
                transition = _transition(
                    case_id=signal.case_id,
                    from_state=current,
                    to_state="PENDING_ACTION",
                    reason="APPROVAL_APPROVED",
                    actor=signal.actor,
                    source_ref=signal.source_ref,
                )
                transitions.append(transition)
                return StateReductionResult(next_state="PENDING_ACTION", transitions=transitions)
            if signal.status == "REJECTED":
                transition = _transition(
                    case_id=signal.case_id,
                    from_state=current,
                    to_state="RESOLVED",
                    reason="APPROVAL_REJECTED",
                    actor=signal.actor,
                    source_ref=signal.source_ref,
                )
                transitions.append(transition)
                return StateReductionResult(next_state="RESOLVED", transitions=transitions)
        return StateReductionResult(next_state=current)

    if isinstance(signal, ActionTaskCreated):
        if current == "OPEN":
            transition = _transition(
                case_id=signal.case_id,
                from_state=current,
                to_state="PENDING_ACTION",
                reason="ACTION_CREATED",
                actor=signal.actor,
                source_ref=signal.source_ref,
            )
            transitions.append(transition)
            return StateReductionResult(next_state="PENDING_ACTION", transitions=transitions)
        return StateReductionResult(next_state=current)

    if isinstance(signal, ActionReceiptRecorded):
        if current == "PENDING_ACTION":
            if signal.status == "COMPLETED":
                transition = _transition(
                    case_id=signal.case_id,
                    from_state=current,
                    to_state="RESOLVED",
                    reason="ACTION_SUCCEEDED",
                    actor=signal.actor,
                    source_ref=signal.source_ref,
                )
                transitions.append(transition)
                return StateReductionResult(next_state="RESOLVED", transitions=transitions)
            if signal.status == "FAILED":
                transition = _transition(
                    case_id=signal.case_id,
                    from_state=current,
                    to_state="PENDING_ACTION",
                    reason="ACTION_FAILED",
                    actor=signal.actor,
                    source_ref=signal.source_ref,
                )
                transitions.append(transition)
                return StateReductionResult(next_state="PENDING_ACTION", transitions=transitions)
        return StateReductionResult(next_state=current)

    return StateReductionResult(next_state=current)


def _transition(
    case_id: str,
    from_state: CaseState,
    to_state: CaseState,
    reason: TransitionReason,
    actor,
    source_ref,
) -> CaseStateTransition:
    return CaseStateTransition(
        case_id=case_id,
        from_state=from_state,
        to_state=to_state,
        reason=reason,
        actor=actor,
        source_ref=source_ref,
    )
