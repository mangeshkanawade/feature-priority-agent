from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.dependencies import get_current_user
from app.routers import admin, auth, customers, dashboard, features, integrations, requests, roadmap

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Hackathon MVP: create tables directly rather than running migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Feature Request & Roadmap Prioritization Agent", lifespan=lifespan)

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


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
