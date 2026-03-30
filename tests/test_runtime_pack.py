from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.compile.runtime_pack import RuntimePack


def test_compile_runtime_pack_serializes():
    plugin = OccupancyPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)
    pack = runtime.compile_pack()

    raw = pack.to_json()
    loaded = RuntimePack.from_json(raw)

    assert loaded.scenario == "occupancy"
    assert loaded.graph.entry == "normalize"
    assert len(loaded.graph.nodes) >= 5
    assert loaded.approval_channel == "feishu"
