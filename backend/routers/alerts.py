import secrets
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException

from backend.core.config import config
from backend.core.firebase import get_db, verify_firebase_token
from backend.models.alerts import AlertSettings, ReminderRunResult
from backend.services.alerts import reminders

router = APIRouter(prefix="/alerts", tags=["Alerts"])


def _db():
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Firestore service is unavailable")
    return db


@router.get("/settings", response_model=AlertSettings)
async def get_settings(uid: str = Depends(verify_firebase_token)) -> AlertSettings:
    return reminders.get_settings(_db(), uid)


@router.put("/settings", response_model=AlertSettings)
async def put_settings(settings: AlertSettings, uid: str = Depends(verify_firebase_token)) -> AlertSettings:
    if settings.email_enabled and not settings.email:
        raise HTTPException(status_code=400, detail="Add an email address to turn on reminders")
    return reminders.save_settings(_db(), uid, settings)


@router.get("/run", response_model=ReminderRunResult)
async def run(authorization: Optional[str] = Header(None)) -> ReminderRunResult:
    """Daily job, called by Vercel Cron with `Authorization: Bearer <CRON_SECRET>`."""
    expected = f"Bearer {config.CRON_SECRET}"
    if not config.CRON_SECRET or not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return await reminders.run_reminders(_db())
