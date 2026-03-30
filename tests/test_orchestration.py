from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.core.relations import Relation


def test_orchestrated_runtime_runs_flow():
    plugin = OccupancyPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)

    assert len(actions) == 2
    timeline = runtime.state.timeline.list(actions[0].session_id)
    kinds = [item.kind for item in timeline]
    assert "event" in kinds
    assert "action" in kinds
    assert kinds.index("event") < kinds.index("action")

    edges = runtime.state.graph.edges(Relation.TRIGGERS)
    assert len(edges) == 2


def test_case_key_merges_sessions():
    plugin = OccupancyPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation_a = Observation(source="ingress-1", payload={"case_id": "INC-100", "room": "301", "occupied": True})
    observation_b = Observation(source="ingress-1", payload={"case_id": "INC-100", "room": "999", "occupied": True})

    actions_a = runtime.ingest_observation(observation_a)
    actions_b = runtime.ingest_observation(observation_b)

    assert actions_a[0].session_id == actions_b[0].session_id
