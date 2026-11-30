
import re

import pandas as pd

from app.graph.state import NexusState


POSITIVE_WORDS = {
    "good", "great", "excellent", "amazing", "awesome",
    "helpful", "friendly", "satisfied", "satisfaction",
    "resolved", "quick", "fast", "easy", "love",
    "perfect", "pleasant", "reliable", "improved",
    "thankful", "appreciate", "professional"
}

NEGATIVE_WORDS = {
    "bad", "poor", "terrible", "awful", "horrible",
    "angry", "disappointed", "disappointing", "unhappy",
    "unsatisfied", "unacceptable", "late", "delayed",
    "delay", "damaged", "broken", "defective", "rude",
    "slow", "waste", "failure", "failed", "problem",
    "issue", "complaint", "wrong", "missing", "lost",
    "never", "worst", "frustrating", "frustrated"
}

NEGATION_WORDS = {
    "not", "no", "never", "hardly", "without"
}

EMOTION_LEXICONS = {
    "anger": {
        "angry", "furious", "outraged", "mad",
        "annoyed", "unacceptable", "rude"
    },
    "frustration": {
        "frustrated", "frustrating", "irritating",
        "difficult", "problem", "issue", "failure"
    },
    "disappointment": {
        "disappointed", "disappointing", "unhappy",
        "unsatisfied", "poor", "worst"
    },
    "satisfaction": {
        "satisfied", "satisfaction", "happy",
        "pleased", "excellent", "perfect"
    },
    "appreciation": {
        "thankful", "appreciate", "helpful",
        "friendly", "professional", "awesome"
    }
}

TEXT_COLUMNS = [
    "complaint_text",
    "description",
    "customer_feedback",
    "feedback",
    "comment",
    "comments",
    "review",
    "message",
    "text"
]

DATE_COLUMNS = [
    "complaint_date",
    "created_at",
    "created_date",
    "submitted_at",
    "date",
    "timestamp"
]

CATEGORY_COLUMNS = [
    "category",
    "complaint_category",
    "issue",
    "complaint_type"
]


