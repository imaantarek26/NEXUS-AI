
import pandas as pd
import pytest

from app.agents.analyst import (
    clean_complaints_data,
    classify_sentiment,
    analyze_complaints,
    analyze_sentiment,
    analyze_complaint_trends,
    get_sentiment_metrics,
    classify_sentiment_severity,
    detect_emotions,
    analyze_category_trends,
    detect_recurring_patterns,
    analyst_agent
)


def test_cleaning_preserves_repeated_complaints():
    dataframe = pd.DataFrame({
        " Category ": [" Delivery ", "Delivery"],
        "Description": [" Late ", "Late"]
    })

    cleaned, summary = clean_complaints_data(dataframe)

    assert "category" in cleaned.columns
    assert len(cleaned) == 2
    assert summary["duplicates_detected"] == 1
    assert summary["duplicates_removed"] == 0


def test_category_analysis():
    dataframe = pd.DataFrame({
        "category": [
            "Delivery",
            "Delivery",
            "Damaged Product"
        ]
    })

    result = analyze_complaints(dataframe)

    assert result["total_complaints"] == 3
    assert result["category_distribution"][0]["category"] == "Delivery"
    assert result["category_distribution"][0]["count"] == 2


def test_sentiment_classification():
    assert classify_sentiment("Excellent and helpful service") == "positive"
    assert classify_sentiment("Terrible and disappointing experience") == "negative"
    assert classify_sentiment("The order was received") == "neutral"
    assert classify_sentiment("The service was not good") == "negative"


def test_sentiment_analysis():
    dataframe = pd.DataFrame({
        "category": ["Delivery", "Delivery", "Support"],
        "complaint_text": [
            "Excellent service",
            "Terrible delayed delivery",
            "Helpful and friendly staff"
        ]
    })

    result = analyze_sentiment(dataframe)

    assert result["status"] == "completed"
    assert result["analyzed_complaints"] == 3
    assert len(result["sentiment_distribution"]) == 3
    assert len(result["sentiment_by_category"]) > 0


def test_sentiment_unavailable_without_text():
    dataframe = pd.DataFrame({
        "category": ["Delivery"]
    })

    result = analyze_sentiment(dataframe)

    assert result["status"] == "unavailable"


def test_monthly_trend_analysis():
    dataframe = pd.DataFrame({
        "complaint_date": [
            "2026-01-05",
            "2026-01-12",
            "2026-02-03",
            "2026-02-18",
            "2026-02-20"
        ]
    })

    result = analyze_complaint_trends(dataframe)

    assert result["status"] == "completed"
    assert result["trend_direction"] == "increasing"
    assert result["monthly_trend"][-1]["complaints"] == 3


def test_trend_unavailable_without_date():
    dataframe = pd.DataFrame({
        "category": ["Delivery"]
    })

    result = analyze_complaint_trends(dataframe)

    assert result["status"] == "unavailable"


def test_analyst_agent_integrates_all_analyses():
    state = {
        "complaints_data": [
            {
                "category": "Delivery",
                "complaint_text": "Terrible delayed delivery",
                "complaint_date": "2026-01-05"
            },
            {
                "category": "Delivery",
                "complaint_text": "Excellent resolution",
                "complaint_date": "2026-02-05"
            },
            {
                "category": "Support",
                "complaint_text": "Poor and rude service",
                "complaint_date": "2026-02-10"
            }
        ]
    }

    result = analyst_agent(state)

    analysis_results = result["analysis_results"]

    assert analysis_results["analysis_status"] == "completed"
    assert analysis_results["sentiment_analysis"]["status"] == "completed"
    assert analysis_results["trend_analysis"]["status"] == "completed"
    assert len(analysis_results["insights"]) > 0
    assert result["errors"] == []


def test_empty_dataset_rejected():
    with pytest.raises(ValueError):
        analyst_agent({"complaints_data": []})

def test_sentiment_metrics_positive():
    result = get_sentiment_metrics(
        "The service was excellent and helpful"
    )

    assert result["sentiment"] == "positive"
    assert result["sentiment_score"] > 0
    assert result["positive_matches"] == 2
    assert result["negative_matches"] == 0
    assert result["confidence"] in ["high", "medium", "low"]


