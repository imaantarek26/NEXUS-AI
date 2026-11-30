
from math import isfinite

from app.graph.state import NexusState


def verification_agent(state: NexusState) -> dict:
    """Verify analytical results and business recommendations safely."""

    issues = []

    # 1. Validate top-level structures
    analysis_results = state.get("analysis_results", {})

    if not isinstance(analysis_results, dict):
        analysis_results = {}
        issues.append("Analysis results must be a dictionary.")

    analysis = analysis_results.get("analysis", {})

    if not isinstance(analysis, dict):
        analysis = {}
        issues.append("Analysis data must be a dictionary.")

    recommendations_data = state.get("recommendations", {})

    if not isinstance(recommendations_data, dict):
        recommendations_data = {}
        issues.append(
            "Recommendations must be provided as a structured dictionary."
        )

    recommendations = recommendations_data.get("recommendations", [])

    if not isinstance(recommendations, list):
        recommendations = []
        issues.append("Recommendations must be provided as a list.")

    # 2. Analysis availability
    if not analysis:
        issues.append("Analysis results are missing.")

    # 3. Validate total complaints
    total_complaints = analysis.get("total_complaints", 0)

    valid_total = (
        isinstance(total_complaints, (int, float))
        and not isinstance(total_complaints, bool)
        and isfinite(total_complaints)
        and total_complaints > 0
        and float(total_complaints).is_integer()
    )

    if not valid_total:
        issues.append("Total complaint count must be a positive integer.")

    # 4. Validate category distribution
    category_distribution = analysis.get("category_distribution", [])

    if not isinstance(category_distribution, list):
        category_distribution = []
        issues.append("Category distribution must be a list.")

    category_names = []
    category_counts = []
    valid_category_items = []

    for index, item in enumerate(category_distribution):

        if not isinstance(item, dict):
            issues.append(
                f"Category entry {index + 1} must be a dictionary."
            )
            continue

        category = item.get("category")
        count = item.get("count")
        percentage = item.get("percentage")

        if not isinstance(category, str) or not category.strip():
            issues.append(
                f"Category entry {index + 1} has an invalid category name."
            )
            continue

        if (
            not isinstance(count, (int, float))
            or isinstance(count, bool)
            or not isfinite(count)
            or count < 0
            or not float(count).is_integer()
        ):
            issues.append(f"Invalid complaint count for {category}.")
            continue

        if (
            not isinstance(percentage, (int, float))
            or isinstance(percentage, bool)
            or not isfinite(percentage)
        ):
            issues.append(f"Invalid percentage for {category}.")
            continue

        category_names.append(category)
        category_counts.append(int(count))

        valid_category_items.append({
            "category": category,
            "count": int(count),
            "percentage": float(percentage)
        })

    if len(category_names) != len(set(category_names)):
        issues.append("Duplicate complaint categories were found.")

    if category_counts != sorted(category_counts, reverse=True):
        issues.append(
            "Complaint categories are not sorted by frequency."
        )

    if valid_total and sum(category_counts) != total_complaints:
        issues.append(
            "Category counts do not match total complaints."
        )

    # 5. Validate percentages
    for item in valid_category_items:

        category = item["category"]
        count = item["count"]
        percentage = item["percentage"]

        if not 0 <= percentage <= 100:
            issues.append(f"Invalid percentage for {category}.")
            continue

        if valid_total:
            expected_percentage = round(
                (count / total_complaints) * 100,
                2
            )

            if percentage != expected_percentage:
                issues.append(
                    f"Incorrect percentage for {category}."
                )

    # 6. Validate strategic summary and recommendations
    strategic_summary = recommendations_data.get("strategic_summary")

    if (
        not isinstance(strategic_summary, str)
        or not strategic_summary.strip()
    ):
        issues.append("Strategic summary is missing.")

    if not recommendations:
        issues.append("No business recommendations were generated.")

    # 7. Validate recommendation structure
    valid_priorities = {"high", "medium", "low"}
    recommended_categories = set()

    for index, recommendation in enumerate(recommendations):

        if not isinstance(recommendation, dict):
            issues.append(
                f"Recommendation {index + 1} must be a dictionary."
            )
            continue

        issue = recommendation.get("issue")

        if not isinstance(issue, str) or not issue.strip():
            issues.append(
                f"Recommendation {index + 1} has an invalid issue."
            )
            issue_label = "unknown issue"
        else:
            recommended_categories.add(issue)
            issue_label = issue

        priority = recommendation.get("priority")

        if (
            not isinstance(priority, str)
            or priority not in valid_priorities
        ):
            issues.append(f"Invalid priority for {issue_label}.")

        actions = recommendation.get("recommended_actions")

        if (
            not isinstance(actions, list)
            or not actions
            or not all(
                isinstance(action, str) and action.strip()
                for action in actions
            )
        ):
            issues.append(
                f"No valid corrective actions provided for {issue_label}."
            )

    # 8. Check category recommendation coverage
    analysis_categories = set(category_names)

    missing_recommendations = (
        analysis_categories - recommended_categories
    )

    if missing_recommendations:
        issues.append(
            "Recommendations are missing for: "
            + ", ".join(sorted(missing_recommendations))
        )

    # 9. Produce verification result
    verification_status = "passed" if not issues else "failed"

    checks_performed = [
        "Analysis availability",
        "Positive complaint totals",
        "Category distribution consistency",
        "Percentage accuracy",
        "Recommendation completeness",
        "Priority validation",
        "Corrective action availability",
        "Recommendation category coverage",
        "Input structure and data type validation"
    ]

    verification_result = {
        "status": verification_status,
        "issues": issues,
        "checks_performed": checks_performed,
        "total_checks": len(checks_performed),
        "recommendations_verified": len(recommendations),
        "analysis_categories_verified": len(category_names)
    }

    return {
        "verification_result": verification_result,
        "status": (
            "verified"
            if verification_status == "passed"
            else "failed"
        ),
        "errors": []
    }