def clean_complaints_data(dataframe: pd.DataFrame):
    """Clean complaint data without removing repeated complaints."""

    original_rows = len(dataframe)

    cleaned = dataframe.copy()

    cleaned.columns = (
        cleaned.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    for column in cleaned.select_dtypes(
        include=["object", "string"]
    ).columns:
        cleaned[column] = (
            cleaned[column]
            .astype("string")
            .str.strip()
        )

    duplicate_count = int(cleaned.duplicated().sum())

    cleaning_summary = {
        "original_rows": original_rows,
        "rows_after_cleaning": len(cleaned),
        "duplicates_detected": duplicate_count,
        "duplicates_removed": 0,
        "missing_values": {
            str(column): int(count)
            for column, count in cleaned.isnull().sum().items()
        }
    }

    return cleaned, cleaning_summary


def find_column(dataframe: pd.DataFrame, candidates: list):
    """Find the first available column from a list of candidates."""

    return next(
        (
            column
            for column in candidates
            if column in dataframe.columns
        ),
        None
    )


def analyze_complaints(dataframe: pd.DataFrame) -> dict:
    """Analyze complaint categories and calculate their distribution."""

    if dataframe.empty:
        raise ValueError("The complaint dataset is empty.")

    category_column = find_column(
        dataframe,
        CATEGORY_COLUMNS
    )

    if category_column is None:
        raise ValueError(
            "No recognized complaint category column was found."
        )

    categories = (
        dataframe[category_column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    categories = categories[categories != ""]

    if categories.empty:
        raise ValueError(
            "No valid complaint categories were found."
        )

    counts = categories.value_counts()

    total_complaints = int(len(categories))

    category_analysis = [
        {
            "category": str(category),
            "count": int(count),
            "percentage": round(
                (int(count) / total_complaints) * 100,
                2
            )
        }
        for category, count in counts.items()
    ]

    top_three = category_analysis[:3]

    top_three_count = sum(
        item["count"] for item in top_three
    )

    top_three_percentage = round(
        (top_three_count / total_complaints) * 100,
        2
    )

    rare_categories = [
        item["category"]
        for item in category_analysis
        if item["count"] == 1
    ]

    return {
        "category_column": category_column,
        "total_complaints": total_complaints,
        "unique_categories": len(category_analysis),
        "category_distribution": category_analysis,
        "top_three_categories": top_three,
        "top_three_percentage": top_three_percentage,
        "rare_categories": rare_categories
    }


def get_sentiment_metrics(text: str) -> dict:
    """Calculate sentiment polarity and supporting evidence."""

    if not isinstance(text, str) or not text.strip():
        return {
            "sentiment": "neutral",
            "sentiment_score": 0.0,
            "positive_matches": 0,
            "negative_matches": 0,
            "matched_words": 0,
            "confidence": "low"
        }

    words = re.findall(r"[a-z']+", text.lower())

    positive_matches = 0
    negative_matches = 0

    for index, word in enumerate(words):

        if word in POSITIVE_WORDS:
            polarity = 1

        elif word in NEGATIVE_WORDS:
            polarity = -1

        else:
            continue

        preceding_words = words[max(0, index - 3):index]

        if any(
            negation in preceding_words
            for negation in NEGATION_WORDS
        ):
            polarity *= -1

        if polarity > 0:
            positive_matches += 1
        else:
            negative_matches += 1

    matched_words = positive_matches + negative_matches

    if matched_words == 0:
        score = 0.0
    else:
        score = (
            positive_matches - negative_matches
        ) / matched_words

    score = round(score, 3)

    if score > 0:
        sentiment = "positive"
    elif score < 0:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    if matched_words >= 2 and abs(score) >= 0.5:
        confidence = "high"
    elif matched_words >= 1 and abs(score) >= 0.25:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "sentiment": sentiment,
        "sentiment_score": score,
        "positive_matches": positive_matches,
        "negative_matches": negative_matches,
        "matched_words": matched_words,
        "confidence": confidence
    }


def classify_sentiment(text: str) -> str:
    """Preserve the existing sentiment classification interface."""

    return get_sentiment_metrics(text)["sentiment"]


def classify_sentiment_severity(metrics: dict) -> str:
    """Estimate negative sentiment severity using lexicon evidence."""

    if metrics["sentiment"] != "negative":
        return "not_applicable"

    negative_matches = metrics["negative_matches"]
    score = metrics["sentiment_score"]

    if negative_matches >= 3 or score <= -0.75:
        return "severe"

    if negative_matches >= 2 or score <= -0.5:
        return "moderate"

    return "mild"


def detect_emotions(text: str) -> list:
    """Identify emotion indicators using predefined word groups."""

    if not isinstance(text, str) or not text.strip():
        return []

    words = set(re.findall(r"[a-z']+", text.lower()))

    detected = []

    for emotion, keywords in EMOTION_LEXICONS.items():

        if words.intersection(keywords):
            detected.append(emotion)

    return detected


def analyze_sentiment(dataframe: pd.DataFrame) -> dict:
    """Perform sentiment, severity, emotion, and category-risk analysis."""

    text_column = find_column(
        dataframe,
        TEXT_COLUMNS
    )

    if text_column is None:
        return {
            "status": "unavailable",
            "method": "lexicon_based",
            "text_column": None,
            "analyzed_complaints": 0,
            "sentiment_distribution": [],
            "sentiment_by_category": [],
            "average_sentiment_score": 0.0,
            "severity_distribution": [],
            "emotion_distribution": [],
            "category_sentiment_risk": [],
            "confidence_distribution": [],
            "limitations": [
                "No recognized complaint text column was found."
            ]
        }

    category_column = find_column(
        dataframe,
        CATEGORY_COLUMNS
    )

    records = []

    for position, (_, row) in enumerate(dataframe.iterrows()):

        text = row.get(text_column)

        if pd.isna(text) or not str(text).strip():
            continue

        metrics = get_sentiment_metrics(str(text))

        severity = classify_sentiment_severity(metrics)

        emotions = detect_emotions(str(text))

        category = None

        if category_column:
            raw_category = row.get(category_column)

            if pd.notna(raw_category):
                category = str(raw_category).strip()

        records.append({
            "row_number": position + 1,
            "category": category,
            **metrics,
            "severity": severity,
            "emotions": emotions
        })

    if not records:
        return {
            "status": "unavailable",
            "method": "lexicon_based",
            "text_column": text_column,
            "analyzed_complaints": 0,
            "sentiment_distribution": [],
            "sentiment_by_category": [],
            "average_sentiment_score": 0.0,
            "severity_distribution": [],
            "emotion_distribution": [],
            "category_sentiment_risk": [],
            "confidence_distribution": [],
            "limitations": [
                "The complaint text column contains no usable text."
            ]
        }

    sentiment_data = pd.DataFrame(records)

    total = len(sentiment_data)

    sentiment_counts = sentiment_data["sentiment"].value_counts()

    distribution = [
        {
            "sentiment": sentiment,
            "count": int(sentiment_counts.get(sentiment, 0)),
            "percentage": round(
                (
                    int(sentiment_counts.get(sentiment, 0))
                    / total
                ) * 100,
                2
            )
        }
        for sentiment in ["positive", "neutral", "negative"]
    ]

    average_score = round(
        float(sentiment_data["sentiment_score"].mean()),
        3
    )

    # Sentiment by category
    sentiment_by_category = []

    categorized = sentiment_data.dropna(
        subset=["category"]
    )

    if not categorized.empty:

        grouped = (
            categorized.groupby(
                ["category", "sentiment"]
            )
            .size()
            .reset_index(name="count")
        )

        sentiment_by_category = [
            {
                "category": str(row["category"]),
                "sentiment": str(row["sentiment"]),
                "count": int(row["count"])
            }
            for _, row in grouped.iterrows()
        ]

    # Negative sentiment severity
    severity_levels = [
        "mild",
        "moderate",
        "severe"
    ]

    negative_data = sentiment_data[
        sentiment_data["sentiment"] == "negative"
    ]

    severity_counts = negative_data["severity"].value_counts()

    severity_distribution = [
        {
            "severity": level,
            "count": int(severity_counts.get(level, 0)),
            "percentage": round(
                (
                    int(severity_counts.get(level, 0))
                    / total
                ) * 100,
                2
            )
        }
        for level in severity_levels
    ]

    # Emotion indicators
    emotion_counts = {}

    for emotions in sentiment_data["emotions"]:
        for emotion in emotions:
            emotion_counts[emotion] = (
                emotion_counts.get(emotion, 0) + 1
            )

    emotion_distribution = [
        {
            "emotion": emotion,
            "count": count,
            "percentage": round(
                (count / total) * 100,
                2
            )
        }
        for emotion, count in sorted(
            emotion_counts.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]

    # Category-level negative sentiment risk
    category_sentiment_risk = []

    if not categorized.empty:

        for category, group in categorized.groupby("category"):

            category_total = len(group)

            category_negative = group[
                group["sentiment"] == "negative"
            ]

            negative_count = len(category_negative)

            negative_percentage = round(
                (negative_count / category_total) * 100,
                2
            )

            average_negative_score = (
                round(
                    float(
                        category_negative["sentiment_score"].mean()
                    ),
                    3
                )
                if negative_count
                else 0.0
            )

            severe_count = int(
                (
                    category_negative["severity"] == "severe"
                ).sum()
            )

            category_sentiment_risk.append({
                "category": str(category),
                "total_complaints": int(category_total),
                "negative_complaints": int(negative_count),
                "negative_percentage": negative_percentage,
                "average_negative_score": average_negative_score,
                "severe_complaints": severe_count
            })

        category_sentiment_risk.sort(
            key=lambda item: (
                item["negative_percentage"],
                item["severe_complaints"],
                item["negative_complaints"]
            ),
            reverse=True
        )

    # Heuristic confidence distribution
    confidence_levels = ["high", "medium", "low"]

    confidence_counts = sentiment_data["confidence"].value_counts()

    confidence_distribution = [
        {
            "confidence": level,
            "count": int(confidence_counts.get(level, 0)),
            "percentage": round(
                (
                    int(confidence_counts.get(level, 0))
                    / total
                ) * 100,
                2
            )
        }
        for level in confidence_levels
    ]

    return {
        "status": "completed",
        "method": "lexicon_based",
        "text_column": text_column,
        "analyzed_complaints": int(total),
        "sentiment_distribution": distribution,
        "sentiment_by_category": sentiment_by_category,
        "average_sentiment_score": average_score,
        "severity_distribution": severity_distribution,
        "emotion_distribution": emotion_distribution,
        "category_sentiment_risk": category_sentiment_risk,
        "confidence_distribution": confidence_distribution,
        "limitations": [
            "Sentiment scores are normalized lexicon-based estimates ranging from -1 to +1.",
            "Severity is estimated from negative word frequency and polarity.",
            "Emotion indicators are based on predefined keyword groups and may overlap.",
            "Confidence levels are heuristic indicators, not calibrated probabilities.",
            "Sarcasm, context, mixed meanings, and complex language may not be interpreted correctly."
        ]
    }


def analyze_complaint_trends(dataframe: pd.DataFrame) -> dict:
    """Analyze monthly complaint volume when date information is available."""

    date_column = find_column(
        dataframe,
        DATE_COLUMNS
    )

    if date_column is None:
        return {
            "status": "unavailable",
            "date_column": None,
            "total_dated_complaints": 0,
            "monthly_trend": [],
            "trend_direction": "unavailable",
            "limitations": [
                "No recognized date column was found."
            ]
        }

    dates = pd.to_datetime(
        dataframe[date_column],
        errors="coerce"
    )

    valid_dates = dates.dropna()

    if valid_dates.empty:
        return {
            "status": "unavailable",
            "date_column": date_column,
            "total_dated_complaints": 0,
            "monthly_trend": [],
            "trend_direction": "unavailable",
            "limitations": [
                "No valid dates were found in the date column."
            ]
        }

    monthly_counts = (
        valid_dates.dt.strftime("%Y-%m")
        .value_counts()
        .sort_index()
    )

    monthly_trend = []

    previous_count = None

    for month, count in monthly_counts.items():

        count = int(count)

        if previous_count is None or previous_count == 0:
            change_percentage = None
        else:
            change_percentage = round(
                ((count - previous_count) / previous_count) * 100,
                2
            )

        monthly_trend.append({
            "month": str(month),
            "complaints": count,
            "change_percentage": change_percentage
        })

        previous_count = count

    if len(monthly_trend) < 2:
        trend_direction = "insufficient_data"
    else:
        previous = monthly_trend[-2]["complaints"]
        latest = monthly_trend[-1]["complaints"]

        if latest > previous:
            trend_direction = "increasing"
        elif latest < previous:
            trend_direction = "decreasing"
        else:
            trend_direction = "stable"

    return {
        "status": "completed",
        "date_column": date_column,
        "total_dated_complaints": int(len(valid_dates)),
        "monthly_trend": monthly_trend,
        "trend_direction": trend_direction,
        "limitations": [
            "Trend analysis uses monthly complaint counts.",
            "A change in complaint volume does not establish its root cause."
        ]
    }


def analyze_category_trends(dataframe: pd.DataFrame) -> dict:
    """Analyze monthly complaint trends separately for each category."""

    category_column = find_column(dataframe, CATEGORY_COLUMNS)
    date_column = find_column(dataframe, DATE_COLUMNS)

    if category_column is None or date_column is None:
        return {
            "status": "unavailable",
            "category_column": category_column,
            "date_column": date_column,
            "category_trends": [],
            "increasing_categories": [],
            "decreasing_categories": [],
            "stable_categories": [],
            "high_volume_categories": [],
            "limitations": [
                "Category-level trend analysis requires both category and date columns."
            ]
        }

    working = dataframe[[category_column, date_column]].copy()

    working["category"] = (
        working[category_column]
        .astype("string")
        .str.strip()
    )

    working["date"] = pd.to_datetime(
        working[date_column],
        errors="coerce"
    )

    working = working.dropna(
        subset=["category", "date"]
    )

    working = working[
        working["category"] != ""
    ]

    if working.empty:
        return {
            "status": "unavailable",
            "category_column": category_column,
            "date_column": date_column,
            "category_trends": [],
            "increasing_categories": [],
            "decreasing_categories": [],
            "stable_categories": [],
            "high_volume_categories": [],
            "limitations": [
                "No valid category and date combinations were found."
            ]
        }

    working["month"] = working["date"].dt.to_period("M")

    all_months = pd.period_range(
        start=working["month"].min(),
        end=working["month"].max(),
        freq="M"
    )

    categories = sorted(
        working["category"].unique().tolist()
    )

    monthly_counts = (
        working.groupby(["category", "month"])
        .size()
        .unstack(fill_value=0)
        .reindex(
            index=categories,
            columns=all_months,
            fill_value=0
        )
    )

    total_months = len(all_months)
    total_categories = len(categories)

    overall_monthly_average = (
        len(working) / (total_months * total_categories)
    )

    category_trends = []

    increasing_categories = []
    decreasing_categories = []
    stable_categories = []
    high_volume_categories = []

    for category in categories:

        counts = monthly_counts.loc[category]

        total_complaints = int(counts.sum())

        monthly_trend = []

        previous_count = None

        high_volume_months = 0

        for month, raw_count in counts.items():

            count = int(raw_count)

            if previous_count is None or previous_count == 0:
                change_percentage = None
            else:
                change_percentage = round(
                    ((count - previous_count) / previous_count) * 100,
                    2
                )

            if (
                overall_monthly_average > 0
                and count >= overall_monthly_average
            ):
                high_volume_months += 1

            monthly_trend.append({
                "month": str(month),
                "complaints": count,
                "change_percentage": change_percentage
            })

            previous_count = count

        if total_months < 2:
            trend_direction = "insufficient_data"
        else:
            previous = int(counts.iloc[-2])
            latest = int(counts.iloc[-1])

            if latest > previous:
                trend_direction = "increasing"
            elif latest < previous:
                trend_direction = "decreasing"
            else:
                trend_direction = "stable"

        high_volume_percentage = round(
            (high_volume_months / total_months) * 100,
            2
        )

        is_high_volume = high_volume_percentage >= 75

        if trend_direction == "increasing":
            increasing_categories.append(category)
        elif trend_direction == "decreasing":
            decreasing_categories.append(category)
        elif trend_direction == "stable":
            stable_categories.append(category)

        if is_high_volume:
            high_volume_categories.append(category)

        category_trends.append({
            "category": category,
            "total_complaints": total_complaints,
            "average_monthly_complaints": round(
                total_complaints / total_months,
                2
            ),
            "trend_direction": trend_direction,
            "monthly_trend": monthly_trend,
            "high_volume_months": high_volume_months,
            "high_volume_percentage": high_volume_percentage,
            "is_high_volume": is_high_volume
        })

    category_trends.sort(
        key=lambda item: item["total_complaints"],
        reverse=True
    )

    return {
        "status": "completed",
        "category_column": category_column,
        "date_column": date_column,
        "total_categories": total_categories,
        "total_months": total_months,
        "overall_monthly_average_per_category": round(
            overall_monthly_average,
            2
        ),
        "category_trends": category_trends,
        "increasing_categories": increasing_categories,
        "decreasing_categories": decreasing_categories,
        "stable_categories": stable_categories,
        "high_volume_categories": high_volume_categories,
        "limitations": [
            "Category trends use monthly complaint counts.",
            "Missing months for a category are treated as zero complaints.",
            "A category is considered consistently high-volume when its monthly count meets or exceeds the overall category-month average in at least 75% of observed months.",
            "Trend direction compares only the latest two observed calendar months.",
            "Complaint volume patterns do not establish their underlying causes."
        ]
    }


def detect_recurring_patterns(
    dataframe: pd.DataFrame,
    min_frequency: int = 2,
    top_n: int = 10
) -> dict:
    """Detect recurring complaint keywords, phrases, and emerging issues."""

    text_column = find_column(dataframe, TEXT_COLUMNS)
    category_column = find_column(dataframe, CATEGORY_COLUMNS)
    date_column = find_column(dataframe, DATE_COLUMNS)

    if text_column is None:
        return {
            "status": "unavailable",
            "text_column": None,
            "date_column": date_column,
            "total_analyzed_complaints": 0,
            "recurring_patterns": [],
            "emerging_issues": [],
            "limitations": [
                "No recognized complaint text column was found."
            ]
        }

    stopwords = {
        "the", "and", "for", "are", "was", "were",
        "this", "that", "with", "from", "have", "has",
        "had", "but", "you", "your", "our", "their",
        "they", "them", "then", "than", "there", "here",
        "when", "where", "what", "which", "who", "how",
        "why", "can", "could", "would", "should", "will",
        "shall", "may", "might", "must", "also", "very",
        "just", "really", "too", "much", "many", "some",
        "any", "all", "not", "no", "yes", "its", "it's",
        "into", "onto", "about", "after", "before", "been",
        "being", "because", "while", "during", "through",
        "customer", "complaint", "complaints", "issue",
        "issues", "problem", "problems"
    }

    records = []

    for position, (_, row) in enumerate(dataframe.iterrows()):

        raw_text = row.get(text_column)

        if pd.isna(raw_text) or not str(raw_text).strip():
            continue

        words = re.findall(
            r"[a-z']+",
            str(raw_text).lower()
        )

        filtered_words = [
            word for word in words
            if len(word) >= 3 and word not in stopwords
        ]

        patterns = set(filtered_words)

        patterns.update(
            f"{filtered_words[index]} {filtered_words[index + 1]}"
            for index in range(len(filtered_words) - 1)
        )

        if not patterns:
            continue

        category = None

        if category_column:
            raw_category = row.get(category_column)

            if pd.notna(raw_category):
                category = str(raw_category).strip()

        complaint_date = None

        if date_column:
            parsed_date = pd.to_datetime(
                row.get(date_column),
                errors="coerce"
            )

            if pd.notna(parsed_date):
                complaint_date = parsed_date.to_period("M")

        records.append({
            "row_number": position + 1,
            "patterns": patterns,
            "category": category,
            "month": complaint_date
        })

    if not records:
        return {
            "status": "unavailable",
            "text_column": text_column,
            "date_column": date_column,
            "total_analyzed_complaints": 0,
            "recurring_patterns": [],
            "emerging_issues": [],
            "limitations": [
                "No usable complaint text was available for pattern detection."
            ]
        }

    # Count each pattern once per complaint.
    pattern_counts = {}
    pattern_categories = {}
    pattern_months = {}

    for record in records:

        for pattern in record["patterns"]:

            pattern_counts[pattern] = (
                pattern_counts.get(pattern, 0) + 1
            )

            if pattern not in pattern_categories:
                pattern_categories[pattern] = {}

            if record["category"]:
                category = record["category"]

                pattern_categories[pattern][category] = (
                    pattern_categories[pattern].get(category, 0) + 1
                )

            if pattern not in pattern_months:
                pattern_months[pattern] = {}

            if record["month"] is not None:
                month = record["month"]

                pattern_months[pattern][month] = (
                    pattern_months[pattern].get(month, 0) + 1
                )

    # Identify recurring patterns.
    recurring_patterns = []

    for pattern, count in pattern_counts.items():

        if count < min_frequency:
            continue

        category_counts = pattern_categories.get(pattern, {})

        common_categories = sorted(
            category_counts.items(),
            key=lambda item: item[1],
            reverse=True
        )

        recurring_patterns.append({
            "pattern": pattern,
            "complaint_count": int(count),
            "percentage": round(
                (count / len(records)) * 100,
                2
            ),
            "related_categories": [
                {
                    "category": category,
                    "count": int(category_count)
                }
                for category, category_count in common_categories[:3]
            ]
        })

    recurring_patterns.sort(
        key=lambda item: (
            item["complaint_count"],
            item["percentage"]
        ),
        reverse=True
    )

    recurring_patterns = recurring_patterns[:top_n]

    # Detect emerging issues using the latest two calendar months.
    emerging_issues = []
    latest_month = None
    previous_month = None

    valid_months = [
        record["month"]
        for record in records
        if record["month"] is not None
    ]

    if valid_months:

        all_months = pd.period_range(
            start=min(valid_months),
            end=max(valid_months),
            freq="M"
        )

        if len(all_months) >= 2:

            previous_month = all_months[-2]
            latest_month = all_months[-1]

            for pattern, count in pattern_counts.items():

                if count < min_frequency:
                    continue

                monthly_counts = pattern_months.get(pattern, {})

                previous_count = int(
                    monthly_counts.get(previous_month, 0)
                )

                latest_count = int(
                    monthly_counts.get(latest_month, 0)
                )

                is_emerging = (
                    latest_count >= min_frequency
                    and (
                        previous_count == 0
                        or latest_count >= previous_count * 2
                    )
                )

                if not is_emerging:
                    continue

                if previous_count == 0:
                    change_percentage = None
                else:
                    change_percentage = round(
                        (
                            (latest_count - previous_count)
                            / previous_count
                        ) * 100,
                        2
                    )

                category_counts = pattern_categories.get(
                    pattern,
                    {}
                )

                common_categories = sorted(
                    category_counts.items(),
                    key=lambda item: item[1],
                    reverse=True
                )

                emerging_issues.append({
                    "pattern": pattern,
                    "previous_month": str(previous_month),
                    "previous_month_count": previous_count,
                    "latest_month": str(latest_month),
                    "latest_month_count": latest_count,
                    "change_percentage": change_percentage,
                    "related_categories": [
                        category
                        for category, _ in common_categories[:3]
                    ]
                })

    emerging_issues.sort(
        key=lambda item: item["latest_month_count"],
        reverse=True
    )

    limitations = [
        "Patterns are extracted using keyword and two-word phrase matching.",
        "Each pattern is counted once per complaint.",
        "Common generic words are excluded using a predefined stopword list.",
        "Emerging issues require at least two complaints in the latest month and either no previous-month occurrences or at least double the previous month's count.",
        "Emerging patterns indicate a possible increase in complaint topics, not a confirmed root cause.",
        "The analysis does not understand synonyms, spelling variations, or semantic similarity."
    ]

    if latest_month is None:
        limitations.append(
            "Emerging issue detection requires at least two calendar months of valid complaint dates."
        )

    return {
        "status": "completed",
        "text_column": text_column,
        "category_column": category_column,
        "date_column": date_column,
        "total_analyzed_complaints": len(records),
        "total_unique_patterns": len(pattern_counts),
        "recurring_patterns": recurring_patterns,
        "emerging_issues": emerging_issues,
        "latest_month": (
            str(latest_month)
            if latest_month is not None
            else None
        ),
        "previous_month": (
            str(previous_month)
            if previous_month is not None
            else None
        ),
        "limitations": limitations
    }

def generate_insights(
    analysis: dict,
    sentiment: dict,
    trends: dict
) -> list:
    """Generate insights from category, sentiment, and trend findings."""

    insights = []

    top_categories = analysis["top_three_categories"]

    if top_categories:
        top = top_categories[0]

        insights.append(
            f"{top['category']} is the most frequently reported issue, "
            f"accounting for {top['percentage']}% of complaints."
        )

    if len(top_categories) >= 2:
        insights.append(
            f"The top three complaint categories account for "
            f"{analysis['top_three_percentage']}% of categorized complaints."
        )

    if sentiment["status"] == "completed":

        distribution = {
            item["sentiment"]: item["percentage"]
            for item in sentiment["sentiment_distribution"]
        }

        negative_percentage = distribution.get("negative", 0)

        insights.append(
            f"{negative_percentage}% of analyzed complaint messages "
            "were classified as negative."
        )

        if negative_percentage >= 50:
            insights.append(
                "Negative sentiment represents at least half of the "
                "analyzed messages and warrants management attention."
            )

        severe_items = next(
            (
                item
                for item in sentiment["severity_distribution"]
                if item["severity"] == "severe"
            ),
            None
        )

        if severe_items and severe_items["count"] > 0:
            insights.append(
                f"{severe_items['count']} complaints show severe "
                "negative sentiment indicators and may require priority review."
            )

        risk_categories = sentiment.get(
            "category_sentiment_risk",
            []
        )

        if risk_categories:
            highest_risk = risk_categories[0]

            if highest_risk["negative_complaints"] > 0:
                insights.append(
                    f"{highest_risk['category']} has the highest negative "
                    f"sentiment rate at "
                    f"{highest_risk['negative_percentage']}%."
                )

    if trends["status"] == "completed":

        direction = trends["trend_direction"]

        if direction == "increasing":
            insights.append(
                "Complaint volume increased in the latest month "
                "compared with the preceding month."
            )

        elif direction == "decreasing":
            insights.append(
                "Complaint volume decreased in the latest month "
                "compared with the preceding month."
            )

        elif direction == "stable":
            insights.append(
                "Complaint volume remained stable between the latest "
                "two months."
            )

    return insights


def analyst_agent(state: NexusState) -> dict:
    """Clean complaint data and perform business analytics."""

    complaints_data = state.get("complaints_data")

    if complaints_data is None:
        raise ValueError(
            "No complaint dataset was provided."
        )

    dataframe = pd.DataFrame(complaints_data)

    if dataframe.empty:
        raise ValueError(
            "The complaint dataset is empty."
        )

    cleaned_data, cleaning_summary = clean_complaints_data(
        dataframe
    )

    analysis = analyze_complaints(cleaned_data)

    sentiment = analyze_sentiment(cleaned_data)

    trends = analyze_complaint_trends(cleaned_data)

    category_trends = analyze_category_trends(
        cleaned_data
    )
    recurring_patterns = detect_recurring_patterns(
        cleaned_data
)

    insights = generate_insights(
        analysis,
        sentiment,
        trends
    )

    analysis_results = {
        "dataset_summary": cleaning_summary,
        "analysis": analysis,
        "sentiment_analysis": sentiment,
        "trend_analysis": trends,
        "category_trend_analysis": category_trends,
        "insights": insights,
        "recurring_pattern_analysis": recurring_patterns,
        "analysis_status": "completed"
    }

    print("\n========== ANALYST DIAGNOSTIC ==========")
    print("DATASET COLUMNS:", list(cleaned_data.columns))
    print("DATASET SUMMARY:", cleaning_summary)
    print("SENTIMENT ANALYSIS:", sentiment)
    print("TREND ANALYSIS:", trends)
    print("CATEGORY TREND ANALYSIS:", category_trends)
    print("INSIGHTS:", insights)
    print("RECURRING PATTERN ANALYSIS:", recurring_patterns)
    print("========================================\n")

    return {
        "analysis_results": analysis_results,
        "errors": []
    }