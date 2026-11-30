
from app.graph.state import NexusState
from app.agents.research_retrieval import (
    search_web,
    synthesize_research
)


def identify_research_area(objective: str) -> str:
    """Identify the main business research area."""

    objective_lower = objective.lower()

    if any(word in objective_lower for word in ["market", "competitor", "industry", "expansion"]):
        return "market_research"

    if any(word in objective_lower for word in ["customer", "complaint", "satisfaction"]):
        return "customer_research"

    if any(word in objective_lower for word in ["performance", "sales", "revenue"]):
        return "performance_research"

    if any(word in objective_lower for word in ["employee", "workforce", "staff"]):
        return "workforce_research"

    return "general_business_research"


def generate_research_questions(objective: str, research_area: str) -> list[str]:
    """Generate research questions based on the objective."""

    questions_by_area = {
        "market_research": [
            "What are the current market conditions?",
            "Who are the main competitors?",
            "What opportunities and threats exist?",
            "What market trends could affect the objective?"
        ],
        "customer_research": [
            "What are the most common customer concerns?",
            "Which factors affect customer satisfaction?",
            "Are there recurring patterns in customer feedback?",
            "What improvements could address customer needs?"
        ],
        "performance_research": [
            "What are the current performance levels?",
            "Which indicators show improvement or decline?",
            "What factors influence performance?",
            "Where are the main opportunities for improvement?"
        ],
        "workforce_research": [
            "What are the main workforce challenges?",
            "Which factors affect employee productivity?",
            "Are there skill or training gaps?",
            "What improvements could strengthen workforce performance?"
        ],
        "general_business_research": [
            "What is the current business situation?",
            "What factors influence the objective?",
            "What challenges and opportunities exist?",
            "What evidence is needed to support decisions?"
        ]
    }

    return questions_by_area.get(
        research_area,
        questions_by_area["general_business_research"]
    )


def identify_required_sources(research_area: str) -> list[str]:
    """Identify the sources needed for further research."""

    sources = {
        "market_research": [
            "Industry reports",
            "Competitor information",
            "Market statistics",
            "Industry publications"
        ],
        "customer_research": [
            "Customer feedback",
            "Complaint records",
            "Customer surveys",
            "Support records"
        ],
        "performance_research": [
            "Business performance reports",
            "Sales records",
            "Operational KPIs",
            "Historical performance data"
        ],
        "workforce_research": [
            "HR reports",
            "Employee feedback",
            "Productivity records",
            "Training records"
        ],
        "general_business_research": [
            "Internal business reports",
            "Operational records",
            "Relevant industry publications",
            "Historical business data"
        ]
    }

    return sources.get(
        research_area,
        sources["general_business_research"]
    )


def research_agent(state: NexusState) -> dict:
    """Retrieve external evidence and prepare a research brief."""

    objective = state.get("objective", "").strip()

    if not objective:
        raise ValueError(
            "Research agent requires a non-empty business objective."
        )

    plan = state.get("plan", [])

    assigned_task = next(
        (
            item.get("task")
            for item in plan
            if item.get("agent") == "research"
        ),
        "Prepare supporting business research."
    )

    research_area = identify_research_area(objective)

    research_questions = generate_research_questions(
        objective,
        research_area
    )

    required_sources = identify_required_sources(research_area)

    search_queries = {
        "market_research": "market trends industry competitor analysis",
        "customer_research": "customer complaint management strategies",
        "performance_research": "business performance metrics analysis",
        "workforce_research": "employee engagement workforce management",
        "general_business_research": "business management industry research"
    }

    search_query = search_queries.get(
        research_area,
        "business management industry research"
    )

    sources = search_web(
        search_query,
        max_results=5
    )

    limitations = []

    # Classify sources using actual webpage retrieval results.
    verified_sources = [
        source
        for source in sources
        if source.get("retrieval_status") == "verified"
        and len(source.get("content", "")) >= 500
    ]

    candidate_sources = [
        source
        for source in sources
        if source not in verified_sources
    ]

    if not sources:
        limitations.extend([
            "No external web sources could be retrieved.",
            "Research findings could not be established from external evidence."
        ])

        research_summary = (
            "External research is currently unavailable."
        )

        findings = []
        evidence_status = "unavailable"

    else:
        try:
            research_summary = synthesize_research(
                objective,
                sources
            )

            findings = [research_summary]

            if verified_sources:
                evidence_status = "verified"

                limitations.append(
                    f"{len(verified_sources)} source(s) contained "
                    "verified full-page article content and were "
                    "considered for evidence extraction."
                )

                limitations.append(
                    "Evidence extraction uses keyword-based sentence "
                    "selection and may not capture every relevant "
                    "contextual detail."
                )

                limitations.append(
                    "Retrieved article claims have not been "
                    "independently established as scientific or "
                    "causal proof."
                )

            else:
                evidence_status = "retrieved"

                limitations.append(
                    "No retrieved source provided sufficient verified "
                    "full-page content. Search-result snippets were "
                    "not treated as verified article evidence."
                )

            if candidate_sources:
                limitations.append(
                    f"{len(candidate_sources)} candidate source(s) "
                    "did not provide sufficient verified article "
                    "content and were excluded from evidence extraction."
                )

        except Exception as error:
            print(
                f"NEXUS AI Research Synthesis Error: {error}"
            )

            research_summary = (
                "Retrieved sources are available, but "
                "research synthesis could not be completed."
            )

            findings = [
                source["snippet"]
                for source in sources
                if source.get("snippet")
            ]

            evidence_status = "retrieved_unsynthesized"

            limitations.append(
                "Research synthesis failed. Search-result snippets "
                "are retained as candidate information only and "
                "must not be treated as verified article evidence."
            )

            limitations.append(
                f"{len(verified_sources)} source(s) had verified "
                "full-page content available for potential "
                "evidence extraction."
            )

    research_brief = {
        "research_area": research_area,
        "objective": objective,
        "assigned_task": assigned_task,
        "research_questions": research_questions,
        "required_sources": required_sources,
        "findings": findings,
        "research_summary": research_summary,
        "sources": sources,
        "evidence_status": evidence_status,
        "limitations": limitations
    }

    return {
        "research_results": [research_brief],
        "errors": []
    }
