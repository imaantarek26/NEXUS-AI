
from langgraph.types import interrupt

from app.graph.state import NexusState


def approval_agent(state: NexusState) -> dict:
    """
    Pause workflow execution and request human approval
    for the generated business recommendations.
    """

    verification = state.get("verification_result", {})

    if verification.get("status") != "passed":
        raise ValueError(
            "Human approval cannot be requested before successful verification."
        )

    recommendations = state.get("recommendations", {})

    if not recommendations:
        raise ValueError(
            "No recommendations are available for approval."
        )

    # Allow approval to be bypassed when explicitly disabled.
    if not state.get("approval_required", True):
        return {
            "approval_status": "approved",
            "approval_feedback": "Approval was not required."
        }

    # Pause execution and request a human decision.
    decision = interrupt({
        "type": "human_approval",
        "message": "Please review the business recommendations.",
        "objective": state.get("objective", ""),
        "strategic_summary": recommendations.get(
            "strategic_summary", ""
        ),
        "recommendations": recommendations.get(
            "recommendations", []
        )
    })

    # Validate the human response.
    if not isinstance(decision, dict):
        raise ValueError("Invalid human approval response.")

    approved = decision.get("approved")

    if not isinstance(approved, bool):
        raise ValueError(
            "Approval response must contain a boolean 'approved' value."
        )

    feedback = str(
        decision.get("feedback", "")
    ).strip()

    return {
    "approval_status": (
        "approved" if approved else "rejected"
    ),
    "approval_feedback": feedback,
    "status": (
        "approved" if approved else "rejected"
    )
}
