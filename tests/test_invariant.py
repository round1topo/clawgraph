from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.runtime.case_state import CaseStateTransition


def test_current_state_matches_latest_transition():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=OccupancyPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "INV-1", "room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    runtime.record_action_result(actions[0], {"success": True, "summary": "ok"})

    session_id = actions[0].session_id
    session = runtime.state.graph.get_node(session_id)
    transitions = [
        node
        for node in runtime.state.graph.nodes()
        if isinstance(node, CaseStateTransition) and node.case_id == session_id
    ]
    assert transitions
    transitions.sort(key=lambda item: item.timestamp)
    latest = transitions[-1]
    assert session.current_state == latest.to_state
