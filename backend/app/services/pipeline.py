"""Orchestrates Steps 3-10 of the spec: turn raw, unconsolidated requests into a
scored, explainable, roadmap-ready feature list.

Steps 1-2 (collect + normalize) already happened in ingestion.py before this runs.
"""

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app import claude_client
from app.models import Complexity, Feature, PipelineRun, RawRequest, Roadmap, RoadmapItem, Status
from app.services.scoring import score_feature

# Scheduling every consolidated feature into a sprint at once isn't how a real
# roadmap works, especially once a large upload consolidates into 50-100+ themes.
# Only the top-scored slice gets sent to the roadmap step; the rest stay in the
# backlog, unscheduled.
ROADMAP_TOP_N = 30


def _reset_previous_run(db: Session) -> None:
    """Clear prior roadmap output and request-feature links before re-consolidating.

    Feature rows themselves are NOT wiped here (unlike earlier versions of this
    pipeline) - run_pipeline() below reconciles newly-consolidated groups against
    existing Feature rows by name so a manually-set `status` (e.g. Shipped) survives
    re-runs instead of being silently discarded every time the pipeline is re-run.
    """
    db.execute(delete(RoadmapItem))
    db.execute(delete(Roadmap))
    db.query(RawRequest).update({RawRequest.feature_id: None})
    db.commit()


def _record_pipeline_run(
    db: Session, total_requests: int, features: list[Feature], roadmap_summary: str | None = None
) -> None:
    """Lightweight history log for the History page - a run entry plus a small
    point-in-time snapshot of each feature's score, not a full versioned copy
    of every field (see PipelineRun's docstring in models.py)."""
    snapshot = [
        {
            "name": f.name,
            "category": f.category,
            "complexity": f.complexity.value if f.complexity else None,
            "priority_score": f.priority_score,
        }
        for f in features
    ]
    db.add(
        PipelineRun(
            total_requests=total_requests,
            features_processed=len(features),
            roadmap_summary=roadmap_summary,
            feature_snapshot=snapshot,
        )
    )
    db.commit()


