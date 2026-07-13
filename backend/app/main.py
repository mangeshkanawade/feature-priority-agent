import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import claude_client
from app.config import get_settings
from app.database import Base, engine
from app.dependencies import get_current_user
from app.routers import admin, auth, customers, dashboard, features, history, integrations, requests, roadmap

logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Hackathon MVP: create tables directly rather than running migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="RoadmapIQ.io - From Customer Feedback to Product Roadmap", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Public - no auth required.
app.include_router(auth.router)

# Everything else requires a logged-in user.
_protected = [Depends(get_current_user)]
app.include_router(requests.router, dependencies=_protected)
app.include_router(features.router, dependencies=_protected)
app.include_router(roadmap.router, dependencies=_protected)
app.include_router(dashboard.router, dependencies=_protected)
app.include_router(customers.router, dependencies=_protected)
app.include_router(admin.router, dependencies=_protected)
app.include_router(integrations.router, dependencies=_protected)
app.include_router(history.router, dependencies=_protected)


@app.get("/api/health")
def health_check():
    """Public, no-auth status check the frontend polls to show whether the API,
    its database, and the Anthropic connection are all actually reachable -
    not just whether the process is up. Each sub-check is independent so one
    failing doesn't hide the status of the others."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database_status = "ok"
    except Exception as exc:
        logger.warning("Health check: database unreachable: %s", exc)
        database_status = "error"

    try:
        claude_client.check_connection()
        anthropic_status = "ok"
    except Exception as exc:
        logger.warning("Health check: Anthropic unreachable: %s", exc)
        anthropic_status = "error"

    return {
        "status": "ok",
        "database": database_status,
        "anthropic": anthropic_status,
    }