def test_sentiment_metrics_negative():
    result = get_sentiment_metrics(
        "The delivery was late and damaged"
    )

    assert result["sentiment"] == "negative"
    assert result["sentiment_score"] < 0
    assert result["negative_matches"] == 2
    assert result["positive_matches"] == 0


def test_sentiment_metrics_handles_negation():
    result = get_sentiment_metrics(
        "The service was not good"
    )

    assert result["sentiment"] == "negative"
    assert result["sentiment_score"] < 0
    assert result["negative_matches"] >= 1


def test_sentiment_severity_classification():
    mild = {
        "sentiment": "negative",
        "negative_matches": 1,
        "sentiment_score": -0.25
    }

    moderate = {
        "sentiment": "negative",
        "negative_matches": 2,
        "sentiment_score": -0.50
    }

    severe = {
        "sentiment": "negative",
        "negative_matches": 3,
        "sentiment_score": -1.0
    }

    positive = {
        "sentiment": "positive",
        "negative_matches": 0,
        "sentiment_score": 1.0
    }

    assert classify_sentiment_severity(mild) == "mild"
    assert classify_sentiment_severity(moderate) == "moderate"
    assert classify_sentiment_severity(severe) == "severe"
    assert classify_sentiment_severity(positive) == "not_applicable"


def test_emotion_detection():
    result = detect_emotions(
        "I am angry and frustrated with this disappointing service"
    )

    assert "anger" in result
    assert "frustration" in result
    assert "disappointment" in result


def test_sentiment_analysis_includes_advanced_metrics():
    dataframe = pd.DataFrame({
        "category": ["Delivery", "Delivery", "Support"],
        "complaint_text": [
            "The delivery was late and damaged",
            "The service was excellent and helpful",
            "I am angry and frustrated with the support"
        ]
    })

    result = analyze_sentiment(dataframe)

    assert "average_sentiment_score" in result
    assert "severity_distribution" in result
    assert "emotion_distribution" in result
    assert "category_sentiment_risk" in result
    assert "confidence_distribution" in result

    assert -1 <= result["average_sentiment_score"] <= 1
    assert len(result["category_sentiment_risk"]) > 0


def test_category_sentiment_risk_identifies_high_risk_category():
    dataframe = pd.DataFrame({
        "category": [
            "Delivery",
            "Delivery",
            "Delivery",
            "Product"
        ],
        "complaint_text": [
            "The delivery was late and damaged",
            "The product quality was poor and terrible",
            "The delivery was excellent and helpful",
            "The product was excellent and helpful"
        ]
    })

    result = analyze_sentiment(dataframe)

    risks = result["category_sentiment_risk"]

    assert len(risks) == 2
    assert risks[0]["category"] == "Delivery"
    assert risks[0]["negative_complaints"] == 2
    assert risks[0]["negative_percentage"] > 60


def test_category_trend_analysis():
    dataframe = pd.DataFrame({
        "category": [
            "Delivery", "Delivery", "Delivery",
            "Delivery", "Delivery", "Delivery",
            "Support", "Support"
        ],
        "complaint_date": [
            "2026-01-05",
            "2026-02-05",
            "2026-02-10",
            "2026-03-05",
            "2026-03-10",
            "2026-03-15",
            "2026-01-10",
            "2026-02-10"
        ]
    })

    result = analyze_category_trends(dataframe)

    assert result["status"] == "completed"
    assert result["total_categories"] == 2
    assert result["total_months"] == 3

    delivery = next(
        item for item in result["category_trends"]
        if item["category"] == "Delivery"
    )

    assert delivery["total_complaints"] == 6
    assert delivery["trend_direction"] == "increasing"
    assert delivery["monthly_trend"][-1]["complaints"] == 3


