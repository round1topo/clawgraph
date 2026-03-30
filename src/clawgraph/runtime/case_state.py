from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from clawgraph.runtime.case_signals import ActorRef, SourceRef


CaseState = Literal["OPEN", "PENDING_REVIEW", "PENDING_ACTION", "RESOLVED"]
TransitionReason = Literal[
    "CASE_OPENED",
    "APPROVAL_REQUESTED",
    "APPROVAL_APPROVED",
    "APPROVAL_REJECTED",
    "ACTION_CREATED",
    "ACTION_SUCCEEDED",
    "ACTION_FAILED",
    "MANUAL_OVERRIDE",
]


def _new_transition_id() -> str:
    return f"transition-{uuid4().hex[:8]}"


@dataclass(slots=True)
class CaseStateTransition:
    case_id: str
    from_state: CaseState
    to_state: CaseState
    reason: TransitionReason
    actor: ActorRef | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_ref: SourceRef | None = None
    id: str = field(default_factory=_new_transition_id)
