from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState


def main() -> None:
    plugin = OccupancyPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)
    pack = runtime.compile_pack()
    print(pack.to_json())


if __name__ == "__main__":
    main()
