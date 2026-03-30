from clawgraph.plugins.occupancy import OccupancyPlugin
from clawgraph.runtime.orchestrated_engine import OrchestratedClawGraphRuntime
from clawgraph.runtime.state import RuntimeState
from clawgraph.core.types import new_session, ApprovalTask, ActionTask, ActionReceipt
from clawgraph.runtime.case_signals import (
    ApprovalTaskCreated,
    ActionTaskCreated,
    ActionReceiptRecorded,
    ActorRef,
    SourceRef,
)
from clawgraph.runtime.case_state import CaseStateTransition


def _runtime_with_session():
    runtime = OrchestratedClawGraphRuntime(state=RuntimeState(), plugin=OccupancyPlugin())
    session = new_session(key="case:test")
    runtime.state.graph.add_node(session)
    return runtime, session


def test_duplicate_approval_task_created_idempotent():
    runtime, session = _runtime_with_session()
    signal = ApprovalTaskCreated(
        case_id=session.id,
        task_id="appr-1",
        actor=ActorRef(kind="system", id="tester"),
        source_ref=SourceRef(kind="task", id="appr-1"),
    )
    runtime._apply_case_signal(session, signal)
    runtime._apply_case_signal(session, signal)

    tasks = [n for n in runtime.state.graph.nodes() if isinstance(n, ApprovalTask)]
    assert len(tasks) == 1
    timeline = runtime.state.timeline.list(session.id)
    assert [i for i in timeline if i.kind == "approval_task"].__len__() == 1
    transitions = [n for n in runtime.state.graph.nodes() if isinstance(n, CaseStateTransition)]
    assert len(transitions) == 1


def test_duplicate_receipt_single_transition():
    runtime, session = _runtime_with_session()
    runtime._apply_case_signal(
        session,
        ActionTaskCreated(
            case_id=session.id,
            task_id="act-1",
            action_type="notify",
            actor=ActorRef(kind="system", id="tester"),
            source_ref=SourceRef(kind="task", id="act-1"),
        ),
    )
    receipt_signal = ActionReceiptRecorded(
        case_id=session.id,
        action_id="act-1",
        status="COMPLETED",
        actor=ActorRef(kind="system", id="tester"),
        source_ref=SourceRef(kind="receipt", id="r-1"),
    )
    runtime._apply_case_signal(session, receipt_signal)
    runtime._apply_case_signal(session, receipt_signal)

    receipts = [n for n in runtime.state.graph.nodes() if isinstance(n, ActionReceipt)]
    assert len(receipts) == 1
    transitions = [n for n in runtime.state.graph.nodes() if isinstance(n, CaseStateTransition)]
    assert len([t for t in transitions if t.reason == "ACTION_SUCCEEDED"]) == 1


def test_replay_old_signal_does_not_regress():
    runtime, session = _runtime_with_session()
    runtime._apply_case_signal(
        session,
        ActionTaskCreated(
            case_id=session.id,
            task_id="act-2",
            action_type="notify",
            actor=ActorRef(kind="system", id="tester"),
            source_ref=SourceRef(kind="task", id="act-2"),
        ),
    )
    runtime._apply_case_signal(
        session,
        ActionReceiptRecorded(
            case_id=session.id,
            action_id="act-2",
            status="COMPLETED",
            actor=ActorRef(kind="system", id="tester"),
            source_ref=SourceRef(kind="receipt", id="r-2"),
        ),
    )

    task = runtime.state.graph.get_node("act-2")
    assert isinstance(task, ActionTask)
    assert task.status == "COMPLETED"
    assert session.current_state == "RESOLVED"

    # Replay old pending signal should not regress state.
    runtime._apply_case_signal(
        session,
        ActionTaskCreated(
            case_id=session.id,
            task_id="act-2",
            action_type="notify",
            actor=ActorRef(kind="system", id="tester"),
            source_ref=SourceRef(kind="task", id="act-2"),
        ),
    )

    task = runtime.state.graph.get_node("act-2")
    assert isinstance(task, ActionTask)
    assert task.status == "COMPLETED"
    assert session.current_state == "RESOLVED"
