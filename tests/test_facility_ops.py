from clawgraph.plugins.facility_ops import FacilityOpsPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation


def test_facility_ops_low_severity_runs_actions():
    plugin = FacilityOpsPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(
        source="feishu",
        payload={"command": "incident", "room": "301", "severity": "low", "chat_id": "oc_x"},
    )
    actions = runtime.ingest_observation(observation)

    assert len(actions) == 4


def test_facility_ops_high_severity_requires_approval():
    plugin = FacilityOpsPlugin(approvers=["ou_admin"])
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(
        source="feishu",
        payload={"command": "incident", "room": "301", "severity": "high", "chat_id": "oc_x"},
    )
    actions = runtime.ingest_observation(observation)
    assert actions == []

    request_ids = list(runtime.adapter._approvals.keys())
    assert request_ids
    resumed = runtime.resume_approval(request_ids[0], "approved")
    assert len(resumed) == 4
