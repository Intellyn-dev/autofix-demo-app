"""Demo FastAPI app — consumes autofix-demo-lib.

BUG: still calls get_user_by_id (removed in demo-lib v2.0.0).
AutoFix should detect this and open PRs in both repos.
"""
from __future__ import annotations

import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

# Optional Sentry integration (for live monitoring mode)
_SENTRY_DSN = os.getenv("SENTRY_DSN")
if _SENTRY_DSN:
    import sentry_sdk
    sentry_sdk.init(dsn=_SENTRY_DSN, traces_sample_rate=0.1)

import autofix_demo_lib as lib

app = FastAPI(title="AutoFix Demo App", version="1.0.0")
logger = logging.getLogger(__name__)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/users/{user_id}")
def get_user(user_id: int):
    """Get a user by ID.

    BUG: calls lib.get_user_by_id which no longer exists in demo-lib v2.0.0
    Should call lib.fetch_user instead.
    """
    try:
        # ← THIS IS THE BUG: should be lib.fetch_user(user_id)
        user = lib.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return {"id": user.id, "name": user.name, "email": user.email}
    except AttributeError as exc:
        logger.error("AttributeError in get_user: %s", exc, exc_info=True)
        # Re-raise so Sentry captures it (if configured)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/users")
def list_users():
    """List all active users."""
    return {"users": [
        {"id": u.id, "name": u.name, "email": u.email}
        for u in lib.list_users()
    ]}
