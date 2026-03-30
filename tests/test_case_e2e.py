from clawgraph.plugins.base import AssemblyPlugin
from clawgraph.core.types import Ingress, Node, Capability, Agent, new_event, new_action, Session, ApprovalTask, ActionTask, ActionReceipt
from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.runtime.case_query import query_case, list_cases, list_case_pending
from clawgraph.runtime.case_state import CaseStateTransition
from clawgraph.runtime.case_signals import ActionReceiptRecorded, ActorRef, SourceRef


class ApprovalWorkflowPlugin(AssemblyPlugin):
    def __init__(self) -> None:
        self._ingress = Ingress(id="ingress-1")
        self._node = Node(id="node-1")
        self._cap = Capability(id="cap-1", name="grant-access")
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
        return "default"

    def normalize(self, observation):
        return new_event("access_request", payload=observation.payload, source=observation.source)

    def rules(self):
        def rule(event, state):
            action = new_action("grant_access", params={"user": event.payload.get("user")})
            action.capability_id = self._cap.id
            action.node_id = self._node.id
            return action
        return [rule]

    def requires_approval(self, event, state):
        return True


def _session_by_key(runtime: OrchestratedClawGraphRuntime, key: str) -> Session:
    for node in runtime.state.graph.nodes():
        if isinstance(node, Session) and node.key == key:
            return node
    raise AssertionError(f"session not found: {key}")


def test_e2e_happy_path():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=ApprovalWorkflowPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "REQ-1", "user": "alice"})
    actions = runtime.ingest_observation(observation)
    assert actions == []

    session = _session_by_key(runtime, "case:REQ-1")
    case_id = session.id
    pending = list_case_pending(runtime.state, case_id)
    assert len(pending.approval_tasks) == 1

    pending_ids = list(runtime.adapter._approvals.keys())
    actions = runtime.resume_approval(pending_ids[0], "approved")
    assert len(actions) == 1

    runtime.record_action_result(actions[0], {"success": True, "summary": "ok"})
    result = query_case(runtime.state, case_id)
    assert result.current_state == "RESOLVED"
    assert len(result.approval_tasks) == 1
    assert len(result.action_tasks) == 1
    assert len(result.receipts) == 1


def test_e2e_reject_path():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=ApprovalWorkflowPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "REQ-2", "user": "bob"})
    runtime.ingest_observation(observation)

    session = _session_by_key(runtime, "case:REQ-2")
    case_id = session.id
    pending_ids = list(runtime.adapter._approvals.keys())
    actions = runtime.resume_approval(pending_ids[0], "rejected")
    assert actions == []

    result = query_case(runtime.state, case_id)
    assert result.current_state == "RESOLVED"
    assert len(result.action_tasks) == 0
    assert result.approval_tasks[0].status == "REJECTED"


def test_e2e_action_failure():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=ApprovalWorkflowPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "REQ-3", "user": "carol"})
    runtime.ingest_observation(observation)
    pending_ids = list(runtime.adapter._approvals.keys())
    actions = runtime.resume_approval(pending_ids[0], "approved")
    runtime.record_action_result(actions[0], {"success": False, "summary": "failed"})

    session = _session_by_key(runtime, "case:REQ-3")
    result = query_case(runtime.state, session.id)
    assert result.current_state == "PENDING_ACTION"
    assert result.action_tasks[0].status == "FAILED"
    assert result.receipts[0].success is False


def test_e2e_duplicate_receipt_idempotent():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=ApprovalWorkflowPlugin())
    observation = Observation(source="ingress-1", payload={"case_id": "REQ-4", "user": "dora"})
    runtime.ingest_observation(observation)
    pending_ids = list(runtime.adapter._approvals.keys())
    actions = runtime.resume_approval(pending_ids[0], "approved")

    session = _session_by_key(runtime, "case:REQ-4")
    receipt_signal = ActionReceiptRecorded(
        case_id=session.id,
        action_id=actions[0].id,
        status="COMPLETED",
        actor=ActorRef(kind="system", id="tester"),
        source_ref=SourceRef(kind="receipt", id="r-dup"),
    )
    runtime._apply_case_signal(session, receipt_signal)
    runtime._apply_case_signal(session, receipt_signal)

    receipts = [n for n in runtime.state.graph.nodes() if isinstance(n, ActionReceipt)]
    assert len(receipts) == 1
    transitions = [n for n in runtime.state.graph.nodes() if isinstance(n, CaseStateTransition)]
    assert len([t for t in transitions if t.reason == "ACTION_SUCCEEDED"]) == 1


def test_e2e_multi_case_isolation():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=OccupancyPlugin())
    obs_a = Observation(source="ingress-1", payload={"case_id": "A", "room": "101", "occupied": True})
    obs_b = Observation(source="ingress-1", payload={"case_id": "B", "room": "102", "occupied": True})
    actions_a = runtime.ingest_observation(obs_a)
    actions_b = runtime.ingest_observation(obs_b)

    runtime.record_action_result(actions_a[0], {"success": True, "summary": "ok"})

    case_a = _session_by_key(runtime, "case:A").id
    case_b = _session_by_key(runtime, "case:B").id
    res_a = query_case(runtime.state, case_a)
    res_b = query_case(runtime.state, case_b)

    assert res_a.current_state == "RESOLVED"
    assert res_b.current_state != "RESOLVED"
    assert res_a.case_id != res_b.case_id


def test_e2e_multi_input_merge():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=OccupancyPlugin())
    obs_1 = Observation(source="ingress-1", payload={"case_id": "M1", "room": "201", "occupied": True})
    obs_2 = Observation(source="webhook", payload={"case_id": "M1", "room": "201", "occupied": False})
    runtime.ingest_observation(obs_1)
    runtime.ingest_observation(obs_2)

    session = _session_by_key(runtime, "case:M1")
    timeline = runtime.state.timeline.list(session.id)
    event_count = len([item for item in timeline if item.kind == "event"])
    assert event_count == 2
