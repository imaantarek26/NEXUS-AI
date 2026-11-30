
from typing import TypedDict, Any, Annotated
import operator


class NexusState(TypedDict, total=False):
    workflow_id: int
    objective: str
    plan: list[dict[str, Any]]

    research_results: list[dict[str, Any]]
    complaints_data: list[dict[str, Any]]

    analysis_results: dict[str, Any]
    recommendations: dict[str, Any]
    verification_result: dict[str, Any]

    # Human-in-the-Loop approval fields
    approval_required: bool
    approval_status: str
    approval_feedback: str

    final_report: str
    status: str

    errors: Annotated[list[str], operator.add]
