from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from clawgraph.core.graph import RuntimeFactGraph
from clawgraph.core.relations import Relation
from clawgraph.core.timeline import TimelineItem
from clawgraph.core.types import Action, Event, Session, new_action, new_session
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.plugins.base import AssemblyPlugin
from clawgraph.runtime.result_writer import write_action_result


@dataclass(slots=True)
class RuleResult:
    action: Action


class ClawGraphRuntime:
    def __init__(self, state: RuntimeState, plugin: AssemblyPlugin) -> None:
        self.state = state
        self.plugin = plugin

    def ingest_observation(self, observation: Observation) -> list[Action]:
        event = self._normalize(observation)
        session = self._bind_session(event, observation)
        actions = self._apply_rules(event, session)
        return actions

    def _normalize(self, observation: Observation) -> Event:
        event = self.plugin.normalize(observation)
        self.state.graph.add_node(event)
        self.state.graph.add_edge(event.id, Relation.RECEIVED_IN, observation.source)
        self.state.graph.add_edge(observation.source, Relation.REPORTS, event.id)
        return event

    def _bind_session(self, event: Event, observation: Observation) -> Session:
        session_key = self.plugin.case_session_key(event, observation)
        session = self._find_or_create_session(session_key)
        self.state.graph.add_edge(event.id, Relation.BOUND_TO_SESSION, session.id)
        agent_id = self.plugin.default_agent_id()
        if agent_id is not None:
            self.state.graph.add_edge(session.id, Relation.HANDLED_BY, agent_id)
        self.state.timeline.append(session.id, TimelineItem(kind="event", ref_id=event.id, payload=event.payload))
        return session

    def _find_or_create_session(self, session_key: str) -> Session:
        for node in self.state.graph.nodes():
            if isinstance(node, Session) and node.key == session_key:
                return node
        session = new_session(key=session_key)
        self.state.graph.add_node(session)
        return session

    def _apply_rules(self, event: Event, session: Session) -> list[Action]:
        actions: list[Action] = []
        for rule in self.plugin.rules():
            action = rule(event, self.state)
            if action is None:
                continue
            action.session_id = session.id
            action.trigger_event_id = event.id
            self._record_action(action, event, session)
            actions.append(action)
        return actions

    def _record_action(self, action: Action, event: Event, session: Session) -> None:
        self.state.graph.add_node(action)
        self.state.graph.add_edge(event.id, Relation.TRIGGERS, action.id)
        self.state.graph.add_edge(action.id, Relation.BOUND_TO_SESSION, session.id)
        if action.capability_id:
            self.state.graph.add_edge(action.id, Relation.INVOKES, action.capability_id)
        if action.node_id:
            self.state.graph.add_edge(action.id, Relation.EXECUTED_ON, action.node_id)
        self.state.timeline.append(session.id, TimelineItem(kind="action", ref_id=action.id, payload=action.params))

    def record_action_result(self, action: Action, result: dict) -> Event:
        return write_action_result(self.state, action, result)
