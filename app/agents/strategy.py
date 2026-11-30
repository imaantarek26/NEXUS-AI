
from app.graph.state import NexusState


RECOMMENDATION_RULES = {
    "late delivery": {
        "priority": "high",
        "actions": [
            "Review delivery routes and identify recurring delays.",
            "Monitor delivery partner performance using operational KPIs.",
            "Introduce real-time shipment tracking and customer notifications.",
            "Set measurable delivery service-level targets."
        ],
        "reasoning": (
            "Late deliveries can reduce customer satisfaction "
            "and damage business reliability."
        )
    },
    "damaged product": {
        "priority": "high",
        "actions": [
            "Review packaging and product handling procedures.",
            "Introduce quality inspections before dispatch.",
            "Review warehouse storage and transportation conditions.",
            "Track product damage rates across delivery stages."
        ],
        "reasoning": (
            "Product damage can increase replacement costs "
            "and reduce customer trust."
        )
    },
    "poor customer service": {
        "priority": "medium",
        "actions": [
            "Provide customer service training.",
            "Establish measurable response-time targets.",
            "Collect customer feedback and monitor satisfaction.",
            "Introduce a clear complaint escalation process."
        ],
        "reasoning": (
            "Improving service quality can strengthen "
            "customer satisfaction and retention."
        )
    }
}


