from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation


def main() -> None:
    class ApprovalOccupancy(OccupancyPlugin):
        def requires_approval(self, event, state) -> bool:
            return True

    plugin = ApprovalOccupancy()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    print("actions_before_approval", [action.type for action in actions])

    pending_ids = list(runtime.adapter._approvals.keys())
    if not pending_ids:
        print("no_approval_required")
        return

    resumed = runtime.resume_approval(pending_ids[0], "approved")
    print("actions_after_approval", [action.type for action in resumed])


if __name__ == "__main__":
    main()
