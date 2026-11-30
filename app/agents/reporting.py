
from datetime import datetime

from app.graph.state import NexusState


def reporting_agent(state: NexusState) -> dict:
    """Generate a verified executive business report."""

    objective = state.get("objective", "Business analysis")

    research_results = state.get("research_results", [])
    analysis_results = state.get("analysis_results", {})
    recommendations_data = state.get("recommendations", {})
    verification = state.get("verification_result", {})

    # Verification gate
    if verification.get("status") != "passed":
        raise ValueError(
            "Report generation blocked: verification did not pass."
        )

    # Extract analytical findings
    analysis = analysis_results.get("analysis", {})
    dataset_summary = analysis_results.get("dataset_summary", {})

    sentiment = analysis_results.get("sentiment_analysis", {})
    trends = analysis_results.get("trend_analysis", {})

    category_trends = analysis_results.get(
        "category_trend_analysis",
        {}
    )

    recurring_patterns = analysis_results.get(
        "recurring_pattern_analysis",
        {}
    )

    top_three = analysis.get("top_three_categories", [])
    category_distribution = analysis.get("category_distribution", [])
    insights = analysis_results.get("insights", [])

    # Extract strategic recommendations
    strategic_summary = recommendations_data.get(
        "strategic_summary",
        "No strategic summary available."
    )

    recommendations = recommendations_data.get("recommendations", [])

    # Extract research information
    research_area = "Not available"
    evidence_status = "Not available"
    research_questions = []
    required_sources = []
    research_findings = []
    research_summary = "No research summary available."
    research_sources = []
    research_limitations = []

    if research_results:
        research = research_results[0]

        research_area = research.get("research_area", research_area)
        evidence_status = research.get("evidence_status", evidence_status)
        research_questions = research.get("research_questions", [])
        required_sources = research.get("required_sources", [])
        research_findings = research.get("findings", [])
        research_summary = research.get(
            "research_summary",
            research_summary
        )
        research_sources = research.get("sources", [])
        research_limitations = research.get("limitations", [])

    # Classify research sources
    verified_sources = [
        source for source in research_sources
        if source.get("retrieval_status") == "verified"
        and len(source.get("content", "")) >= 500
    ]

    candidate_sources = [
        source for source in research_sources
        if source not in verified_sources
    ]

    verified_count = len(verified_sources)
    candidate_count = len(candidate_sources)

    verified_sources_text = (
        "\n".join(
            (
                f"- **{source.get('title') or 'Untitled source'}**\n"
                f"  - URL: {source.get('url', 'Not available')}\n"
                f"  - Retrieval status: Verified full-page content\n"
                f"  - HTTP status: {source.get('http_status', 'Unknown')}"
            )
            for source in verified_sources
        )
        if verified_sources
        else "No sources with verified full-page content were available."
    )

    candidate_sources_text = (
        "\n".join(
            (
                f"- **{source.get('title') or 'Untitled source'}**\n"
                f"  - URL: {source.get('url') or source.get('original_url', 'Not available')}\n"
                f"  - Retrieval status: {source.get('retrieval_status', 'unknown')}\n"
                f"  - HTTP status: {source.get('http_status', 'Unknown')}\n"
                f"  - Full-page content was not verified; "
                f"this source was not used as verified evidence."
            )
            for source in candidate_sources
        )
        if candidate_sources
        else "No unverified candidate sources recorded."
    )

    # Research limitations
    filtered_limitations = []

    for limitation in research_limitations:
        limitation_lower = limitation.lower()

        obsolete_snippet_statement = (
            "search-result snippets" in limitation_lower
            and verified_count > 0
        )

        if not obsolete_snippet_statement:
            filtered_limitations.append(limitation)

    if verified_count:
        filtered_limitations.append(
            f"{verified_count} source(s) contained verified "
            "full-page article content and were used for evidence extraction."
        )

    if candidate_count:
        filtered_limitations.append(
            f"{candidate_count} candidate source(s) did not provide "
            "sufficient verified article content and were excluded "
            "from evidence extraction."
        )

    if verified_count:
        filtered_limitations.extend([
            (
                "Evidence extraction uses keyword-based sentence selection. "
                "Relevant context may be missed or selected sentences may "
                "not represent the complete argument of an article."
            ),
            (
                "Retrieved article content represents claims made by the "
                "respective sources; it does not independently establish "
                "scientific or causal proof."
            )
        ])

    research_limitations_text = (
        "\n".join(
            f"- {limitation}"
            for limitation in filtered_limitations
        )
        if filtered_limitations
        else "No research limitations recorded."
    )

    # ---------------------------------------------------------
    # 1. SENTIMENT ANALYSIS
    # ---------------------------------------------------------

    sentiment_distribution = sentiment.get(
        "sentiment_distribution",
        []
    )

    sentiment_by_category = sentiment.get(
        "sentiment_by_category",
        []
    )

    sentiment_text = (
        f"**Status:** {sentiment.get('status', 'unavailable').upper()}\n\n"
        f"**Method:** {sentiment.get('method', 'Not available')}\n\n"
        f"**Text Column:** {sentiment.get('text_column') or 'Not available'}\n\n"
        f"**Complaints Analyzed:** {sentiment.get('analyzed_complaints', 0)}\n\n"
    )

    if sentiment.get("status") == "completed":
        sentiment_text += (
            "### Sentiment Distribution\n\n"
            "| Sentiment | Count | Percentage |\n"
            "|---|---:|---:|\n"
        )

        for item in sentiment_distribution:
            sentiment_text += (
                f"| {item['sentiment'].title()} "
                f"| {item['count']} "
                f"| {item['percentage']}% |\n"
            )

        sentiment_text += "\n### Sentiment by Complaint Category\n\n"

        if sentiment_by_category:
            sentiment_text += (
                "| Category | Sentiment | Count |\n"
                "|---|---|---:|\n"
            )

            for item in sentiment_by_category:
                sentiment_text += (
                    f"| {item['category']} "
                    f"| {item['sentiment'].title()} "
                    f"| {item['count']} |\n"
                )
        else:
            sentiment_text += (
                "No category-level sentiment breakdown available.\n"
            )
    else:
        sentiment_text += (
            "Sentiment analysis could not be completed because "
            "usable complaint text was unavailable.\n"
        )

    sentiment_limitations = sentiment.get("limitations", [])

    if sentiment_limitations:
        sentiment_text += (
            "\n### Sentiment Analysis Limitations\n\n"
            + "\n".join(
                f"- {item}" for item in sentiment_limitations
            )
        )

    # ---------------------------------------------------------
    # 2. ADVANCED SENTIMENT ANALYTICS
    # ---------------------------------------------------------

    average_sentiment_score = sentiment.get(
        "average_sentiment_score",
        0.0
    )

    severity_distribution = sentiment.get(
        "severity_distribution",
        []
    )

    emotion_distribution = sentiment.get(
        "emotion_distribution",
        []
    )

    category_sentiment_risk = sentiment.get(
        "category_sentiment_risk",
        []
    )

    confidence_distribution = sentiment.get(
        "confidence_distribution",
        []
    )

    severity_text = (
        "| Severity | Count | Percentage |\n"
        "|---|---:|---:|\n"
        + "\n".join(
            f"| {item['severity'].title()} "
            f"| {item['count']} "
            f"| {item['percentage']}% |"
            for item in severity_distribution
        )
        if severity_distribution
        else "No severity data available."
    )

    emotion_text = (
        "| Emotion | Count | Percentage |\n"
        "|---|---:|---:|\n"
        + "\n".join(
            f"| {item['emotion'].title()} "
            f"| {item['count']} "
            f"| {item['percentage']}% |"
            for item in emotion_distribution
        )
        if emotion_distribution
        else "No emotion indicators detected."
    )

    category_risk_text = (
        "| Category | Negative Complaints | "
        "Negative Rate | Severe Complaints |\n"
        "|---|---:|---:|---:|\n"
        + "\n".join(
            f"| {item['category']} "
            f"| {item['negative_complaints']} "
            f"| {item['negative_percentage']}% "
            f"| {item['severe_complaints']} |"
            for item in category_sentiment_risk
        )
        if category_sentiment_risk
        else "No category-level sentiment risk data available."
    )

    confidence_text = (
        "| Confidence | Count | Percentage |\n"
        "|---|---:|---:|\n"
        + "\n".join(
            f"| {item['confidence'].title()} "
            f"| {item['count']} "
            f"| {item['percentage']}% |"
            for item in confidence_distribution
        )
        if confidence_distribution
        else "No confidence distribution available."
    )

    advanced_sentiment_text = (
        f"**Average Sentiment Score:** "
        f"{average_sentiment_score} (Range: -1 to +1)\n\n"
        "### Negative Sentiment Severity\n\n"
        f"{severity_text}\n\n"
        "### Detected Customer Emotions\n\n"
        f"{emotion_text}\n\n"
        "### Category-Level Sentiment Risk\n\n"
        f"{category_risk_text}\n\n"
        "### Sentiment Confidence Distribution\n\n"
        f"{confidence_text}\n\n"
        "**Interpretation Note:** Sentiment scores, severity levels, "
        "emotion indicators and confidence levels are heuristic "
        "lexicon-based estimates. They should be interpreted as "
        "indicators rather than definitive measurements of customer intent."
    )

    # ---------------------------------------------------------
    # 3. OVERALL COMPLAINT TREND ANALYSIS
    # ---------------------------------------------------------

    monthly_trend = trends.get("monthly_trend", [])

    trend_text = (
        f"**Status:** {trends.get('status', 'unavailable').upper()}\n\n"
        f"**Date Column:** {trends.get('date_column') or 'Not available'}\n\n"
        f"**Dated Complaints:** {trends.get('total_dated_complaints', 0)}\n\n"
        f"**Trend Direction:** "
        f"{trends.get('trend_direction', 'unavailable').replace('_', ' ').title()}\n\n"
    )

    if trends.get("status") == "completed":
        trend_text += (
            "### Monthly Complaint Volume\n\n"
            "| Month | Complaints | Change |\n"
            "|---|---:|---:|\n"
        )

        for item in monthly_trend:
            change = item.get("change_percentage")

            change_text = (
                f"{change}%"
                if change is not None
                else "Baseline"
            )

            trend_text += (
                f"| {item['month']} "
                f"| {item['complaints']} "
                f"| {change_text} |\n"
            )
    else:
        trend_text += (
            "Monthly trend analysis could not be completed because "
            "usable date information was unavailable or insufficient.\n"
        )

    trend_limitations = trends.get("limitations", [])

    if trend_limitations:
        trend_text += (
            "\n### Trend Analysis Limitations\n\n"
            + "\n".join(
                f"- {item}" for item in trend_limitations
            )
        )

    # ---------------------------------------------------------
    # 4. CATEGORY-LEVEL TREND ANALYSIS
    # ---------------------------------------------------------

    category_trend_items = category_trends.get(
        "category_trends",
        []
    )

    category_trend_table = (
        "| Category | Total Complaints | "
        "Average Monthly | Trend | High Volume |\n"
        "|---|---:|---:|---|---|\n"
        + "\n".join(
            f"| {item['category']} "
            f"| {item['total_complaints']} "
            f"| {item['average_monthly_complaints']} "
            f"| {item['trend_direction'].replace('_', ' ').title()} "
            f"| {'Yes' if item['is_high_volume'] else 'No'} |"
            for item in category_trend_items
        )
        if category_trend_items
        else "No category-level trend data available."
    )

    category_trend_summary = (
        f"**Increasing Categories:** "
        f"{', '.join(category_trends.get('increasing_categories', [])) or 'None'}\n\n"
        f"**Decreasing Categories:** "
        f"{', '.join(category_trends.get('decreasing_categories', [])) or 'None'}\n\n"
        f"**Stable Categories:** "
        f"{', '.join(category_trends.get('stable_categories', [])) or 'None'}\n\n"
        f"**High-Volume Categories:** "
        f"{', '.join(category_trends.get('high_volume_categories', [])) or 'None'}"
    )

    category_trend_text = (
        f"**Status:** {category_trends.get('status', 'unavailable').upper()}\n\n"
        f"**Categories Analyzed:** {category_trends.get('total_categories', 0)}\n\n"
        f"**Months Analyzed:** {category_trends.get('total_months', 0)}\n\n"
        "### Category Trend Summary\n\n"
        f"{category_trend_summary}\n\n"
        "### Category-Level Complaint Trends\n\n"
        f"{category_trend_table}"
    )

    category_trend_limitations = category_trends.get(
        "limitations",
        []
    )

    # ---------------------------------------------------------
    # 5. RECURRING PATTERN AND EMERGING ISSUE ANALYSIS
    # ---------------------------------------------------------

    recurring_items = recurring_patterns.get(
        "recurring_patterns",
        []
    )

    emerging_items = recurring_patterns.get(
        "emerging_issues",
        []
    )

    recurring_table = (
        "| Pattern | Complaint Count | Percentage | Related Categories |\n"
        "|---|---:|---:|---|\n"
        + "\n".join(
            f"| {item['pattern']} "
            f"| {item['complaint_count']} "
            f"| {item['percentage']}% "
            f"| {', '.join(category['category'] for category in item.get('related_categories', [])) or 'Not available'} |"
            for item in recurring_items
        )
        if recurring_items
        else "No recurring complaint patterns detected."
    )

    emerging_table = (
        "| Emerging Issue | Previous Month | Previous Count | "
        "Latest Month | Latest Count | Change |\n"
        "|---|---|---:|---|---:|---:|\n"
        + "\n".join(
            f"| {item['pattern']} "
            f"| {item['previous_month']} "
            f"| {item['previous_month_count']} "
            f"| {item['latest_month']} "
            f"| {item['latest_month_count']} "
            f"| {str(item['change_percentage']) + '%' if item['change_percentage'] is not None else 'New issue'} |"
            for item in emerging_items
        )
        if emerging_items
        else "No emerging complaint issues detected."
    )

    recurring_pattern_text = (
        f"**Status:** {recurring_patterns.get('status', 'unavailable').upper()}\n\n"
        f"**Complaints Analyzed:** "
        f"{recurring_patterns.get('total_analyzed_complaints', 0)}\n\n"
        f"**Unique Patterns Identified:** "
        f"{recurring_patterns.get('total_unique_patterns', 0)}\n\n"
        f"**Comparison Period:** "
        f"{recurring_patterns.get('previous_month') or 'Unavailable'} "
        f"to {recurring_patterns.get('latest_month') or 'Unavailable'}\n\n"
        "### Recurring Complaint Patterns\n\n"
        f"{recurring_table}\n\n"
        "### Emerging Complaint Issues\n\n"
        f"{emerging_table}"
    )

    recurring_pattern_limitations = recurring_patterns.get(
        "limitations",
        []
    )

    # ---------------------------------------------------------
    # 6. CATEGORY DISTRIBUTION
    # ---------------------------------------------------------

    category_table = (
        "| Complaint Category | Count | Percentage |\n"
        "|---|---:|---:|\n"
    )

    for item in category_distribution:
        category_table += (
            f"| {item['category']} "
            f"| {item['count']} "
            f"| {item['percentage']}% |\n"
        )

    top_three_text = (
        "\n".join(
            f"- **{item['category']}**: "
            f"{item['count']} complaints "
            f"({item['percentage']}%)"
            for item in top_three
        )
        if top_three
        else "No top complaint categories available."
    )

    # ---------------------------------------------------------
    # 7. ENHANCED STRATEGIC RECOMMENDATIONS
    # ---------------------------------------------------------

    recommendation_text = (
        "\n\n".join(
            (
                f"### {item['issue']}\n\n"
                f"**Priority:** {item['priority'].upper()}\n\n"
                f"**Frequency:** {item['frequency']} complaints\n\n"
                f"**Percentage:** {item['percentage']}%\n\n"
                f"**Negative Sentiment Count:** "
                f"{item.get('negative_sentiment_count', 'Not available')}\n\n"
                f"**Negative Sentiment Percentage:** "
                f"{item.get('negative_sentiment_percentage', 'Not available')}"
                f"{'%' if item.get('negative_sentiment_percentage') is not None else ''}\n\n"
                f"**Overall Trend Direction:** "
                f"{str(item.get('trend_direction', 'Not available')).replace('_', ' ').title()}\n\n"
                f"**Category Trend Direction:** "
                f"{str(item.get('category_trend_direction', 'Not available')).replace('_', ' ').title()}\n\n"
                f"**High-Volume Category:** "
                f"{'Yes' if item.get('is_high_volume') else 'No'}\n\n"
                f"**Recurring Patterns:** "
                f"{', '.join(item.get('recurring_patterns', [])) or 'None'}\n\n"
                f"**Emerging Issues:** "
                f"{', '.join(item.get('emerging_issues', [])) or 'None'}\n\n"
                f"**Business Reasoning:** {item.get('reasoning', 'Not available')}\n\n"
                "**Recommended Actions:**\n\n"
                + "\n".join(
                    f"- {action}"
                    for action in item.get('recommended_actions', [])
                )
            )
            for item in recommendations
        )
        if recommendations
        else "No recommendations available."
    )

    # ---------------------------------------------------------
    # 8. GENERATE FINAL EXECUTIVE REPORT
    # ---------------------------------------------------------

    report_sections = []

    # Executive overview
    report_sections.append(
        "# NEXUS AI — Executive Business Report\n\n"
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"**Business Objective:** {objective}\n\n"
        "**Workflow Status:** Completed\n"
    )

    # 1. Business objective
    report_sections.append(
        "## 1. Business Objective\n\n"
        f"{objective}\n"
    )

    # 2. Research overview
    findings_text = (
        "\n".join(
            f"- {finding}"
            for finding in research_findings
            if finding != research_summary
        )
        if research_findings
        else "No additional research findings available."
    )

    report_sections.append(
        "## 2. Research Overview\n\n"
        f"**Research Area:** {research_area}\n\n"
        f"**Evidence Status:** {evidence_status}\n\n"
        f"**Verified Sources:** {verified_count}\n\n"
        f"**Unverified Candidate Sources:** {candidate_count}\n\n"
        "### Research Questions\n\n"
        + (
            "\n".join(f"- {question}" for question in research_questions)
            if research_questions
            else "No research questions available."
        )
        + "\n\n### Required Sources\n\n"
        + (
            "\n".join(f"- {source}" for source in required_sources)
            if required_sources
            else "No required sources available."
        )
        + "\n\n### Research Summary\n\n"
        + (research_summary or "No research summary available.")
        + "\n\n### Additional Research Findings\n\n"
        + findings_text
        + "\n\n### Verified Research Sources\n\n"
        + verified_sources_text
        + "\n\n### Unverified Candidate Sources\n\n"
        + candidate_sources_text
        + "\n\n### Research Limitations\n\n"
        + research_limitations_text
    )

    # 3. Dataset overview
    report_sections.append(
        "## 3. Dataset Overview\n\n"
        f"- Original rows: {dataset_summary.get('original_rows', 0)}\n"
        f"- Rows after cleaning: {dataset_summary.get('rows_after_cleaning', 0)}\n"
        f"- Duplicates detected: {dataset_summary.get('duplicates_detected', 0)}\n"
        f"- Duplicates removed: {dataset_summary.get('duplicates_removed', 0)}\n"
        f"- Total complaints analyzed: {analysis.get('total_complaints', 0)}\n"
        f"- Unique complaint categories: {analysis.get('unique_categories', 0)}\n"
    )

    # 4. Complaint analysis
    report_sections.append(
        "## 4. Complaint Analysis\n\n"
        f"**Total Complaints:** {analysis.get('total_complaints', 0)}\n\n"
        "### Category Distribution\n\n"
        f"{category_table}\n"
        "### Top Three Recurring Issues\n\n"
        f"{top_three_text}\n\n"
        f"**Combined Percentage:** {analysis.get('top_three_percentage', 0)}%\n"
    )

    # 5. Sentiment analysis
    report_sections.append(
        "## 5. Sentiment Analysis\n\n"
        f"{sentiment_text}\n\n"
        "## 6. Advanced Sentiment Analytics\n\n"
        f"{advanced_sentiment_text}"
    )

    # 7. Overall and category-level trend analysis
    report_sections.append(
        "## 7. Complaint Trend Analysis\n\n"
        f"{trend_text}\n\n"
        "## 8. Category-Level Trend Analysis\n\n"
        f"{category_trend_text}"
    )

    # 9. Business insights and recurring patterns
    report_sections.append(
        "## 9. Key Business Insights\n\n"
        + (
            "\n".join(f"- {insight}" for insight in insights)
            if insights
            else "No additional insights available."
        )
        + "\n\n## 10. Recurring Patterns and Emerging Issues\n\n"
        + recurring_pattern_text
    )

    # 11. Strategic recommendations
    report_sections.append(
        "## 11. Strategic Recommendations\n\n"
        f"**Strategic Summary:** {strategic_summary}\n\n"
        f"{recommendation_text}"
    )

    # 12. Verification results
    report_sections.append(
        "## 12. Verification Results\n\n"
        f"**Verification Status:** {verification.get('status', 'unknown').upper()}\n\n"
        f"**Total Checks:** {verification.get('total_checks', 0)}\n\n"
        f"**Recommendations Verified:** "
        f"{verification.get('recommendations_verified', 0)}\n\n"
        f"**Analysis Categories Verified:** "
        f"{verification.get('analysis_categories_verified', 0)}\n\n"
        "### Checks Performed\n\n"
        + (
            "\n".join(
                f"- {check}"
                for check in verification.get("checks_performed", [])
            )
            or "No verification checks recorded."
        )
        + "\n\n### Verification Issues\n\n"
        + (
            "\n".join(
                f"- {issue}"
                for issue in verification.get("issues", [])
            )
            or "No verification issues found."
        )
    )

    # 13. Limitations and management conclusion
    recommendation_limitations = recommendations_data.get(
        "limitations",
        []
    )

    combined_limitations = list(recommendation_limitations)

    combined_limitations.extend(sentiment_limitations)
    combined_limitations.extend(trend_limitations)
    combined_limitations.extend(category_trend_limitations)
    combined_limitations.extend(recurring_pattern_limitations)

    # Remove duplicate limitation statements while preserving order.
    combined_limitations = list(dict.fromkeys(combined_limitations))

    report_sections.append(
        "## 13. Limitations\n\n"
        + (
            "\n".join(
                f"- {limitation}"
                for limitation in combined_limitations
            )
            if combined_limitations
            else "No limitations recorded."
        )
        + "\n\n"
        "## 14. Management Conclusion\n\n"
        f"{strategic_summary}\n\n"
        "Management should prioritize the identified high-impact "
        "issues, assign ownership for corrective actions, and "
        "monitor progress through measurable operational KPIs. "
        "Increasing complaint categories and emerging issues should "
        "receive appropriate investigation. Recurring patterns "
        "should be reviewed to identify potential operational "
        "weaknesses. Further investigation should be conducted to "
        "establish root causes and quantify financial impact."
    )

    final_report = "\n\n".join(report_sections)

    return {
        "final_report": final_report,
        "status": "completed",
        "errors": []
    }
