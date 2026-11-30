
from app.graph.workflow import (
    route_after_verification,
    route_after_approval,
)


def test_passed_verification_routes_to_approval():
    state = {
        "verification_result": {
            "status": "passed"
        }
    }

    assert route_after_verification(state) == "approval"


def test_failed_verification_stops_workflow():
    state = {
        "verification_result": {
            "status": "failed"
        }
    }

    assert route_after_verification(state) == "failed"


def test_missing_verification_stops_workflow():
    state = {}

    assert route_after_verification(state) == "failed"


def test_approved_workflow_routes_to_reporting():
    state = {
        "approval_status": "approved"
    }

    assert route_after_approval(state) == "reporting"


def test_rejected_approval_stops_reporting():
    state = {
        "approval_status": "rejected"
    }

    assert route_after_approval(state) == "rejected"


def test_missing_approval_stops_reporting():
    state = {}

    assert route_after_approval(state) == "rejected"
