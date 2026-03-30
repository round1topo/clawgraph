from clawgraph.plugins.base import AssemblyPlugin
from clawgraph.core.types import Ingress, Node, Capability, Agent, new_event, new_action
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.runtime.case_query import query_case, list_cases, list_case_pending


class ApprovalOnlyPlugin(AssemblyPlugin):
    def __init__(self) -> None:
        self._ingress = Ingress(id="ingress-1")
        self._node = Node(id="node-1")
        self._cap = Capability(id="cap-1", name="notify")
        self._agent = Agent(id="agent-1", role="router")

    def define_ingresses(self):
        return [self._ingress]

    def define_nodes(self):
        return [self._node]

    def define_capabilities(self):
        return [self._cap]

    def define_agents(self):
        return [self._agent]

    def node_capabilities(self, node_id: str):
        return [self._cap.id] if node_id == self._node.id else []

    def session_policy(self, event, observation):
        return "room-1"

    def normalize(self, observation):
        return new_event("request", payload=observation.payload, source=observation.source)

    def rules(self):
        def rule(event, state):
            action = new_action("notify", params={"room": event.payload.get("room")})
            action.capability_id = self._cap.id
            action.node_id = self._node.id
            return action
        return [rule]

    def requires_approval(self, event, state):
        return True


def test_query_case_returns_facts():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=OccupancyPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "INC-1", "room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    runtime.record_action_result(actions[0], {"success": True, "summary": "ok"})

    case_id = actions[0].session_id
    result = query_case(runtime.state, case_id)
    assert result.case_id == case_id
    assert result.current_state == "RESOLVED"
    assert len(result.action_tasks) == 2
    assert len(result.receipts) == 1
    assert len(result.transitions) >= 1
    assert result.latest_transition is not None
    assert result.pending_summary is not None
    assert result.pending_summary["action_pending"] == 1
    assert result.last_receipt is not None


def test_list_cases_and_pending():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=ApprovalOnlyPlugin())
    observation = Observation(source="ingress-1", payload={"room": "301"})
    runtime.ingest_observation(observation)

    cases = list_cases(runtime.state, status="PENDING_REVIEW")
    assert len(cases) == 1
    case_id = cases[0].case_id

    pending = list_case_pending(runtime.state, case_id)
    assert len(pending.approval_tasks) == 1
