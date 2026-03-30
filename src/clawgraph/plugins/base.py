from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Callable

from clawgraph.core.types import Ingress, Node, Capability, Agent, Event, Action
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation

Rule = Callable[[Event, RuntimeState], Action | None]


class AssemblyPlugin(ABC):
    @abstractmethod
    def define_ingresses(self) -> Iterable[Ingress]:
        raise NotImplementedError

    @abstractmethod
    def define_nodes(self) -> Iterable[Node]:
        raise NotImplementedError

    @abstractmethod
    def define_capabilities(self) -> Iterable[Capability]:
        raise NotImplementedError

    @abstractmethod
    def define_agents(self) -> Iterable[Agent]:
        raise NotImplementedError

    @abstractmethod
    def node_capabilities(self, node_id: str) -> Iterable[str]:
        raise NotImplementedError

    @abstractmethod
    def session_policy(self, event: Event, observation: Observation) -> str:
        raise NotImplementedError

    def case_session_key(self, event: Event, observation: Observation) -> str:
        payload = observation.payload or {}
        for key in ("case_id", "case_key", "incident_id", "ticket_id", "request_id"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                value = value.strip()
                return value if value.startswith("case:") else f"case:{value}"
        return self.session_policy(event, observation)

    @abstractmethod
    def normalize(self, observation: Observation) -> Event:
        raise NotImplementedError

    @abstractmethod
    def rules(self) -> Iterable[Rule]:
        raise NotImplementedError

    def default_agent_id(self) -> str | None:
        return None

    def requires_approval(self, event: Event, state: RuntimeState) -> bool:
        return False

    def approval_payload(self, event: Event, state: RuntimeState) -> dict:
        return {"event_type": event.type, "event_id": event.id}

    def approval_channel(self) -> str | None:
        return None

    def approvers(self) -> list[str]:
        return []

    def can_approve(self, sender_id: str | None) -> bool:
        approvers = self.approvers()
        if not approvers:
            return True
        if sender_id is None:
            return False
        return sender_id in approvers

    def scenario_name(self) -> str:
        return "default"

    def ingress_bindings(self) -> list[dict[str, str]]:
        return [{"id": ingress.id, "source": ingress.id} for ingress in self.define_ingresses()]

    def capability_bindings(self) -> list[dict[str, str]]:
        return [{"id": capability.id, "tool": capability.name or capability.id} for capability in self.define_capabilities()]

    def agent_bindings(self) -> list[dict[str, str]]:
        return [{"id": agent.id, "role": agent.role or "agent"} for agent in self.define_agents()]
