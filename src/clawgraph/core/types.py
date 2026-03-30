from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from clawgraph.runtime.case_state import CaseState
    from clawgraph.runtime.case_signals import ActorRef, SourceRef


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:8]}"


@dataclass(slots=True)
class BaseNode:
    id: str
    name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Gateway(BaseNode):
    pass


@dataclass(slots=True)
class Ingress(BaseNode):
    pass


@dataclass(slots=True)
class Node(BaseNode):
    pass


@dataclass(slots=True)
class Capability(BaseNode):
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Session(BaseNode):
    key: str | None = None
    # Case projection: current_state is maintained by reducer/projector only.
    current_state: "CaseState | None" = None


@dataclass(slots=True)
class Agent(BaseNode):
    role: str | None = None


@dataclass(slots=True)
class Event(BaseNode):
    type: str = ""
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source: str | None = None


@dataclass(slots=True)
class Action(BaseNode):
    type: str = ""
    params: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    capability_id: str | None = None
    node_id: str | None = None
    session_id: str | None = None
    agent_id: str | None = None
    trigger_event_id: str | None = None
    status: str = "pending"


@dataclass(slots=True)
class ApprovalTask(BaseNode):
    case_id: str = ""
    status: str = "PENDING"
    actor: "ActorRef | None" = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_ref: "SourceRef | None" = None


@dataclass(slots=True)
class ActionTask(BaseNode):
    case_id: str = ""
    status: str = "PENDING"
    action_type: str | None = None
    actor: "ActorRef | None" = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_ref: "SourceRef | None" = None


@dataclass(slots=True)
class ActionReceipt(BaseNode):
    case_id: str = ""
    action_id: str | None = None
    success: bool = True
    actor: "ActorRef | None" = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_ref: "SourceRef | None" = None
    summary: str | None = None


# Convenience constructors

def new_gateway(name: str | None = None) -> Gateway:
    return Gateway(id=_new_id("gateway"), name=name)


def new_ingress(name: str | None = None) -> Ingress:
    return Ingress(id=_new_id("ingress"), name=name)


def new_node(name: str | None = None) -> Node:
    return Node(id=_new_id("node"), name=name)


def new_capability(name: str | None = None) -> Capability:
    return Capability(id=_new_id("cap"), name=name)


def new_session(key: str | None = None) -> Session:
    return Session(id=_new_id("session"), key=key)


def new_agent(name: str | None = None) -> Agent:
    return Agent(id=_new_id("agent"), name=name)


def new_event(event_type: str, payload: dict[str, Any] | None = None, source: str | None = None) -> Event:
    return Event(id=_new_id("event"), type=event_type, payload=payload or {}, source=source)


def new_action(action_type: str, params: dict[str, Any] | None = None) -> Action:
    return Action(id=_new_id("action"), type=action_type, params=params or {})