def run_pipeline(db: Session) -> list[Feature]:
    _reset_previous_run(db)

    raw_requests = db.query(RawRequest).all()
    if not raw_requests:
        _record_pipeline_run(db, total_requests=0, features=[])
        return []

    # Steps 3-5: Claude understands, categorizes, and de-duplicates the batch.
    texts = [r.normalized_text or r.raw_text for r in raw_requests]
    consolidated = claude_client.consolidate_requests(texts)

    existing_by_key = {f.name.strip().lower(): f for f in db.query(Feature).all()}
    matched_ids: set[int] = set()

    features: list[Feature] = []
    for group in consolidated:
        indices = group["request_indices"]
        linked_requests = [raw_requests[i] for i in indices if 0 <= i < len(raw_requests)]
        if not linked_requests:
            continue

        # Step 6: customer impact is computed deterministically from linked customers,
        # then handed to Claude (below) to translate into a qualitative business-impact score.
        enterprise_customers = {
            r.customer.id
            for r in linked_requests
            if r.customer and r.customer.account_tier.value == "Enterprise"
        }
        total_acv = sum((r.customer.annual_contract_value if r.customer else 0.0) for r in linked_requests)

        key = group["feature_name"].strip().lower()
        existing = existing_by_key.get(key)
        if existing:
            # Reuse the row - update everything except `status`, so a manually-set
            # Shipped/Planned/Won't Do tag survives this run.
            existing.name = group["feature_name"]
            existing.category = group["category"]
            existing.business_goal = group["business_goal"]
            existing.customer_intent = group["customer_intent"]
            existing.request_count = len(linked_requests)
            existing.enterprise_customer_count = len(enterprise_customers)
            existing.total_annual_contract_value = total_acv
            feature = existing
            matched_ids.add(feature.id)
        else:
            feature = Feature(
                name=group["feature_name"],
                category=group["category"],
                business_goal=group["business_goal"],
                customer_intent=group["customer_intent"],
                request_count=len(linked_requests),
                enterprise_customer_count=len(enterprise_customers),
                total_annual_contract_value=total_acv,
            )
            db.add(feature)

        db.flush()

        for r in linked_requests:
            r.feature_id = feature.id

        features.append(feature)

    # Any Feature row that existed before this run but wasn't matched by any new
    # group this time (its requests vanished, or Claude renamed it) is stale.
    # Safe to delete: RoadmapItem rows were already cleared and every RawRequest's
    # feature_id was already reset to NULL at the top of this run.
    stale_ids = [f.id for f in existing_by_key.values() if f.id not in matched_ids]
    if stale_ids:
        db.query(Feature).filter(Feature.id.in_(stale_ids)).delete(synchronize_session=False)

    db.commit()

    if not features:
        _record_pipeline_run(db, total_requests=len(raw_requests), features=[])
        return []

    # Steps 6-7: business impact, sentiment, and development complexity via Claude.
    assessment_input = [
        {
            "feature_name": f.name,
            "category": f.category,
            "business_goal": f.business_goal,
            "request_count": f.request_count,
            "enterprise_customer_count": f.enterprise_customer_count,
            "total_annual_contract_value": f.total_annual_contract_value,
            "sample_requests": [r.normalized_text or r.raw_text for r in f.raw_requests[:5]],
        }
        for f in features
    ]
    assessments = {a["feature_name"]: a for a in claude_client.assess_features(assessment_input)}

    for feature in features:
        assessment = assessments.get(feature.name)
        if not assessment:
            continue
        feature.business_impact_score = assessment["business_impact_score"]
        feature.business_impact_reasoning = assessment["business_impact_reasoning"]
        feature.sentiment_score = assessment["sentiment_score"]
        feature.complexity = Complexity(assessment["complexity"])
        feature.complexity_reasoning = assessment["complexity_reasoning"]

    # Step 8: deterministic weighted priority score (see services/scoring.py).
    for feature in features:
        result = score_feature(
            request_count=feature.request_count,
            total_annual_contract_value=feature.total_annual_contract_value,
            business_impact_score=feature.business_impact_score or 0.0,
            sentiment_score=feature.sentiment_score or 0.0,
            complexity=feature.complexity.value if feature.complexity else "Medium",
        )
        feature.priority_score = result["priority_score"]
        feature.score_breakdown = result["breakdown"]

    db.commit()

    # Step 9: AI recommendation text per feature, ranked highest score first.
    features.sort(key=lambda f: f.priority_score or 0.0, reverse=True)
    recommend_input = [
        {
            "feature_name": f.name,
            "priority_score": f.priority_score,
            "complexity": f.complexity.value if f.complexity else None,
            "request_count": f.request_count,
            "enterprise_customer_count": f.enterprise_customer_count,
            "business_impact_reasoning": f.business_impact_reasoning,
        }
        for f in features
    ]
    recommendations = {r["feature_name"]: r["recommendation"] for r in claude_client.generate_recommendations(recommend_input)}
    for feature in features:
        feature.recommendation = recommendations.get(feature.name)

    db.commit()

    # Step 10: sprint-by-sprint roadmap generation, capped to a realistic top slice -
    # shipped/won't-do features and the catch-all "Unclassified" bucket never get
    # scheduled, and only the top ROADMAP_TOP_N of what's left are proposed for sprints.
    roadmap_candidates = [
        f for f in features if f.status not in (Status.SHIPPED, Status.WONT_DO) and f.name != "Unclassified"
    ][:ROADMAP_TOP_N]

    roadmap_input = [
        {
            "feature_name": f.name,
            "priority_score": f.priority_score,
            "complexity": f.complexity.value if f.complexity else None,
            "recommendation": f.recommendation,
        }
        for f in roadmap_candidates
    ]
    roadmap_result = claude_client.generate_roadmap(roadmap_input) if roadmap_input else {"summary": None, "sprints": []}

    roadmap = Roadmap(summary=roadmap_result.get("summary"))
    db.add(roadmap)
    db.flush()

    feature_by_name = {f.name: f for f in features}
    for sprint in roadmap_result.get("sprints", []):
        for feature_name in sprint.get("feature_names", []):
            feature = feature_by_name.get(feature_name)
            if not feature:
                continue
            db.add(
                RoadmapItem(
                    roadmap_id=roadmap.id,
                    feature_id=feature.id,
                    sprint_number=sprint["sprint_number"],
                    sprint_name=sprint["sprint_name"],
                )
            )
    db.commit()

    _record_pipeline_run(db, total_requests=len(raw_requests), features=features, roadmap_summary=roadmap.summary)

    return features
