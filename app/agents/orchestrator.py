
import json
import re
import os
from app.graph.state import NexusState
from app.llm import generate_response


ALLOWED_AGENTS = {
    "research",
    "analyst",
    "strategy",
    "reporting"
}


def create_fallback_plan(objective: str) -> list[dict]:
    """
    Create a basic execution plan when Gemini is unavailable.
    """

    objective_lower = objective.lower()
    plan = []

    # Research-related objectives
    research_keywords = [
        "research",
        "market",
        "competitor",
        "industry",
        "expansion",
        "customer",
        "business",
        "trend"
    ]

    if any(word in objective_lower for word in research_keywords):
        plan.append({
            "agent": "research",
            "task": (
                f"Identify relevant information, context, "
                f"and supporting sources for: {objective}"
            )
        })

    # Data analysis-related objectives
    analysis_keywords = [
        "analyze",
        "analysis",
        "complaint",
        "data",
        "sales",
        "performance",
        "identify",
        "pattern",
        "issue"
    ]

    if any(word in objective_lower for word in analysis_keywords):
        plan.append({
            "agent": "analyst",
            "task": (
                f"Analyze available business data relevant to: "
                f"{objective}"
            )
        })

    # Strategy-related objectives
    strategy_keywords = [
        "strategy",
        "recommend",
        "recommendation",
        "solution",
        "improve",
        "growth",
        "expansion",
        "decision"
    ]

    if any(word in objective_lower for word in strategy_keywords):
        plan.append({
            "agent": "strategy",
            "task": (
                f"Develop actionable business recommendations "
                f"for: {objective}"
            )
        })

    # Ensure at least one specialist agent is selected.
    if not plan:
        plan.append({
            "agent": "research",
            "task": (
                f"Examine the business objective and identify "
                f"relevant information: {objective}"
            )
        })

    # Reporting is always the final task.
    plan.append({
        "agent": "reporting",
        "task": "Prepare a structured executive business report."
    })

    return plan


def validate_plan(plan: list) -> list[dict]:
    """
    Validate and normalize the execution plan.
    """

    if not isinstance(plan, list) or not plan:
        raise ValueError(
            "Gemini returned an empty or invalid plan."
        )

    validated_plan = []

    for item in plan:
        if not isinstance(item, dict):
            raise ValueError(
                "Invalid task format in execution plan."
            )

        agent = item.get("agent")
        task = item.get("task")

        if agent not in ALLOWED_AGENTS:
            raise ValueError(
                f"Unknown agent: {agent}"
            )

        if not isinstance(task, str) or not task.strip():
            raise ValueError(
                "Agent task description is missing."
            )

        if agent != "reporting":
            validated_plan.append({
                "agent": agent,
                "task": task.strip()
            })

    validated_plan.append({
        "agent": "reporting",
        "task": "Prepare a structured executive business report."
    })

    return validated_plan


def orchestrator_agent(state: NexusState) -> dict:
    """
    Understand a business objective and generate
    a multi-agent execution plan.

    Gemini is the primary planner.
    Rule-based planning is the fallback.
    """

    objective = state.get("objective", "").strip()

    if not objective:
        return {
            "plan": [],
            "status": "failed",
            "errors": ["No business objective provided."]
        }

    prompt = f"""
You are the intelligent Orchestrator of NEXUS AI,
a Multi-Agent Business Operations Intelligence System.

Your responsibility is to understand business objectives
and create an appropriate execution plan.

Available agents:

1. research
   Gathers relevant context and supporting information.

2. analyst
   Analyzes available business data and identifies patterns.

3. strategy
   Develops actionable business recommendations.

4. reporting
   Prepares a structured executive report.

Instructions:

- Understand the user's actual business objective.
- Select only the agents relevant to the objective.
- Define a specific task for each selected agent.
- Include reporting as the final agent.
- Do not invent data or claim that analysis has already happened.
- Return valid JSON only. Do not use Markdown.

Required JSON format:

{{
    "plan": [
        {{
            "agent": "research",
            "task": "Specific task description"
        }},
        {{
            "agent": "analyst",
            "task": "Specific task description"
        }},
        {{
            "agent": "reporting",
            "task": "Prepare the executive report"
        }}
    ]
}}

Business objective:
{objective}
"""
    # Offline mode: skip Gemini and use the fallback planner.
    if os.getenv("NEXUS_AI_OFFLINE_MODE", "false").lower() == "true":
        return {
            "plan": create_fallback_plan(objective),
            "status": "planned",
            "errors": [
                "Offline mode enabled; rule-based fallback used."
            ]
        }
    try:
        # Primary planning: Gemini
        response = generate_response(prompt)

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip(),
            flags=re.IGNORECASE
        )

        result = json.loads(response)

        plan = validate_plan(
            result.get("plan")
        )

        return {
            "plan": plan,
            "status": "planned",
            "errors": []
        }

    except Exception as error:
        # Fallback planning when Gemini is unavailable.
        fallback_plan = create_fallback_plan(objective)

        return {
            "plan": fallback_plan,
            "status": "planned",
            "errors": [
                f"Gemini unavailable; rule-based fallback used: {error}"
            ]
        }
