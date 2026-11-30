
from app.agents.orchestrator import orchestrator_agent


def test_orchestrator_creates_plan():

    state = {
        "objective": (
            "Analyze customer complaints, "
            "identify common problems, and recommend solutions."
        )
    }

    result = orchestrator_agent(state)

    assert result["status"] == "planned"
    assert len(result["plan"]) == 4

    agents = [task["agent"] for task in result["plan"]]

    assert "research" in agents
    assert "analyst" in agents
    assert "strategy" in agents
    assert "reporting" in agents


def test_orchestrator_rejects_empty_objective():

    result = orchestrator_agent({"objective": ""})

    assert result["status"] == "failed"
    assert len(result["errors"]) > 0
