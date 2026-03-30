from clawgraph.compile.builder import ClawGraphBuilder
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.types import Observation


def main() -> None:
    plugin = OccupancyPlugin()
    runtime = ClawGraphBuilder().with_gateway("gateway-1").with_plugin(plugin).compile()

    observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    print([action.type for action in actions])


if __name__ == "__main__":
    main()
