
import pytest

from app.agents.reporting import reporting_agent


def build_reporting_state():
    """Build a representative state containing Phase 5 analytics."""

    return {
        "objective": (
            "Analyze customer complaints and recommend improvements."
        ),
        "verification_result": {
            "status": "passed",
            "issues": [],
            "total_checks": 5,
            "recommendations_verified": 1,
            "analysis_categories_verified": 3,
            "checks_performed": [
                "Analysis availability",
                "Recommendation validation",
                "Sentiment validation",
            ],
        },
        "research_results": [],
        "analysis_results": {
            "status": "completed",
            "dataset_summary": {
                "total_complaints": 5,
                "original_rows": 5,
                "rows_after_cleaning": 5,
                "duplicates_detected": 0,
                "duplicates_removed": 0,
            },
            "analysis": {
                "total_complaints": 5,
                "unique_categories": 1,
                "top_three_categories": [
                    {
                        "category": "Delivery",
                        "count": 3,
                        "percentage": 60.0,
                    }
                ],
                "category_distribution": [
                    {
                        "category": "Delivery",
                        "count": 3,
                        "percentage": 60.0,
                    }
                ],
                "top_three_percentage": 60.0,
            },
            "sentiment_analysis": {
                "status": "completed",
                "analyzed_complaints": 5,
                "average_sentiment_score": -0.35,
                "sentiment_distribution": [
                    {
                        "sentiment": "negative",
                        "count": 3,
                        "percentage": 60.0,
                    }
                ],
                "severity_distribution": [
                    {
                        "severity": "severe",
                        "count": 2,
                        "percentage": 40.0,
                    }
                ],
                "emotion_distribution": [
                    {
                        "emotion": "frustration",
                        "count": 2,
                        "percentage": 40.0,
                    }
                ],
                "category_sentiment_risk": [
                    {
                        "category": "Delivery",
                        "total_complaints": 3,
                        "negative_complaints": 2,
                        "negative_percentage": 66.67,
                        "average_negative_score": -0.6,
                        "severe_complaints": 1,
                    }
                ],
                "confidence_distribution": [
                    {
                        "confidence": "high",
                        "count": 4,
                        "percentage": 80.0,
                    }
                ],
                "limitations": [],
            },
            "trend_analysis": {
                "status": "completed",
                "trend_direction": "increasing",
                "total_dated_complaints": 5,
                "monthly_trend": [
                    {
                        "month": "2026-10",
                        "complaints": 2,
                        "change_percentage": 0.0,
                    },
                    {
                        "month": "2026-11",
                        "complaints": 3,
                        "change_percentage": 50.0,
                    },
                ],
                "limitations": [],
            },
            "category_trend_analysis": {
                "status": "completed",
                "total_categories": 1,
                "total_months": 2,
                "increasing_categories": ["Delivery"],
                "decreasing_categories": [],
                "stable_categories": [],
                "high_volume_categories": ["Delivery"],
                "category_trends": [
                    {
                        "category": "Delivery",
                        "total_complaints": 3,
                        "average_monthly_complaints": 1.5,
                        "trend_direction": "increasing",
                        "monthly_trend": [],
                        "high_volume_months": 2,
                        "high_volume_percentage": 100.0,
                        "is_high_volume": True,
                    }
                ],
                "limitations": [],
            },
            "recurring_pattern_analysis": {
                "status": "completed",
                "total_analyzed_complaints": 5,
                "total_unique_patterns": 1,
                "recurring_patterns": [
                    {
                        "pattern": "late delivery",
                        "complaint_count": 3,
                        "percentage": 60.0,
                        "related_categories": [
                            {
                                "category": "Delivery",
                                "count": 3,
                            }
                        ],
                    }
                ],
                "emerging_issues": [
                    {
                        "pattern": "delayed shipment",
                        "previous_month": "2026-10",
                        "previous_month_count": 1,
                        "latest_month": "2026-11",
                        "latest_month_count": 3,
                        "change_percentage": 200.0,
                        "related_categories": ["Delivery"],
                    }
                ],
                "latest_month": "2026-11",
                "previous_month": "2026-10",
                "limitations": [],
            },
            "insights": [
                "Delivery complaints are increasing.",
            ],
        },
        "recommendations": {
            "status": "completed",
            "strategic_summary": (
                "Delivery complaints require immediate attention."
            ),
            "recommendations": [
                {
                    "issue": "Delivery",
                    "priority": "high",
                    "frequency": 3,
                    "percentage": 60.0,
                    "negative_sentiment_count": 2,
                    "negative_sentiment_percentage": 66.67,
                    "trend_direction": "increasing",
                    "category_trend_direction": "increasing",
                    "is_high_volume": True,
                    "recurring_patterns": ["late delivery"],
                    "emerging_issues": ["delayed shipment"],
                    "reasoning": (
                        "Delivery complaints are increasing."
                    ),
                    "recommended_actions": [
                        "Review delivery routes.",
                    ],
                }
            ],
            "limitations": [],
        },
    }


def test_reporting_agent_generates_completed_report():
    state = build_reporting_state()

    result = reporting_agent(state)

    assert result["status"] == "completed"
    assert result["errors"] == []
    assert isinstance(result["final_report"], str)
    assert len(result["final_report"]) > 0


def test_reporting_agent_includes_advanced_sentiment_analysis():
    state = build_reporting_state()

    result = reporting_agent(state)
    report = result["final_report"]

    assert "Advanced Sentiment Analytics" in report
    assert "Frustration" in report
    assert "66.67%" in report
    assert "Negative Sentiment Severity" in report
    assert "Category-Level Sentiment Risk" in report


def test_reporting_agent_includes_category_trends():
    state = build_reporting_state()

    result = reporting_agent(state)
    report = result["final_report"]

    assert "Category-Level Trend Analysis" in report
    assert "Delivery" in report
    assert "Increasing" in report
    assert "High-Volume Categories" in report


def test_reporting_agent_includes_recurring_and_emerging_issues():
    state = build_reporting_state()

    result = reporting_agent(state)
    report = result["final_report"]

    assert "Recurring Patterns and Emerging Issues" in report
    assert "late delivery" in report
    assert "delayed shipment" in report
    assert "200.0%" in report


def test_reporting_agent_includes_enhanced_recommendations():
    state = build_reporting_state()

    result = reporting_agent(state)
    report = result["final_report"]

    assert "Strategic Recommendations" in report
    assert "Review delivery routes" in report
    assert "HIGH" in report
    assert "increasing" in report.lower()


def test_reporting_agent_rejects_unverified_results():
    state = build_reporting_state()

    state["verification_result"]["status"] = "failed"

    with pytest.raises(
        ValueError,
        match="verification did not pass",
    ):
        reporting_agent(state)
