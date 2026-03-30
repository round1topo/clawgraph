from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timezone

from clawgraph.core.relations import Relation
from clawgraph.core.types import Ingress, Node, Capability, Agent, Event, Action, new_action, new_session
from clawgraph.plugins.base import AssemblyPlugin, Rule
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation


class FacilityOpsPlugin(AssemblyPlugin):
    def __init__(self, approvers: list[str] | None = None) -> None:
        self._ingress = Ingress(id="ingress-facility", name="facility-ingress")
        self._nodes = {
            "sensor": Node(id="node-sensor", name="sensor-node"),
            "ops": Node(id="node-ops", name="ops-node"),
            "desktop": Node(id="node-desktop", name="desktop-node"),
            "mobile": Node(id="node-mobile", name="mobile-node"),
        }
        self._caps = {
            "snapshot": Capability(id="cap-snapshot", name="snapshot"),
            "ticket": Capability(id="cap-ticket", name="ticket"),
            "desktop_notify": Capability(id="cap-desktop-notify", name="desktop-notify"),
            "mobile_push": Capability(id="cap-mobile-push", name="mobile-push"),
        }
        self._agents = {
            "sensor": Agent(id="agent-sensor", name="facility-sensor", role="sensor"),
            "ops": Agent(id="agent-ops", name="facility-ops", role="orchestrator"),
            "approver": Agent(id="agent-approver", name="facility-approver", role="approver"),
        }
        self._approvers = approvers or []

    def define_ingresses(self) -> Iterable[Ingress]:
        return [self._ingress]

    def define_nodes(self) -> Iterable[Node]:
        return list(self._nodes.values())

    def define_capabilities(self) -> Iterable[Capability]:
        return list(self._caps.values())

    def define_agents(self) -> Iterable[Agent]:
        return list(self._agents.values())

    def node_capabilities(self, node_id: str) -> Iterable[str]:
        if node_id == self._nodes["sensor"].id:
            return [self._caps["snapshot"].id]
        if node_id == self._nodes["ops"].id:
            return [self._caps["ticket"].id]
        if node_id == self._nodes["desktop"].id:
            return [self._caps["desktop_notify"].id]
        if node_id == self._nodes["mobile"].id:
            return [self._caps["mobile_push"].id]
        return []

    def session_policy(self, event: Event, observation: Observation) -> str:
        return self.case_session_key(event, observation)

    def case_session_key(self, event: Event, observation: Observation) -> str:
        payload = observation.payload or {}
        case_id = payload.get("case_id")
        if isinstance(case_id, str) and case_id.strip():
            value = case_id.strip()
            return value if value.startswith("case:") else f"case:{value}"
        room = payload.get("room") or "unknown"
        return f"incident:{room}"

    def normalize(self, observation: Observation) -> Event:
        command = observation.payload.get("command") or "incident"
        room = observation.payload.get("room") or "unknown"
        severity = (observation.payload.get("severity") or "low").lower()
        event_type = {
            "incident": "incident_reported",
            "clear": "incident_cleared",
            "status": "status_requested",
        }.get(command, "incident_reported")
        payload = {
            **observation.payload,
            "room": room,
            "severity": severity,
        }
        return Event(
            id=f"event-{room}-{int(datetime.now(timezone.utc).timestamp())}",
            type=event_type,
            payload=payload,
            source=observation.source,
        )

    def rules(self) -> Iterable[Rule]:
        def snapshot_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type not in {"incident_reported", "status_requested"}:
                return None
            channel = event.payload.get("channel") or "feishu"
            target = event.payload.get("chat_id") or event.payload.get("approval_target")
            action = new_action("snapshot", params={
                "channel": channel,
                "target": target,
                "message": f"[camera] snapshot requested for room {event.payload.get('room')}",
                "room": event.payload.get("room"),
            })
            action.capability_id = self._caps["snapshot"].id
            action.node_id = self._nodes["sensor"].id
            action.agent_id = self._agents["sensor"].id
            return action

        def ticket_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type != "incident_reported":
                return None
            channel = event.payload.get("channel") or "feishu"
            target = event.payload.get("chat_id") or event.payload.get("approval_target")
            action = new_action("ticket", params={
                "channel": channel,
                "target": target,
                "message": f"[ticket] create incident for room {event.payload.get('room')} (severity={event.payload.get('severity')})",
                "room": event.payload.get("room"),
                "severity": event.payload.get("severity"),
            })
            action.capability_id = self._caps["ticket"].id
            action.node_id = self._nodes["ops"].id
            action.agent_id = self._agents["ops"].id
            return action

        def desktop_notify_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type != "incident_reported":
                return None
            channel = event.payload.get("channel") or "feishu"
            target = event.payload.get("chat_id") or event.payload.get("approval_target")
            action = new_action("desktop_notify", params={
                "channel": channel,
                "target": target,
                "message": f"[desktop] incident in room {event.payload.get('room')} (severity={event.payload.get('severity')})",
                "room": event.payload.get("room"),
                "severity": event.payload.get("severity"),
            })
            action.capability_id = self._caps["desktop_notify"].id
            action.node_id = self._nodes["desktop"].id
            action.agent_id = self._agents["ops"].id
            return action

        def mobile_push_rule(event: Event, state: RuntimeState) -> Action | None:
            if event.type != "incident_reported":
                return None
            channel = event.payload.get("channel") or "feishu"
            target = event.payload.get("chat_id") or event.payload.get("approval_target")
            action = new_action("mobile_push", params={
                "channel": channel,
                "target": target,
                "message": f"[mobile] incident in room {event.payload.get('room')} (severity={event.payload.get('severity')})",
                "room": event.payload.get("room"),
                "severity": event.payload.get("severity"),
            })
            action.capability_id = self._caps["mobile_push"].id
            action.node_id = self._nodes["mobile"].id
            action.agent_id = self._agents["ops"].id
            return action

        return [snapshot_rule, ticket_rule, desktop_notify_rule, mobile_push_rule]

    def default_agent_id(self) -> str | None:
        return self._agents["ops"].id

    def scenario_name(self) -> str:
        return "facility_ops"

    def ingress_bindings(self) -> list[dict[str, str]]:
        return [{"id": self._ingress.id, "source": "openclaw:ingress:facility"}]

    def capability_bindings(self) -> list[dict[str, str]]:
        return [
            {"id": self._caps["snapshot"].id, "tool": "message.send"},
            {"id": self._caps["ticket"].id, "tool": "message.send"},
            {"id": self._caps["desktop_notify"].id, "tool": "message.send"},
            {"id": self._caps["mobile_push"].id, "tool": "message.send"},
        ]

    def agent_bindings(self) -> list[dict[str, str]]:
        return [
            {"id": self._agents["sensor"].id, "role": self._agents["sensor"].role or "sensor", "openclaw_agent": "facility-sensor"},
            {"id": self._agents["ops"].id, "role": self._agents["ops"].role or "orchestrator", "openclaw_agent": "facility-ops"},
            {"id": self._agents["approver"].id, "role": self._agents["approver"].role or "approver", "openclaw_agent": "facility-approver"},
        ]

    def approval_channel(self) -> str | None:
        return "feishu"

    def requires_approval(self, event: Event, state: RuntimeState) -> bool:
        if event.type != "incident_reported":
            return False
        severity = (event.payload.get("severity") or "low").lower()
        return severity in {"high", "critical"}

    def approval_payload(self, event: Event, state: RuntimeState) -> dict:
        return {
            "room": event.payload.get("room"),
            "severity": event.payload.get("severity"),
            "requested_by": event.payload.get("sender_id"),
            "event_id": event.id,
        }

    def approvers(self) -> list[str]:
        return list(self._approvers)

    def can_approve(self, sender_id: str | None) -> bool:
        return super().can_approve(sender_id)

    def record_incident_session(self, state: RuntimeState, event: Event) -> None:
        room = event.payload.get("room") or "unknown"
        incident_key = f"incident:{room}:{event.id}"
        session = new_session(key=incident_key)
        state.graph.add_node(session)
        state.graph.add_edge(event.id, Relation.BOUND_TO_SESSION, session.id)
