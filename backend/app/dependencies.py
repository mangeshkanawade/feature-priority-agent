"""Auth-free shared request dependencies. `get_current_user` (JWT-based) was
removed when the app went public - see security.py's docstring."""

from datetime import timedelta

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RateLimitEntry, utcnow

# Public-demo abuse prevention on the one endpoint that spends real Claude
# tokens (POST /api/features/run-pipeline). Deliberately tight since this is
# a temporary LinkedIn test, not a permanent public product.
RATE_LIMIT_WINDOW_MINUTES = 30
RATE_LIMIT_MAX_REQUESTS = 3


def get_client_ip(request: Request) -> str:
    """Vercel's serverless functions sit behind a proxy, so `request.client.host`
    alone reflects the proxy hop, not the real visitor - the real IP is the
    first entry in the `x-forwarded-for` chain (client, proxy1, proxy2, ...)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_rate_limit(request: Request, db: Session = Depends(get_db)) -> None:
    ip = get_client_ip(request)
    window_start = utcnow() - timedelta(minutes=RATE_LIMIT_WINDOW_MINUTES)
    recent_count = (
        db.query(RateLimitEntry)
        .filter(RateLimitEntry.ip_address == ip, RateLimitEntry.created_at >= window_start)
        .count()
    )
    if recent_count >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "rate_limited",
                "message": (
                    f"You've hit the demo limit of {RATE_LIMIT_MAX_REQUESTS} pipeline runs per "
                    f"{RATE_LIMIT_WINDOW_MINUTES} minutes. Please try again later."
                ),
                "retry_after_minutes": RATE_LIMIT_WINDOW_MINUTES,
            },
        )
    # Recorded only once under the limit, so a 429'd request never counts
    # against itself - the window self-heals as old rows age out.
    db.add(RateLimitEntry(ip_address=ip))
    db.commit()
