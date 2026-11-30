
from app.agents.strategy import (
    generate_recommendations,
    generate_strategic_summary,
    strategy_agent
)


def sample_categories():
    return [
        {
            "category": "Late Delivery",
            "count": 5,
            "percentage": 50.0
        },
        {
            "category": "Damaged Product",
            "count": 3,
            "percentage": 30.0
        },
        {
            "category": "Poor Customer Service",
            "count": 2,
            "percentage": 20.0
        }
    ]


def test_recommendations_without_optional_analysis():
    result = generate_recommendations(sample_categories())

    assert len(result) == 3
    assert result[0]["issue"] == "Late Delivery"
    assert result[0]["priority"] == "high"
    assert "recommended_actions" in result[0]


def test_negative_sentiment_escalates_priority():
    sentiment = {
        "status": "completed",
        "analyzed_complaints": 5,
        "sentiment_by_category": [
            {
                "category": "Poor Customer Service",
                "sentiment": "negative",
                "count": 2
            }
        ]
    }

    result = generate_recommendations(
        sample_categories(),
        sentiment
    )

    service = next(
        item for item in result
        if item["issue"] == "Poor Customer Service"
    )

    assert service["priority"] == "high"
    assert service["negative_sentiment_count"] == 2
    assert service["negative_sentiment_percentage"] == 100.0


def test_increasing_trend_escalates_medium_priority():
    trends = {
        "status": "completed",
        "trend_direction": "increasing"
    }

    result = generate_recommendations(
        sample_categories(),
        trend_analysis=trends
    )

    service = next(
        item for item in result
        if item["issue"] == "Poor Customer Service"
    )

    assert service["priority"] == "high"
    assert service["trend_direction"] == "increasing"


def test_decreasing_trend_adds_monitoring_action():
    trends = {
        "status": "completed",
        "trend_direction": "decreasing"
    }

    result = generate_recommendations(
        sample_categories(),
        trend_analysis=trends
    )

    assert any(
        "Continue monitoring" in action
        for action in result[0]["recommended_actions"]
    )


def test_strategic_summary_includes_sentiment_and_trend():
    recommendations = generate_recommendations(
        sample_categories()
    )

    sentiment = {
        "status": "completed",
        "sentiment_distribution": [
            {"sentiment": "negative", "percentage": 60.0}
        ]
    }

    trends = {
        "status": "completed",
        "trend_direction": "increasing"
    }

    summary = generate_strategic_summary(
        recommendations,
        sentiment,
        trends
    )

    assert "60.0%" in summary
    assert "increasing" in summary


def test_strategy_agent_integrates_analysis_and_research():
    state = {
        "analysis_results": {
            "analysis": {
                "category_distribution": sample_categories()
            },
            "sentiment_analysis": {
                "status": "completed",
                "analyzed_complaints": 10,
                "sentiment_distribution": [
                    {"sentiment": "negative", "percentage": 60.0}
                ],
                "sentiment_by_category": [
                    {
                        "category": "Poor Customer Service",
                        "sentiment": "negative",
                        "count": 2
                    }
                ]
            },
            "trend_analysis": {
                "status": "completed",
                "trend_direction": "increasing"
            }
        },
        "research_results": [
            {"evidence_status": "verified"}
        ]
    }

    result = strategy_agent(state)

    strategy = result["recommendations"]

    assert strategy["research_evidence_status"] == "verified"
    assert strategy["sentiment_analysis_status"] == "completed"
    assert strategy["trend_analysis_status"] == "completed"
    assert len(strategy["recommendations"]) == 3
    assert result["errors"] == []


def test_strategy_agent_rejects_missing_category_analysis():
    state = {
        "analysis_results": {
            "analysis": {
                "category_distribution": []
            }
        }
    }

    try:
        strategy_agent(state)
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_increasing_category_trend_escalates_priority():
    recommendations = generate_recommendations(
        category_distribution=[
            {
                "category": "Billing",
                "count": 5,
                "percentage": 50.0
            }
        ],
        category_trend_analysis={
            "status": "completed",
            "category_trends": [
                {
                    "category": "Billing",
                    "trend_direction": "increasing",
                    "is_high_volume": False
                }
            ]
        }
    )

    assert recommendations[0]["priority"] == "high"
    assert recommendations[0]["category_trend_direction"] == "increasing"
    assert any(
        "increasing complaint volume" in action.lower()
        for action in recommendations[0]["recommended_actions"]
    )


def test_high_volume_category_receives_targeted_action():
    recommendations = generate_recommendations(
        category_distribution=[
            {
                "category": "Billing",
                "count": 8,
                "percentage": 80.0
            }
        ],
        category_trend_analysis={
            "status": "completed",
            "category_trends": [
                {
                    "category": "Billing",
                    "trend_direction": "stable",
                    "is_high_volume": True
                }
            ]
        }
    )

    assert recommendations[0]["priority"] == "high"
    assert recommendations[0]["is_high_volume"] is True
    assert any(
        "high-volume category" in action.lower()
        for action in recommendations[0]["recommended_actions"]
    )


def test_recurring_patterns_are_included_in_recommendations():
    recommendations = generate_recommendations(
        category_distribution=[
            {
                "category": "Billing",
                "count": 5,
                "percentage": 50.0
            }
        ],
        recurring_pattern_analysis={
            "status": "completed",
            "recurring_patterns": [
                {
                    "pattern": "payment failure",
                    "related_categories": [
                        {
                            "category": "Billing",
                            "count": 3
                        }
                    ]
                }
            ]
        }
    )

    recommendation = recommendations[0]

    assert "payment failure" in recommendation["recurring_patterns"]
    assert any(
        "payment failure" in action.lower()
        for action in recommendation["recommended_actions"]
    )


def test_emerging_issues_escalate_recommendation_priority():
    recommendations = generate_recommendations(
        category_distribution=[
            {
                "category": "Billing",
                "count": 5,
                "percentage": 50.0
            }
        ],
        recurring_pattern_analysis={
            "status": "completed",
            "emerging_issues": [
                {
                    "pattern": "payment failure",
                    "related_categories": ["Billing"]
                }
            ]
        }
    )

    recommendation = recommendations[0]

    assert recommendation["priority"] == "high"
    assert "payment failure" in recommendation["emerging_issues"]
    assert any(
        "emerging complaint topics" in action.lower()
        for action in recommendation["recommended_actions"]
    )


def test_strategic_summary_includes_recurring_and_emerging_issues():
    summary = generate_strategic_summary(
        recommendations=[
            {
                "issue": "Billing",
                "priority": "high"
            }
        ],
        category_trend_analysis={
            "status": "completed",
            "increasing_categories": ["Billing"],
            "high_volume_categories": ["Billing"]
        },
        recurring_pattern_analysis={
            "status": "completed",
            "recurring_patterns": [
                {"pattern": "payment failure"}
            ],
            "emerging_issues": [
                {"pattern": "account access"}
            ]
        }
    )

    assert "Billing" in summary
    assert "payment failure" in summary
    assert "account access" in summary
    assert "Increasing complaint categories" in summary

