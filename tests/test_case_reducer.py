from clawgraph.runtime.case_reducer import CaseSnapshot, reduce_case_state
from clawgraph.runtime.case_signals import (
    CaseOpened,
    ApprovalTaskCreated,
    ApprovalTaskUpdated,
    ActionTaskCreated,
    ActionReceiptRecorded,
)


def test_case_opened_sets_open():
    snapshot = CaseSnapshot(case_id="case-1", current_state="OPEN")
    reduction = reduce_case_state(snapshot, CaseOpened(case_id="case-1"))
    assert reduction.next_state == "OPEN"
    assert reduction.transitions[0].reason == "CASE_OPENED"


def test_approval_path_transitions():
    snapshot = CaseSnapshot(case_id="case-1", current_state="OPEN")
    reduction = reduce_case_state(snapshot, ApprovalTaskCreated(case_id="case-1", task_id="t1"))
    assert reduction.next_state == "PENDING_REVIEW"
    snapshot.current_state = reduction.next_state
    reduction = reduce_case_state(
        snapshot,
        ApprovalTaskUpdated(case_id="case-1", task_id="t1", status="APPROVED"),
    )
    assert reduction.next_state == "PENDING_ACTION"


def test_action_path_transitions():
    snapshot = CaseSnapshot(case_id="case-1", current_state="OPEN")
    reduction = reduce_case_state(snapshot, ActionTaskCreated(case_id="case-1", task_id="a1"))
    assert reduction.next_state == "PENDING_ACTION"
    snapshot.current_state = reduction.next_state
    reduction = reduce_case_state(
        snapshot,
        ActionReceiptRecorded(case_id="case-1", action_id="a1", status="COMPLETED"),
    )
    assert reduction.next_state == "RESOLVED"


def test_action_failure_stays_pending():
    snapshot = CaseSnapshot(case_id="case-1", current_state="PENDING_ACTION")
    reduction = reduce_case_state(
        snapshot,
        ActionReceiptRecorded(case_id="case-1", action_id="a1", status="FAILED"),
    )
    assert reduction.next_state == "PENDING_ACTION"
