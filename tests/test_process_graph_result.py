
from types import SimpleNamespace

import pytest

from app.routes.workflows import process_graph_result


class FakeDB:
    def __init__(self):
        self.commit_count = 0
        self.rollback_count = 0

    def commit(self):
        self.commit_count += 1

    def rollback(self):
        self.rollback_count += 1


@pytest.fixture
def setup_process(monkeypatch):
    db = FakeDB()
    workflow = SimpleNamespace(
        id=999999,
        status="running"
    )

    saved = {
        "agent_executions": 0,
        "approval_executions": 0,
        "reports": 0
    }

    def fake_save_agent_executions(db, workflow, result):
        saved["agent_executions"] += 1

    def fake_save_approval_execution(db, workflow, request):
        saved["approval_executions"] += 1

    def fake_save_report_and_execution(db, workflow, result):
        saved["reports"] += 1

    monkeypatch.setattr(
        "app.routes.workflows.save_agent_executions",
        fake_save_agent_executions
    )

    monkeypatch.setattr(
        "app.routes.workflows.save_approval_execution",
        fake_save_approval_execution
    )

    monkeypatch.setattr(
        "app.routes.workflows.save_report_and_execution",
        fake_save_report_and_execution
    )

    return db, workflow, saved


def valid_result():
    return {
        "final_report": "Verified business report.",
        "verification_result": {
            "status": "passed"
        },
        "approval_status": "approved",
        "analysis_results": {},
        "recommendations": {},
        "errors": []
    }


def test_successful_workflow_is_completed(setup_process):
    db, workflow, saved = setup_process

    result = process_graph_result(db, workflow, valid_result())

    assert workflow.status == "completed"
    assert result["status"] == "completed"
    assert result["report"] == "Verified business report."
    assert saved["reports"] == 1
    assert db.commit_count == 1
    assert db.rollback_count == 0


def test_failed_verification_does_not_save_report(setup_process):
    db, workflow, saved = setup_process

    state = valid_result()
    state["verification_result"]["status"] = "failed"

    result = process_graph_result(db, workflow, state)

    assert workflow.status == "failed"
    assert result["status"] == "failed"
    assert result["report"] is None
    assert saved["reports"] == 0


def test_rejected_approval_does_not_save_report(setup_process):
    db, workflow, saved = setup_process

    state = valid_result()
    state["approval_status"] = "rejected"
    state["status"] = "rejected"

    result = process_graph_result(db, workflow, state)

    assert workflow.status == "rejected"
    assert result["status"] == "rejected"
    assert result["report"] is None
    assert saved["reports"] == 0


def test_missing_approval_does_not_save_report(setup_process):
    db, workflow, saved = setup_process

    state = valid_result()
    state.pop("approval_status")

    result = process_graph_result(db, workflow, state)

    assert workflow.status == "failed"
    assert result["status"] == "failed"
    assert result["report"] is None
    assert saved["reports"] == 0


def test_invalid_graph_result_is_rejected(setup_process):
    db, workflow, saved = setup_process

    with pytest.raises(ValueError):
        process_graph_result(db, workflow, None)

    assert saved["agent_executions"] == 0
    assert saved["reports"] == 0
    assert db.commit_count == 0
    assert db.rollback_count == 0


def test_database_failure_triggers_rollback(setup_process, monkeypatch):
    db, workflow, saved = setup_process

    def failing_save(db, workflow, result):
        raise RuntimeError("Database write failed.")

    monkeypatch.setattr(
        "app.routes.workflows.save_agent_executions",
        failing_save
    )

    with pytest.raises(RuntimeError):
        process_graph_result(db, workflow, valid_result())

    assert db.commit_count == 0
    assert db.rollback_count == 1


def test_report_save_failure_triggers_rollback(setup_process, monkeypatch):
    db, workflow, saved = setup_process

    def failing_report_save(db, workflow, result):
        raise RuntimeError("Report save failed.")

    monkeypatch.setattr(
        "app.routes.workflows.save_report_and_execution",
        failing_report_save
    )

    with pytest.raises(RuntimeError):
        process_graph_result(db, workflow, valid_result())

    assert db.commit_count == 0
    assert db.rollback_count == 1
