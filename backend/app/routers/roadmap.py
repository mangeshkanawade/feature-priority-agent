from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Roadmap
from app.schemas import RoadmapOut
from app.services import export as export_service

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])


@router.get("/latest", response_model=RoadmapOut)
def get_latest_roadmap(db: Session = Depends(get_db)):
    """Step 10 output: the most recently generated sprint plan."""
    roadmap = db.query(Roadmap).order_by(Roadmap.created_at.desc()).first()
    if not roadmap:
        raise HTTPException(status_code=404, detail="No roadmap has been generated yet. Run the pipeline first.")
    return roadmap


def _get_latest_roadmap_or_404(db: Session) -> Roadmap:
    roadmap = db.query(Roadmap).order_by(Roadmap.created_at.desc()).first()
    if not roadmap:
        raise HTTPException(status_code=404, detail="No roadmap has been generated yet. Run the pipeline first.")
    return roadmap


@router.get("/latest/export/jira.csv")
def export_latest_roadmap_jira_csv(db: Session = Depends(get_db)):
    roadmap = _get_latest_roadmap_or_404(db)
    csv_text = export_service.build_jira_csv(roadmap.items)
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=roadmap-jira-import.csv"},
    )


@router.get("/latest/export/jira.json")
def export_latest_roadmap_jira_json(db: Session = Depends(get_db)):
    roadmap = _get_latest_roadmap_or_404(db)
    return export_service.build_export_json(roadmap.items)
