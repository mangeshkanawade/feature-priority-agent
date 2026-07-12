from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RawRequest, SourceChannel
from app.schemas import BulkPasteIn, ManualRequestIn, RawRequestOut
from app.services import ingestion

router = APIRouter(prefix="/api/requests", tags=["requests"])


@router.get("", response_model=list[RawRequestOut])
def list_requests(db: Session = Depends(get_db)):
    return db.query(RawRequest).order_by(RawRequest.created_at.desc()).all()


@router.post("", response_model=RawRequestOut, status_code=201)
def create_request(payload: ManualRequestIn, db: Session = Depends(get_db)):
    """A single ad-hoc request added directly through the app, no CSV needed."""
    return ingestion.create_manual_request(db, payload)


@router.post("/sample-data")
def load_sample_data(db: Session = Depends(get_db)):
    """Step 1: seed the sample dataset (Dark Mode / PDF Export etc. across channels) from the spec doc."""
    count = ingestion.load_sample_data(db)
    return {"inserted": count}


@router.post("/upload")
async def upload_csv(file: UploadFile, db: Session = Depends(get_db)):
    """Step 1: collect requests from any text-based file - CSV, TXT (one request
    per line), or JSON (array of request objects). The file's content is sniffed
    to determine its format rather than trusting its name or extension, so this
    works regardless of what the file is called or saved as."""
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        count = ingestion.load_upload(db, contents)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"inserted": count}


@router.post("/bulk-paste")
def bulk_paste(payload: BulkPasteIn, db: Session = Depends(get_db)):
    """Step 1: quickly add several requests at once by pasting one per line."""
    source = payload.source or SourceChannel.MANUAL_ENTRY
    count = ingestion.load_bulk_text(db, payload.text, source)
    return {"inserted": count}
