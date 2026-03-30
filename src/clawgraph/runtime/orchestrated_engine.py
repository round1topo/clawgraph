from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from clawgraph.core.graph import RuntimeFactGraph
from clawgraph.core.relations import Relation
from clawgraph.core.timeline import TimelineItem
from clawgraph.core.types import (
    Action,
    Event,
    Session,
    ApprovalTask,
    ActionTask,
    ActionReceipt,
    new_session,
)
from clawgraph.orchestration.builder import OrchestrationBuilder
from clawgraph.orchestration.runner import GraphRunner
from clawgraph.orchestration.types import State, ExecutableGraph
from clawgraph.orchestration.spec import GraphSpec
from clawgraph.compile.runtime_pack import RuntimePackCompiler, RuntimePack
from clawgraph.plugins.base import AssemblyPlugin
from clawgraph.runtime.state import RuntimeState
from clawgraph.runtime.types import Observation
from clawgraph.runtime.case_signals import (
    CaseSignal,
    CaseOpened,
    ApprovalTaskCreated,
    ApprovalTaskUpdated,
    ActionTaskCreated,
    ActionReceiptRecorded,
    ActorRef,
    SourceRef,
)
from clawgraph.runtime.case_reducer import CaseSnapshot, reduce_case_state
from clawgraph.runtime.case_projector import project_case_reduction, project_case_signal
from clawgraph.runtime.result_writer import write_action_result
from clawgraph.adapters.openclaw import OpenClawSidecarAdapter


@dataclass(slots=True)
class OrchestrationContext:
    observation: Observation
    state: RuntimeState
    plugin: AssemblyPlugin
    event: Event | None = None
    session: Session | None = None
    actions: list[Action] = None
    result: dict[str, Any] | None = None
    approval_required: bool = False
    approval_request_id: str | None = None
    approval_status: str | None = None
    session_created: bool = False

    def __post_init__(self) -> None:
        if self.actions is None:
            self.actions = []