def test_category_trend_detects_decreasing_category():
    dataframe = pd.DataFrame({
        "category": ["Delivery"] * 6,
        "complaint_date": [
            "2026-01-05",
            "2026-01-10",
            "2026-01-15",
            "2026-02-05",
            "2026-02-10",
            "2026-03-05"
        ]
    })

    result = analyze_category_trends(dataframe)

    assert result["decreasing_categories"] == ["Delivery"]


        
    

    result = analyze_category_trends(dataframe)

    assert result["decreasing_categories"] == ["Delivery"]


def test_category_trend_handles_missing_months():
    dataframe = pd.DataFrame({
        "category": ["Delivery", "Delivery"],
        "complaint_date": [
            "2026-01-05",
            "2026-03-05"
        ]
    })

    result = analyze_category_trends(dataframe)

    delivery = result["category_trends"][0]

    assert len(delivery["monthly_trend"]) == 3
    assert delivery["monthly_trend"][1]["complaints"] == 0


def test_category_trend_unavailable_without_required_columns():
    dataframe = pd.DataFrame({
        "category": ["Delivery"]
    })

    result = analyze_category_trends(dataframe)

    assert result["status"] == "unavailable"


def test_category_trend_integration_with_analyst_agent():
    state = {
        "complaints_data": [
            {
                "category": "Delivery",
                "complaint_text": "Late delivery",
                "complaint_date": "2026-01-05"
            },
            {
                "category": "Delivery",
                "complaint_text": "Damaged package",
                "complaint_date": "2026-02-05"
            }
        ]
    }

    result = analyst_agent(state)

    assert (
        result["analysis_results"]["category_trend_analysis"]["status"]
        == "completed"
    )


def test_detect_recurring_complaint_patterns():
    dataframe = pd.DataFrame({
        "complaint_text": [
            "Payment failure caused a delay",
            "Payment failure happened again",
            "Payment failure was reported"
        ],
        "category": [
            "Billing",
            "Billing",
            "Payments"
        ]
    })

    result = detect_recurring_patterns(dataframe)

    assert result["status"] == "completed"
    assert result["total_analyzed_complaints"] == 3

    payment_pattern = next(
        item for item in result["recurring_patterns"]
        if item["pattern"] == "payment failure"
    )

    assert payment_pattern["complaint_count"] == 3
    assert payment_pattern["percentage"] == 100.0


def test_recurring_patterns_count_each_pattern_once_per_complaint():
    dataframe = pd.DataFrame({
        "complaint_text": [
            "delivery delivery delivery delayed",
            "delivery delayed again"
        ]
    })

    result = detect_recurring_patterns(dataframe)

    delivery_pattern = next(
        item for item in result["recurring_patterns"]
        if item["pattern"] == "delivery"
    )

    assert delivery_pattern["complaint_count"] == 2


def test_detect_emerging_complaint_issue():
    dataframe = pd.DataFrame({
        "complaint_text": [
            "Payment failure reported",
            "Payment failure happened",
            "Payment failure occurred again"
        ],
        "category": [
            "Billing",
            "Billing",
            "Payments"
        ],
        "complaint_date": [
            "2026-01-05",
            "2026-02-05",
            "2026-02-10"
        ]
    })

    result = detect_recurring_patterns(dataframe)

    assert result["status"] == "completed"
    assert result["previous_month"] == "2026-01"
    assert result["latest_month"] == "2026-02"

    emerging = next(
        item for item in result["emerging_issues"]
        if item["pattern"] == "payment failure"
    )

    assert emerging["previous_month_count"] == 1
    assert emerging["latest_month_count"] == 2
    assert emerging["change_percentage"] == 100.0


def test_recurring_pattern_detection_without_text_column():
    dataframe = pd.DataFrame({
        "category": ["Billing", "Delivery"]
    })

    result = detect_recurring_patterns(dataframe)

    assert result["status"] == "unavailable"
    assert result["recurring_patterns"] == []
    assert result["emerging_issues"] == []


def test_recurring_pattern_detection_without_valid_text():
    dataframe = pd.DataFrame({
        "complaint_text": [None, "", "   "]
    })

    result = detect_recurring_patterns(dataframe)

    assert result["status"] == "unavailable"
    assert result["total_analyzed_complaints"] == 0
    assert result["recurring_patterns"] == []
