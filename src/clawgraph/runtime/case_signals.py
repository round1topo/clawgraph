from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal


SourceRefKind = Literal["message", "task", "receipt", "webhook", "manual"]
ActorKind = Literal["human", "system", "agent"]
ApprovalStatus = Literal["PENDING", "APPROVED", "REJECTED"]
ActionStatus = Literal["PENDING", "COMPLETED", "FAILED"]


@dataclass(slots=True)
class SourceRef:
    kind: SourceRefKind
    id: str


@dataclass(slots=True)
class ActorRef:
    kind: ActorKind
    id: str | None = None
    label: str | None = None


@dataclass(slots=True)
class BaseCaseSignal:
    case_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    actor: ActorRef | None = None
    source_ref: SourceRef | None = None


@dataclass(slots=True)
class CaseOpened(BaseCaseSignal):
    kind: Literal["case_opened"] = "case_opened"


@dataclass(slots=True)
class ApprovalTaskCreated(BaseCaseSignal):
    kind: Literal["approval_task_created"] = "approval_task_created"
    task_id: str = ""
    status: Literal["PENDING"] = "PENDING"


@dataclass(slots=True)
class ApprovalTaskUpdated(BaseCaseSignal):
    kind: Literal["approval_task_updated"] = "approval_task_updated"
    task_id: str = ""
    status: Literal["APPROVED", "REJECTED"] = "APPROVED"


@dataclass(slots=True)
class ActionTaskCreated(BaseCaseSignal):
    kind: Literal["action_task_created"] = "action_task_created"
    task_id: str = ""
    status: Literal["PENDING"] = "PENDING"
    action_type: str | None = None


@dataclass(slots=True)
class ActionReceiptRecorded(BaseCaseSignal):
    kind: Literal["action_receipt_recorded"] = "action_receipt_recorded"
    action_id: str = ""
    status: Literal["COMPLETED", "FAILED"] = "COMPLETED"
    summary: str | None = None


CaseSignal = (
    CaseOpened
    | ApprovalTaskCreated
    | ApprovalTaskUpdated
    | ActionTaskCreated
    | ActionReceiptRecorded
)