class OrchestratedClawGraphRuntime:
    def __init__(self, state: RuntimeState, plugin: AssemblyPlugin, adapter: OpenClawSidecarAdapter | None = None) -> None:
        self.state = state
        self.plugin = plugin
        self.adapter = adapter or OpenClawSidecarAdapter()
        self._capability_map = {binding["id"]: binding["tool"] for binding in plugin.capability_bindings()}
        self.adapter.set_capability_map(self._capability_map)
        self._graph, self._spec = self._build_graph()
        self._runner = GraphRunner()
        self._pending: dict[str, State] = {}

    def ingest_observation(self, observation: Observation) -> list[Action]:
        ctx = OrchestrationContext(observation=observation, state=self.state, plugin=self.plugin)
        run_state: State = {"ctx": ctx}
        result = self._runner.run(self._graph, run_state)
        return result.state["ctx"].actions

    def resume_approval(self, request_id: str, decision: str) -> list[Action]:
        state = self._pending.get(request_id)
        if state is None:
            raise KeyError(f"unknown approval request: {request_id}")
        self.adapter.receive_approval_reply(request_id, decision)
        state["_halt"] = False
        result = self._runner.run_from(self._graph, state, "await_approval")
        self._pending.pop(request_id, None)
        return result.state["ctx"].actions

    def _build_graph(self) -> tuple[ExecutableGraph, GraphSpec]:
        builder = OrchestrationBuilder()
        builder.add_node("normalize", self._node_normalize)
        builder.add_node("bind_session", self._node_bind_session)
        builder.add_node("append_timeline", self._node_append_timeline)
        builder.add_node("approval_gate", self._node_approval_gate)
        builder.add_node("await_approval", self._node_await_approval)
        builder.add_node("evaluate_rules", self._node_evaluate_rules)
        builder.add_node("emit_actions", self._node_emit_actions)
        builder.set_entry("normalize")

        builder.add_edge("normalize", "bind_session")
        builder.add_edge("bind_session", "append_timeline")
        builder.add_edge("append_timeline", "approval_gate")
        builder.add_edge("approval_gate", "await_approval", predicate=self._requires_approval)
        builder.add_edge("approval_gate", "evaluate_rules", predicate=self._no_approval_required)
        builder.add_edge("await_approval", "evaluate_rules", predicate=self._approved)
        builder.add_edge("evaluate_rules", "emit_actions")
        return builder.compile(), builder.to_spec()

    def compile_pack(self) -> RuntimePack:
        compiler = RuntimePackCompiler()
        return compiler.compile(self.plugin, self._spec)

    def _node_normalize(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        event = ctx.plugin.normalize(ctx.observation)
        ctx.event = event
        ctx.state.graph.add_node(event)
        ctx.state.graph.add_edge(event.id, Relation.RECEIVED_IN, ctx.observation.source)
        ctx.state.graph.add_edge(ctx.observation.source, Relation.REPORTS, event.id)
        return state

    def _node_bind_session(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        if ctx.event is None:
            return state
        session_key = ctx.plugin.case_session_key(ctx.event, ctx.observation)
        session, created = self._find_or_create_session(ctx.state.graph, session_key)
        ctx.session = session
        ctx.session_created = created
        ctx.state.graph.add_edge(ctx.event.id, Relation.BOUND_TO_SESSION, session.id)
        agent_id = ctx.plugin.default_agent_id()
        if agent_id is not None:
            ctx.state.graph.add_edge(session.id, Relation.HANDLED_BY, agent_id)
        record_hook = getattr(ctx.plugin, "record_incident_session", None)
        if callable(record_hook):
            record_hook(ctx.state, ctx.event)
        return state

    def _node_append_timeline(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        if ctx.event is None or ctx.session is None:
            return state
        ctx.state.timeline.append(
            ctx.session.id,
            TimelineItem(kind="event", ref_id=ctx.event.id, payload=ctx.event.payload),
        )
        if ctx.session_created:
            self._apply_case_signal(
                ctx.session,
                CaseOpened(
                    case_id=ctx.session.id,
                    actor=self._system_actor(),
                ),
            )
        return state

    def _node_evaluate_rules(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        if ctx.event is None or ctx.session is None:
            return state
        if ctx.approval_required and ctx.approval_status != "approved":
            return state
        for rule in ctx.plugin.rules():
            action = rule(ctx.event, ctx.state)
            if action is None:
                continue
            action.session_id = ctx.session.id
            action.trigger_event_id = ctx.event.id
            self._record_action(ctx.state, ctx.event, ctx.session, action)
            ctx.actions.append(action)
        return state

    def _node_emit_actions(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        session_key = ctx.session.key if ctx.session else None
        for action in ctx.actions:
            self.adapter.invoke_action(action, session_key=session_key)
        return state

    def _node_approval_gate(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        if ctx.event is None:
            return state
        ctx.approval_required = ctx.plugin.requires_approval(ctx.event, ctx.state)
        return state

    def _node_await_approval(self, state: State) -> State:
        ctx: OrchestrationContext = state["ctx"]
        if not ctx.approval_required:
            return state
        if ctx.approval_request_id is None:
            channel = ctx.plugin.approval_channel() or "openclaw:channel:operator"
            payload = ctx.plugin.approval_payload(ctx.event, ctx.state)
            ctx.approval_request_id = self.adapter.send_approval_request(
                channel=channel,
                payload=payload,
                session_id=ctx.session.id if ctx.session else None,
                session_key=ctx.session.key if ctx.session else None,
                event_id=ctx.event.id if ctx.event else None,
            )
            if ctx.session:
                self._apply_case_signal(
                    ctx.session,
                    ApprovalTaskCreated(
                        case_id=ctx.session.id,
                        task_id=ctx.approval_request_id,
                        actor=self._system_actor(),
                        source_ref=SourceRef(kind="task", id=ctx.approval_request_id),
                    ),
                )
        decision = self.adapter.get_decision(ctx.approval_request_id)
        if decision is None:
            state["_halt"] = True
            self._pending[ctx.approval_request_id] = state
            return state
        ctx.approval_status = decision
        if ctx.session and ctx.approval_request_id:
            status = "APPROVED" if decision == "approved" else "REJECTED"
            self._apply_case_signal(
                ctx.session,
                ApprovalTaskUpdated(
                    case_id=ctx.session.id,
                    task_id=ctx.approval_request_id,
                    status=status,
                    actor=self._system_actor(),
                    source_ref=SourceRef(kind="task", id=ctx.approval_request_id),
                ),
            )
        return state

    def _requires_approval(self, state: State) -> bool:
        ctx: OrchestrationContext = state["ctx"]
        return ctx.approval_required is True

    def _no_approval_required(self, state: State) -> bool:
        ctx: OrchestrationContext = state["ctx"]
        return ctx.approval_required is False

    def _approved(self, state: State) -> bool:
        ctx: OrchestrationContext = state["ctx"]
        return ctx.approval_status == "approved"

    def _record_action(self, state: RuntimeState, event: Event, session: Session, action: Action) -> None:
        state.graph.add_node(action)
        state.graph.add_edge(event.id, Relation.TRIGGERS, action.id)
        state.graph.add_edge(action.id, Relation.BOUND_TO_SESSION, session.id)
        if action.capability_id:
            state.graph.add_edge(action.id, Relation.INVOKES, action.capability_id)
        if action.node_id:
            state.graph.add_edge(action.id, Relation.EXECUTED_ON, action.node_id)
        state.timeline.append(session.id, TimelineItem(kind="action", ref_id=action.id, payload=action.params))
        self._apply_case_signal(
            session,
            ActionTaskCreated(
                case_id=session.id,
                task_id=action.id,
                action_type=action.type,
                actor=self._system_actor(),
                source_ref=SourceRef(kind="task", id=action.id),
            ),
        )

    def _find_or_create_session(self, graph: RuntimeFactGraph, session_key: str) -> tuple[Session, bool]:
        for node in graph.nodes():
            if isinstance(node, Session) and node.key == session_key:
                return node, False
        session = new_session(key=session_key)
        graph.add_node(session)
        return session, True

    def record_action_result(self, action: Action, result: dict) -> Event:
        result_event = write_action_result(self.state, action, result)
        if action.session_id:
            session_node = self.state.graph.get_node(action.session_id)
            if isinstance(session_node, Session):
                success_value = result.get("success", True)
                status = "COMPLETED" if success_value else "FAILED"
                summary = result.get("summary")
                summary_value = summary if isinstance(summary, str) else None
                self._apply_case_signal(
                    session_node,
                    ActionReceiptRecorded(
                        case_id=session_node.id,
                        action_id=action.id,
                        status=status,
                        summary=summary_value,
                        actor=self._system_actor(),
                        source_ref=SourceRef(kind="receipt", id=result_event.id),
                    ),
                )
        return result_event

    def _apply_case_signal(self, session: Session, signal: CaseSignal) -> None:
        if not self._should_apply_signal(signal):
            return
        snapshot = CaseSnapshot(case_id=session.id, current_state=session.current_state or "OPEN")
        reduction = reduce_case_state(snapshot, signal)
        project_case_reduction(self.state, session, reduction)
        project_case_signal(self.state, session, signal)

    def _system_actor(self) -> ActorRef:
        return ActorRef(kind="system", id="runtime")


    def _should_apply_signal(self, signal: CaseSignal) -> bool:
        if isinstance(signal, ApprovalTaskCreated):
            existing = self.state.graph.get_node(signal.task_id)
            return not isinstance(existing, ApprovalTask)

        if isinstance(signal, ApprovalTaskUpdated):
            existing = self.state.graph.get_node(signal.task_id)
            if isinstance(existing, ApprovalTask):
                if existing.status == signal.status:
                    return False
                if existing.status in {"APPROVED", "REJECTED"}:
                    return False
            return True

        if isinstance(signal, ActionTaskCreated):
            existing = self.state.graph.get_node(signal.task_id)
            return not isinstance(existing, ActionTask)

        if isinstance(signal, ActionReceiptRecorded):
            receipt_id = signal.source_ref.id if signal.source_ref else signal.action_id
            if receipt_id:
                existing_receipt = self.state.graph.get_node(receipt_id)
                if isinstance(existing_receipt, ActionReceipt):
                    return False
            existing_task = self.state.graph.get_node(signal.action_id)
            if isinstance(existing_task, ActionTask) and existing_task.status in {"COMPLETED", "FAILED"}:
                return False
            return True

        return True
