from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Feature, Status, utcnow
from app.schemas import FeatureDetailOut, FeatureOut, FeatureStatusUpdate, PipelineRunResult
from app.services.pipeline import run_pipeline

router = APIRouter(prefix="/api/features", tags=["features"])


@router.get("", response_model=list[FeatureOut])
def list_features(db: Session = Depends(get_db)):
    return db.query(Feature).order_by(Feature.priority_score.desc().nulls_last()).all()


@router.post("/run-pipeline", response_model=PipelineRunResult)
def trigger_pipeline(db: Session = Depends(get_db)):
    """Steps 3-10: consolidate, categorize, assess impact/effort, score, recommend, and
    build the roadmap from whatever raw requests currently exist."""
    features = run_pipeline(db)
    return PipelineRunResult(features_processed=len(features), features=features)


@router.get("/{feature_id}", response_model=FeatureDetailOut)
def get_feature(feature_id: int, db: Session = Depends(get_db)):
    feature = db.query(Feature).filter(Feature.id == feature_id).first()
    if not feature:
        raise HTTPException(status_code=404, detail="Feature not found")
    return feature


@router.patch("/{feature_id}/status", response_model=FeatureOut)
def update_feature_status(feature_id: int, payload: FeatureStatusUpdate, db: Session = Depends(get_db)):
    feature = db.query(Feature).filter(Feature.id == feature_id).first()
    if not feature:
        raise HTTPException(status_code=404, detail="Feature not found")

    previous_status = feature.status
    feature.status = payload.status

    if payload.status == Status.SHIPPED and previous_status != Status.SHIPPED:
        feature.delivered_at = utcnow()
    elif payload.status != Status.SHIPPED and previous_status == Status.SHIPPED:
        feature.delivered_at = None

    db.commit()
    db.refresh(feature)
    return feature
