"""Step 8: Priority Scoring.

Deterministic weighted formula per the spec doc's factor table:
    Request Count      30%
    Customer Revenue   25%
    Business Impact    20%
    Customer Sentiment 10%
    Development Effort 15%

Kept out of the LLM prompt on purpose - the weighting itself should be a
stable, auditable formula. Claude's job (business impact, sentiment,
complexity) feeds the sub-scores; the arithmetic is plain code so every
score is reproducible and explainable.
"""

WEIGHTS = {
    "request_count": 0.30,
    "customer_revenue": 0.25,
    "business_impact": 0.20,
    "customer_sentiment": 0.10,
    "development_effort": 0.15,
}

# Requests-per-feature at which the request-count sub-score saturates at 100.
REQUEST_COUNT_SATURATION = 5

# Total ACV at which the revenue sub-score saturates at 100.
REVENUE_SATURATION = 500_000.0

COMPLEXITY_EFFORT_SCORE = {
    "Low": 100.0,
    "Medium": 70.0,
    "High": 40.0,
    "Very High": 15.0,
}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def score_feature(
    request_count: int,
    total_annual_contract_value: float,
    business_impact_score: float,
    sentiment_score: float,
    complexity: str,
) -> dict:
    """Returns the weighted priority score plus a breakdown for the dashboard's
    explainability requirement (every score must show its reasoning)."""

    request_count_score = _clamp(request_count / REQUEST_COUNT_SATURATION * 100)
    revenue_score = _clamp(total_annual_contract_value / REVENUE_SATURATION * 100)
    impact_score = _clamp(business_impact_score)
    sentiment = _clamp(sentiment_score)
    effort_score = COMPLEXITY_EFFORT_SCORE.get(complexity, 50.0)

    weighted = (
        WEIGHTS["request_count"] * request_count_score
        + WEIGHTS["customer_revenue"] * revenue_score
        + WEIGHTS["business_impact"] * impact_score
        + WEIGHTS["customer_sentiment"] * sentiment
        + WEIGHTS["development_effort"] * effort_score
    )

    return {
        "priority_score": round(weighted, 1),
        "breakdown": {
            "request_count": {"weight": WEIGHTS["request_count"], "sub_score": round(request_count_score, 1)},
            "customer_revenue": {"weight": WEIGHTS["customer_revenue"], "sub_score": round(revenue_score, 1)},
            "business_impact": {"weight": WEIGHTS["business_impact"], "sub_score": round(impact_score, 1)},
            "customer_sentiment": {"weight": WEIGHTS["customer_sentiment"], "sub_score": round(sentiment, 1)},
            "development_effort": {"weight": WEIGHTS["development_effort"], "sub_score": round(effort_score, 1)},
        },
    }
