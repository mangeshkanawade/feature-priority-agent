from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PipelineRun
from app.schemas import PipelineRunDetailOut, PipelineRunSummaryOut

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[PipelineRunSummaryOut])
def list_pipeline_runs(db: Session = Depends(get_db)):
    """Most-recent-first log of pipeline runs. Summary fields only - the
    feature_snapshot payload is only returned by the detail endpoint below,
    keeping this list endpoint light even with many runs."""
    return db.query(PipelineRun).order_by(PipelineRun.run_at.desc()).all()


@router.get("/{run_id}", response_model=PipelineRunDetailOut)
def get_pipeline_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Pipeline run not found")
    return run