def generate_recommendations(
    category_distribution: list,
    sentiment_analysis: dict = None,
    trend_analysis: dict = None,
    category_trend_analysis: dict = None,
    recurring_pattern_analysis: dict = None
) -> list:
    """Generate recommendations using frequency, sentiment,
    overall trends, category trends, and recurring complaint patterns.
    """

    sentiment_analysis = sentiment_analysis or {}
    trend_analysis = trend_analysis or {}
    category_trend_analysis = category_trend_analysis or {}
    recurring_pattern_analysis = recurring_pattern_analysis or {}

    recommendations = []

    negative_by_category = {}

    for item in sentiment_analysis.get(
        "sentiment_by_category", []
    ):
        if item.get("sentiment") == "negative":
            category = item.get("category", "").strip().lower()

            negative_by_category[category] = (
                negative_by_category.get(category, 0)
                + item.get("count", 0)
            )

    sentiment_total = sentiment_analysis.get(
        "analyzed_complaints", 0
    )

    negative_total = sum(negative_by_category.values())

    negative_percentage = (
        (negative_total / sentiment_total) * 100
        if sentiment_total else 0
    )

    trend_direction = trend_analysis.get(
        "trend_direction", "unavailable"
    )

    # Build category-level trend lookup.
    category_trends = {
        item.get("category", "").strip().lower(): item
        for item in category_trend_analysis.get(
            "category_trends", []
        )
    }

    # Associate recurring patterns with their categories.
    recurring_by_category = {}

    for pattern in recurring_pattern_analysis.get(
        "recurring_patterns", []
    ):
        for related_category in pattern.get(
            "related_categories", []
        ):
            category = related_category.get(
                "category", ""
            ).strip().lower()

            if category:
                recurring_by_category.setdefault(
                    category, []
                ).append(pattern["pattern"])

    # Associate emerging issues with their categories.
    emerging_by_category = {}

    for issue in recurring_pattern_analysis.get(
        "emerging_issues", []
    ):
        for related_category in issue.get(
            "related_categories", []
        ):
            category = related_category.strip().lower()

            if category:
                emerging_by_category.setdefault(
                    category, []
                ).append(issue["pattern"])

    for item in category_distribution:

        category = item["category"]
        normalized_category = category.strip().lower()

        rule = RECOMMENDATION_RULES.get(
            normalized_category,
            {
                "priority": "medium",
                "actions": [
                    "Investigate the underlying cause of this issue.",
                    "Review existing operational procedures.",
                    "Develop corrective actions and assign responsibility.",
                    "Monitor the issue using measurable performance indicators."
                ],
                "reasoning": (
                    "This issue requires further investigation "
                    "to identify its business impact."
                )
            }
        )

        priority = rule["priority"]
        actions = list(rule["actions"])
        reasoning = rule["reasoning"]

        category_negative = negative_by_category.get(
            normalized_category, 0
        )

        category_sentiment_percentage = (
            (category_negative / item["count"]) * 100
            if item["count"] else 0
        )

        # Category-specific trend information.
        category_trend = category_trends.get(
            normalized_category, {}
        )

        category_direction = category_trend.get(
            "trend_direction", "unavailable"
        )

        is_high_volume = category_trend.get(
            "is_high_volume", False
        )

        # Negative sentiment risk.
        if (
            sentiment_analysis.get("status") == "completed"
            and category_sentiment_percentage >= 50
        ):
            priority = "high"

            actions.insert(
                0,
                "Prioritize this issue because customer feedback "
                "shows substantial negative sentiment."
            )

            reasoning += (
                f" Negative sentiment was identified in "
                f"{round(category_sentiment_percentage, 2)}% "
                "of analyzed complaints in this category."
            )

        # Category-specific increasing trend.
        if category_direction == "increasing":

            priority = "high"

            actions.insert(
                0,
                "Investigate the increasing complaint volume "
                "in this specific category."
            )

            reasoning += (
                " This category shows an increasing monthly "
                "complaint trend and requires investigation."
            )

        elif category_direction == "decreasing":

            actions.append(
                "Continue monitoring this category to ensure "
                "the complaint reduction is sustained."
            )

            reasoning += (
                " This category shows a decreasing monthly "
                "complaint trend."
            )

        # Consistently high-volume category.
        if is_high_volume:

            if priority == "medium":
                priority = "high"

            actions.insert(
                0,
                "Review this consistently high-volume category "
                "and establish a targeted improvement plan."
            )

            reasoning += (
                " This category has consistently high complaint "
                "volume across the observed months."
            )

        # Overall complaint trend.
        if trend_direction == "increasing":

            actions.append(
                "Investigate the latest increase in overall complaint "
                "volume and determine whether this issue contributes to it."
            )

            reasoning += (
                " Overall complaint volume increased in the latest "
                "observed month."
            )

            if priority == "medium":
                priority = "high"

        elif trend_direction == "decreasing":

            actions.append(
                "Continue monitoring this issue to ensure the "
                "overall complaint reduction is sustained."
            )

        # Recurring complaint patterns.
        recurring_patterns = recurring_by_category.get(
            normalized_category, []
        )

        if recurring_patterns:

            unique_patterns = list(dict.fromkeys(recurring_patterns))

            actions.append(
                "Investigate recurring customer complaint patterns: "
                + ", ".join(unique_patterns[:5])
                + "."
            )

            reasoning += (
                " Repeated complaint patterns indicate recurring "
                "customer pain points that warrant investigation."
            )

        # Emerging issues.
        emerging_patterns = emerging_by_category.get(
            normalized_category, []
        )

        if emerging_patterns:

            unique_emerging = list(
                dict.fromkeys(emerging_patterns)
            )

            priority = "high"

            actions.insert(
                0,
                "Investigate emerging complaint topics immediately: "
                + ", ".join(unique_emerging[:5])
                + "."
            )

            reasoning += (
                " Emerging complaint patterns have been detected "
                "in this category and may indicate developing "
                "operational issues."
            )

        # Remove duplicate actions while preserving order.
        actions = list(dict.fromkeys(actions))

        recommendations.append({
            "issue": category,
            "priority": priority,
            "frequency": item["count"],
            "percentage": item["percentage"],
            "recommended_actions": actions,
            "reasoning": reasoning,
            "negative_sentiment_count": category_negative,
            "negative_sentiment_percentage": round(
                category_sentiment_percentage, 2
            ),
            "trend_direction": trend_direction,
            "category_trend_direction": category_direction,
            "is_high_volume": bool(is_high_volume),
            "recurring_patterns": list(
                dict.fromkeys(recurring_patterns)
            ),
            "emerging_issues": list(
                dict.fromkeys(emerging_patterns)
            )
        })

    priority_order = {
        "high": 0,
        "medium": 1,
        "low": 2
    }

    recommendations.sort(
        key=lambda item: (
            priority_order.get(item["priority"], 3),
            -item["frequency"]
        )
    )

    return recommendations


