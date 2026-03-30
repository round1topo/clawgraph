from __future__ import annotations

from collections.abc import Iterable

from clawgraph.core.types import Ingress, Node, Capability, Agent, new_event, new_action
from clawgraph.runtime.types import Observation
from clawgraph.runtime.state import RuntimeState
from clawgraph.core.types import Event, Action
from clawgraph.plugins.base import AssemblyPlugin, Rule


class OccupancyPlugin(AssemblyPlugin):
    def __init__(self) -> None:
        self._ingress = Ingress(id="ingress-1", name="occupancy-ingress")
        self._node = Node(id="node-1", name="occupancy-node")
        self._cap_recheck = Capability(id="cap-recheck", name="recheck")
        self._cap_notify = Capability(id="cap-notify", name="notify")
        self._agent = Agent(id="agent-1", name="occupancy-agent", role="router")

    def define_ingresses(self) -> Iterable[Ingress]:
        return [self._ingress]

    def define_nodes(self) -> Iterable[Node]:
        return [self._node]

    def define_capabilities(self) -> Iterable[Capability]:
        return [self._cap_recheck, self._cap_notify]

    def define_agents(self) -> Iterable[Agent]:
        return [self._agent]

    def node_capabilities(self, node_id: str) -> Iterable[str]:
        if node_id == self._node.id:
            return [self._cap_recheck.id, self._cap_notify.id]
        return []

    def session_policy(self, event: Event, observation: Observation) -> str:
        return self.case_session_key(event, observation)

    def case_session_key(self, event: Event, observation: Observation) -> str:
        payload = observation.payload or {}
        case_id = payload.get("case_id")
        if isinstance(case_id, str) and case_id.strip():
            value = case_id.strip()
            return value if value.startswith("case:") else f"case:{value}"
        room = payload.get("room", "unknown")
        return f"occupancy:{room}"

    def normalize(self, observation: Observation) -> Event:
        occupied = bool(observation.payload.get("occupied", False))
        event_type = "occupancy_detected" if occupied else "occupancy_cleared"
        return new_event(event_type, payload=observation.payload, source=observation.source)

    def rules(self) -> Iterable[Rule]:
        def recheck_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type != "occupancy_detected":
                return None
            action = new_action("recheck", params={"room": event.payload.get("room")})
            action.capability_id = self._cap_recheck.id
            action.node_id = self._node.id
            return action

        def notify_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type != "occupancy_detected":
                return None
            action = new_action("notify", params={"room": event.payload.get("room")})
            action.capability_id = self._cap_notify.id
            action.node_id = self._node.id
            return action

        return [recheck_rule, notify_rule]

    def default_agent_id(self) -> str | None:
        return self._agent.id

    def scenario_name(self) -> str:
        return "occupancy"

    def ingress_bindings(self) -> list[dict[str, str]]:
        return [{"id": self._ingress.id, "source": "openclaw:ingress:occupancy"}]

    def capability_bindings(self) -> list[dict[str, str]]:
        return [
            {"id": self._cap_recheck.id, "tool": "recheck"},
            {"id": self._cap_notify.id, "tool": "notify"},
        ]

    def agent_bindings(self) -> list[dict[str, str]]:
        return [
            {"id": self._agent.id, "role": self._agent.role or "router", "openclaw_agent": "soul-occupancy"}
        ]

    def approval_channel(self) -> str | None:
        return "feishu"
