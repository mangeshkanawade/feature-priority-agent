from fastapi import APIRouter, Depends
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer, Feature, RawRequest, Roadmap, RoadmapItem

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/clear-all-data")
def clear_all_data(db: Session = Depends(get_db)):
    """Destructive: wipes all request/feature/roadmap/customer data. The
    frontend is responsible for confirming with the user before calling this -
    the `users` table is deliberately left untouched so this can't wipe your
    own login mid-session."""
    db.execute(delete(RoadmapItem))
    db.execute(delete(Roadmap))
    db.execute(delete(RawRequest))
    db.execute(delete(Feature))
    db.execute(delete(Customer))
    db.commit()
    return {"status": "cleared"}
