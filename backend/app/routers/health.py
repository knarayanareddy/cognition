"""EP-18: GET /api/v1/health — Health check / system status (public, no auth)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings

router = APIRouter()


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Return system health status. Public endpoint — no auth required."""
    database_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database_status = "unavailable"

    return {
        "status": "healthy" if database_status == "healthy" else "degraded",
        "services": {
            "database": database_status,
            "calendar_api": "configured" if settings.google_client_id else "not_configured",
            "miro_mcp": "configured" if settings.miro_board_url else "not_configured",
            "websocket": "available",
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
