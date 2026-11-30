from app.agents.research import research_agent


def sample_state():
    return {
        "objective": "Research customer complaint management strategies.",
        "plan": [
            {
                "agent": "research",
                "task": "Research customer complaint management."
            }
        ]
    }


def sample_sources():
    return [
        {
            "title": "Complaint Management Guide",
            "url": "https://example.com/complaints",
            "snippet": "Businesses should resolve customer complaints promptly."
        }
    ]


def test_research_agent_success(monkeypatch):

    monkeypatch.setattr(
        "app.agents.research.search_web",
        lambda *args, **kwargs: sample_sources()
    )

    monkeypatch.setattr(
        "app.agents.research.synthesize_research",
        lambda objective, sources: "Research synthesis completed."
    )

    result = research_agent(sample_state())

    brief = result["research_results"][0]

    assert brief["evidence_status"] == "retrieved"
    assert len(brief["sources"]) == 1
    assert brief["research_summary"] == "Research synthesis completed."
    assert result["errors"] == []


def test_research_agent_no_sources(monkeypatch):

    monkeypatch.setattr(
        "app.agents.research.search_web",
        lambda *args, **kwargs: []
    )

    result = research_agent(sample_state())

    brief = result["research_results"][0]

    assert brief["evidence_status"] == "unavailable"
    assert brief["sources"] == []
    assert result["errors"] == []


def test_research_agent_synthesis_failure(monkeypatch):

    monkeypatch.setattr(
        "app.agents.research.search_web",
        lambda *args, **kwargs: sample_sources()
    )

    def failing_synthesis(*args, **kwargs):
        raise RuntimeError("Simulated LLM failure")

    monkeypatch.setattr(
        "app.agents.research.synthesize_research",
        failing_synthesis
    )

    result = research_agent(sample_state())

    brief = result["research_results"][0]

    assert brief["evidence_status"] == "retrieved_unsynthesized"
    assert len(brief["sources"]) == 1
    assert brief["findings"]
    assert result["errors"] == []