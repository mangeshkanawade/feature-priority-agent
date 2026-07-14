from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complexity, Customer, Feature, PipelineRun, RawRequest, Roadmap, RoadmapItem, Status
from app.schemas import DashboardSummary, RecommendedFeature

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Thresholds for the "at a glance" executive summary (Section 7 of the spec doc).
# Kept as simple constants rather than configurable settings since this is a
# hackathon MVP dashboard, not a tunable production report.
HIGH_PRIORITY_THRESHOLD = 80.0
LOW_EFFORT_HIGH_VALUE_SCORE_THRESHOLD = 70.0


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)):
    total_requests = db.query(RawRequest).count()
    unique_features = db.query(Feature).count()
    duplicate_requests = max(0, total_requests - unique_features)
    unprocessed_requests = db.query(RawRequest).filter(RawRequest.feature_id.is_(None)).count()

    high_priority_features = (
        db.query(Feature).filter(Feature.priority_score >= HIGH_PRIORITY_THRESHOLD).count()
    )
    low_effort_high_value_features = (
        db.query(Feature)
        .filter(
            Feature.complexity == Complexity.LOW,
            Feature.priority_score >= LOW_EFFORT_HIGH_VALUE_SCORE_THRESHOLD,
        )
        .count()
    )
    enterprise_requests = (
        db.query(RawRequest)
        .join(Customer, RawRequest.customer_id == Customer.id)
        .filter(Customer.account_tier == "Enterprise")
        .count()
    )

    latest_roadmap = db.query(Roadmap).order_by(Roadmap.created_at.desc()).first()
    recommended_next_sprint: list[RecommendedFeature] = []
    if latest_roadmap:
        first_sprint_number = (
            db.query(RoadmapItem.sprint_number)
            .filter(RoadmapItem.roadmap_id == latest_roadmap.id)
            .order_by(RoadmapItem.sprint_number.asc())
            .first()
        )
        if first_sprint_number:
            items = (
                db.query(RoadmapItem)
                .join(Feature, RoadmapItem.feature_id == Feature.id)
                .filter(
                    RoadmapItem.roadmap_id == latest_roadmap.id,
                    RoadmapItem.sprint_number == first_sprint_number[0],
                    Feature.status.notin_([Status.SHIPPED, Status.WONT_DO]),
                )
                .all()
            )
            recommended_next_sprint = [
                RecommendedFeature(
                    id=item.feature.id,
                    name=item.feature.name,
                    category=item.feature.category,
                    priority_score=item.feature.priority_score,
                )
                for item in items
            ]

    # PipelineRun is a separate, append-only log written unconditionally at the
    # end of every run (even a zero-request run) - unlike Roadmap, which is
    # wiped and recreated only when there's something schedulable. Using
    # Roadmap.created_at here caused "last run" to intermittently show as
    # unknown whenever the latest run didn't produce a fresh roadmap.
    latest_pipeline_run = db.query(PipelineRun).order_by(PipelineRun.run_at.desc()).first()

    return DashboardSummary(
        total_requests=total_requests,
        unique_features=unique_features,
        duplicate_requests=duplicate_requests,
        unprocessed_requests=unprocessed_requests,
        high_priority_features=high_priority_features,
        low_effort_high_value_features=low_effort_high_value_features,
        enterprise_requests=enterprise_requests,
        recommended_next_sprint=recommended_next_sprint,
        last_run_at=latest_pipeline_run.run_at if latest_pipeline_run else None,
        roadmap_summary=latest_pipeline_run.roadmap_summary if latest_pipeline_run else None,
    )
