
import pytest

from app.agents.verification import verification_agent


def valid_state():
    return {
        "analysis_results": {
            "analysis": {
                "total_complaints": 10,
                "category_distribution": [
                    {
                        "category": "Delivery",
                        "count": 6,
                        "percentage": 60.0
                    },
                    {
                        "category": "Product",
                        "count": 4,
                        "percentage": 40.0
                    }
                ]
            }
        },
        "recommendations": {
            "strategic_summary": (
                "Improve delivery and product quality."
            ),
            "recommendations": [
                {
                    "issue": "Delivery",
                    "priority": "high",
                    "recommended_actions": [
                        "Improve delivery tracking."
                    ]
                },
                {
                    "issue": "Product",
                    "priority": "medium",
                    "recommended_actions": [
                        "Improve quality control."
                    ]
                }
            ]
        }
    }


def test_verification_success():
    result = verification_agent(valid_state())

    assert result["verification_result"]["status"] == "passed"
    assert result["status"] == "verified"
    assert result["verification_result"]["issues"] == []


def test_verification_detects_missing_analysis():
    state = valid_state()
    state["analysis_results"] = {}

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_detects_invalid_total():
    state = valid_state()
    state["analysis_results"]["analysis"]["total_complaints"] = 0

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_detects_incorrect_percentages():
    state = valid_state()
    state["analysis_results"]["analysis"]["category_distribution"][0][
        "percentage"
    ] = 50.0

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "Incorrect percentage" in issue
        for issue in result["verification_result"]["issues"]
    )


def test_verification_detects_missing_recommendations():
    state = valid_state()
    state["recommendations"]["recommendations"] = []

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_detects_invalid_priority():
    state = valid_state()
    state["recommendations"]["recommendations"][0]["priority"] = "urgent"

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_detects_missing_actions():
    state = valid_state()
    state["recommendations"]["recommendations"][0][
        "recommended_actions"
    ] = []

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_detects_missing_category_recommendation():
    state = valid_state()
    state["recommendations"]["recommendations"].pop()

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"


def test_verification_returns_error_list():
    result = verification_agent(valid_state())

    assert isinstance(result["errors"], list)


def test_verification_handles_non_dictionary_recommendations():
    state = valid_state()
    state["recommendations"] = ["invalid"]

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "structured dictionary" in issue
        for issue in result["verification_result"]["issues"]
    )


def test_verification_handles_malformed_category_entry():
    state = valid_state()
    state["analysis_results"]["analysis"]["category_distribution"][0] = (
        "invalid"
    )

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "must be a dictionary" in issue
        for issue in result["verification_result"]["issues"]
    )


def test_verification_handles_non_numeric_category_count():
    state = valid_state()
    state["analysis_results"]["analysis"]["category_distribution"][0][
        "count"
    ] = "six"

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "Invalid complaint count" in issue
        for issue in result["verification_result"]["issues"]
    )


def test_verification_handles_malformed_recommendation():
    state = valid_state()
    state["recommendations"]["recommendations"][0] = "invalid"

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "must be a dictionary" in issue
        for issue in result["verification_result"]["issues"]
    )


def test_verification_handles_unhashable_priority():
    state = valid_state()
    state["recommendations"]["recommendations"][0]["priority"] = ["high"]

    result = verification_agent(state)

    assert result["verification_result"]["status"] == "failed"
    assert any(
        "Invalid priority" in issue
        for issue in result["verification_result"]["issues"]
    )
