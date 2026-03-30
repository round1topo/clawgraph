from clawgraph.plugins.base import AssemblyPlugin, Rule
from clawgraph.core.types import Ingress, Node, Capability, Agent, new_event, new_action, ApprovalTask, ActionTask, ActionReceipt
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation


class ApprovalPlugin(AssemblyPlugin):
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
        if node_id == self._node.id:
            return [self._cap.id]
        return []

    def session_policy(self, event, observation):
        return "room-1"

    def normalize(self, observation):
        return new_event("occupancy_detected", payload=observation.payload, source=observation.source)

    def rules(self):
        def rule(event, state):
            action = new_action("notify", params={"room": event.payload.get("room")})
            action.capability_id = self._cap.id
            action.node_id = self._node.id
            return action
        return [rule]

    def requires_approval(self, event, state):
        return True

    def approval_channel(self):
        return "openclaw:channel:operator"


def test_approval_pause_and_resume():
    plugin = ApprovalPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    assert actions == []

    # Fetch the pending request id from adapter storage
    pending_ids = list(runtime.adapter._approvals.keys())
    assert len(pending_ids) == 1

    resumed_actions = runtime.resume_approval(pending_ids[0], "approved")
    assert len(resumed_actions) == 1


def test_b7_entities_written():
    plugin = ApprovalPlugin()
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=plugin)

    observation = Observation(source="ingress-1", payload={"room": "301", "occupied": True})
    actions = runtime.ingest_observation(observation)
    assert actions == []

    approval_tasks = [node for node in runtime.state.graph.nodes() if isinstance(node, ApprovalTask)]
    assert len(approval_tasks) == 1
    assert approval_tasks[0].status == "PENDING"

    pending_ids = list(runtime.adapter._approvals.keys())
    resumed_actions = runtime.resume_approval(pending_ids[0], "approved")
    assert len(resumed_actions) == 1

    approval_tasks = [node for node in runtime.state.graph.nodes() if isinstance(node, ApprovalTask)]
    assert approval_tasks[0].status == "APPROVED"

    action_tasks = [node for node in runtime.state.graph.nodes() if isinstance(node, ActionTask)]
    assert len(action_tasks) == 1
    assert action_tasks[0].status == "PENDING"

    runtime.record_action_result(resumed_actions[0], {"success": True, "summary": "ok"})
    action_tasks = [node for node in runtime.state.graph.nodes() if isinstance(node, ActionTask)]
    assert action_tasks[0].status == "COMPLETED"

    receipts = [node for node in runtime.state.graph.nodes() if isinstance(node, ActionReceipt)]
    assert len(receipts) == 1
    assert receipts[0].success is True
