from __future__ import annotations

from clawgraph.core.relations import Relation
from clawgraph.core.timeline import TimelineItem
from clawgraph.core.types import Action, Event, new_event
from clawgraph.runtime.state import RuntimeState


def write_action_result(state: RuntimeState, action: Action, result: dict) -> Event:
    action.status = "done"
    result_event = new_event("action_result", payload=result, source=action.node_id)
    state.graph.add_node(result_event)
    state.graph.add_edge(action.id, Relation.REPORTS, result_event.id)
    if action.node_id:
        state.graph.add_edge(action.node_id, Relation.REPORTS, result_event.id)
    if action.session_id:
        state.graph.add_edge(result_event.id, Relation.BOUND_TO_SESSION, action.session_id)
        state.timeline.append(
            action.session_id,
            TimelineItem(kind="result", ref_id=result_event.id, payload=result),
        )
    return result_event
