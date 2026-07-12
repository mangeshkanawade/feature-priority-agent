"""Vercel Python serverless entrypoint. Not exercised locally (run via
`uvicorn app.main:app` for dev instead) - kept for when you deploy the
backend as a second Vercel project alongside the Angular frontend."""

from app.main import app  # noqa: F401
