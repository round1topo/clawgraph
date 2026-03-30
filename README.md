# ClawGraph MVP (Occupancy + Facility Ops)

ClawGraph is a runtime fact graph + assembly plugin MVP. It projects runtime objects into a minimal graph and runs a closed loop from event to action using a profile/assembly plugin.

## Runtime Fact Graph (V0.1)

**Objects**
- `Gateway`, `Ingress`, `Node`, `Capability`, `Session`, `Event`, `Action`, `Agent`

**Relations**
- `HAS_INGRESS`, `HAS_NODE`, `EXPOSES`, `RECEIVED_IN`, `BOUND_TO_SESSION`, `HANDLED_BY`, `TRIGGERS`, `INVOKES`, `EXECUTED_ON`, `REPORTS`

## Quick Start

```bash
cd /Users/xiaoyatao/clawgraph
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Facility Ops (Multi-Agent Demo)

Generate runtime pack + OpenClaw patch:

```bash
python -m clawgraph.cli apply --plugin facility_ops --output /Users/xiaoyatao/clawgraph/dist
python -m clawgraph.cli apply --plugin facility_ops --output /Users/xiaoyatao/clawgraph/dist --apply
```

Run sidecar:

```bash
OPENCLAW_ENV_FILE=/Users/xiaoyatao/clawgraph/.env.sidecar \
python /Users/xiaoyatao/clawgraph/examples/sidecar_facility_ops.py
```

Entry mode:
- `OPENCLAW_ENTRY_MODE=gateway` (default, uses `openclaw gateway call`)
- `OPENCLAW_ENTRY_MODE=log` (fallback, tails session logs)

## Example (Rule-Based Runtime)

```python
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.compile.builder import ClawGraphBuilder
from clawgraph.runtime.types import Observation

plugin = OccupancyPlugin()
runtime = ClawGraphBuilder().with_gateway("gateway-1").with_plugin(plugin).compile()

observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
actions = runtime.ingest_observation(observation)

print([a.type for a in actions])
```

## Example (Orchestrated Runtime)

```python
from clawgraph.compile.builder import ClawGraphBuilder
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation

plugin = OccupancyPlugin()
builder = ClawGraphBuilder().with_gateway("gateway-1").with_plugin(plugin)
runtime_state = RuntimeState()
runtime = OrchestratedClawGraphRuntime(state=runtime_state, plugin=plugin)

observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
actions = runtime.ingest_observation(observation)

print([a.type for a in actions])
```

## Compile Runtime Pack

```python
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState

plugin = OccupancyPlugin()
runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)
pack = runtime.compile_pack()
print(pack.to_json())
```
