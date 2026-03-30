from clawgraph.compile.builder import ClawGraphBuilder
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.types import Observation
from clawgraph.core.relations import Relation


def test_occupancy_flow_creates_actions_and_timeline():
    plugin = OccupancyPlugin()
    runtime = ClawGraphBuilder().with_gateway("gateway-1").with_plugin(plugin).compile()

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