def generate_strategic_summary(
    recommendations: list,
    sentiment_analysis: dict = None,
    trend_analysis: dict = None,
    research_evidence_status: str = "not_available",
    category_trend_analysis: dict = None,
    recurring_pattern_analysis: dict = None
) -> str:
    """Generate a management-level summary from analytical findings."""

    sentiment_analysis = sentiment_analysis or {}
    trend_analysis = trend_analysis or {}
    category_trend_analysis = category_trend_analysis or {}
    recurring_pattern_analysis = recurring_pattern_analysis or {}

    if not recommendations:
        return (
            "No complaint categories were available. "
            "Further investigation is required."
        )

    top_issue = recommendations[0]["issue"]

    high_priority_issues = [
        item["issue"]
        for item in recommendations
        if item["priority"] == "high"
    ]

    if high_priority_issues:
        priority_text = ", ".join(high_priority_issues)
    else:
        priority_text = "No high-priority issues were identified"

    summary = (
        f"The primary business concern is {top_issue}. "
        f"Immediate corrective action should focus on high-priority "
        f"issues: {priority_text}. "
    )

    if sentiment_analysis.get("status") == "completed":

        negative_percentage = next(
            (
                item["percentage"]
                for item in sentiment_analysis.get(
                    "sentiment_distribution", []
                )
                if item["sentiment"] == "negative"
            ),
            0
        )

        summary += (
            f"Overall negative customer sentiment is "
            f"{negative_percentage}%. "
        )

    if trend_analysis.get("status") == "completed":

        summary += (
            f"Overall complaint volume trend is "
            f"{trend_analysis.get('trend_direction', 'unavailable')}. "
        )

    if category_trend_analysis.get("status") == "completed":

        increasing = category_trend_analysis.get(
            "increasing_categories", []
        )

        high_volume = category_trend_analysis.get(
            "high_volume_categories", []
        )

        if increasing:
            summary += (
                "Increasing complaint categories include "
                + ", ".join(increasing)
                + ". "
            )

        if high_volume:
            summary += (
                "Consistently high-volume categories include "
                + ", ".join(high_volume)
                + ". "
            )

    if recurring_pattern_analysis.get("status") == "completed":

        emerging = recurring_pattern_analysis.get(
            "emerging_issues", []
        )

        recurring = recurring_pattern_analysis.get(
            "recurring_patterns", []
        )

        if emerging:
            emerging_names = [
                item["pattern"]
                for item in emerging[:5]
            ]

            summary += (
                "Emerging complaint topics requiring investigation include "
                + ", ".join(emerging_names)
                + ". "
            )

        if recurring:
            recurring_names = [
                item["pattern"]
                for item in recurring[:5]
            ]

            summary += (
                "Frequently recurring complaint patterns include "
                + ", ".join(recurring_names)
                + ". "
            )

    summary += (
        "Management should monitor corrective actions through "
        "measurable operational KPIs."
    )

    return summary


def strategy_agent(state: NexusState) -> dict:
    """Generate business recommendations from analytical and research findings."""

    analysis_results = state.get("analysis_results", {})

    analysis = analysis_results.get("analysis", {})

    category_distribution = analysis.get(
        "category_distribution",
        []
    )

    if not category_distribution:
        raise ValueError(
            "Strategy agent requires a valid complaint category analysis."
        )

    sentiment_analysis = analysis_results.get(
        "sentiment_analysis", {}
    )

    trend_analysis = analysis_results.get(
        "trend_analysis", {}
    )

    category_trend_analysis = analysis_results.get(
        "category_trend_analysis", {}
    )

    recurring_pattern_analysis = analysis_results.get(
        "recurring_pattern_analysis", {}
    )

    recommendations = generate_recommendations(
        category_distribution,
        sentiment_analysis,
        trend_analysis,
        category_trend_analysis,
        recurring_pattern_analysis
    )

    research_results = state.get("research_results", [])

    research_evidence_status = (
        research_results[0].get(
            "evidence_status", "not_available"
        )
        if research_results
        else "not_available"
    )

    strategic_summary = generate_strategic_summary(
        recommendations,
        sentiment_analysis,
        trend_analysis,
        research_evidence_status,
        category_trend_analysis,
        recurring_pattern_analysis
    )

    strategy_results = {
        "strategic_summary": strategic_summary,
        "recommendations": recommendations,
        "research_evidence_status": research_evidence_status,
        "recommendation_basis": (
            "complaint_frequency_sentiment_overall_trends_"
            "category_trends_recurring_patterns_and_research_context"
        ),
        "sentiment_analysis_status": sentiment_analysis.get(
            "status", "not_available"
        ),
        "trend_analysis_status": trend_analysis.get(
            "status", "not_available"
        ),
        "category_trend_analysis_status": category_trend_analysis.get(
            "status", "not_available"
        ),
        "recurring_pattern_analysis_status": recurring_pattern_analysis.get(
            "status", "not_available"
        ),
        "limitations": [
            "Recommendations combine predefined business rules with available analytical findings.",
            "Sentiment analysis uses a predefined word lexicon and may misinterpret context or sarcasm.",
            "Overall monthly complaint trends do not establish root causes.",
            "Category trends compare the latest two observed calendar months.",
            "Recurring patterns use keyword and two-word phrase matching rather than semantic understanding.",
            "Emerging issues indicate possible increases in complaint topics, not confirmed root causes.",
            "Research findings provide context but do not independently verify the causes of individual complaints.",
            "Financial impact has not been calculated."
        ]
    }

    return {
        "recommendations": strategy_results,
        "errors": []
    }
