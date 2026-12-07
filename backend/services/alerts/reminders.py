"""Daily hearing reminders.

A Vercel cron calls GET /alerts/run once a day. For every user with reminders on,
each tracked case whose next hearing is N days away (N in the user's days_before)
gets one email. A marker document makes re-runs on the same day send nothing twice.
Email goes through Resend (https://resend.com) when RESEND_API_KEY is set;
otherwise reminders are only logged.
"""

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import httpx

from backend.core.config import config
from backend.models.alerts import AlertSettings, ReminderRunResult

logger = logging.getLogger("nyaymitra.reminders")

IST = timezone(timedelta(hours=5, minutes=30))
DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %B %Y", "%d %b %Y")


def parse_hearing_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        return None


def today_ist() -> date:
    return datetime.now(IST).date()


def build_email(case: dict, hearing: date, days: int) -> tuple[str, str]:
    when = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
    title = case.get("filing_number") or case.get("cnr_number") or "your case"
    subject = f"Hearing {when}: {title} on {hearing.strftime('%d %b %Y')}"
    body = (
        f"Namaste,\n\nThis is a reminder from NyayMitra that your hearing is {when}.\n\n"
        f"Case: {case.get('case_type', '')} {title}\n"
        f"Court: {case.get('court_name', 'not recorded')}\n"
        f"Date: {hearing.strftime('%A, %d %B %Y')}\n"
        f"Parties: {case.get('petitioner', '')} vs {case.get('respondent', '')}\n\n"
        "Please confirm the time and courtroom with your advocate or the court's cause list.\n\n"
        "This is legal information, not legal advice. Please consult a licensed advocate "
        "for your specific situation.\n"
    )
    return subject, body


async def send_email(to: str, subject: str, body: str) -> bool:
    if not config.RESEND_API_KEY:
        logger.info("Reminder (email not configured) to %s: %s", to, subject)
        return False
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"},
            json={"from": config.REMINDER_FROM_EMAIL, "to": [to], "subject": subject, "text": body},
        )
        res.raise_for_status()
    return True


def get_settings(db, uid: str) -> AlertSettings:
    doc = db.collection("users").document(uid).collection("settings").document("alerts").get()
    return AlertSettings(**doc.to_dict()) if doc.exists else AlertSettings()


def save_settings(db, uid: str, settings: AlertSettings) -> AlertSettings:
    db.collection("users").document(uid).collection("settings").document("alerts").set(
        settings.model_dump(mode="json")
    )
    return settings


async def run_reminders(db, today: Optional[date] = None) -> ReminderRunResult:
    today = today or today_ist()
    users_checked = sent = skipped = 0

    for user_doc in db.collection("users").stream():
        uid = user_doc.id
        settings = get_settings(db, uid)
        if not settings.email_enabled or not settings.email:
            continue
        users_checked += 1
        user_ref = db.collection("users").document(uid)

        for case_doc in user_ref.collection("cases").stream():
            case = case_doc.to_dict() or {}
            hearing = parse_hearing_date(case.get("next_hearing_date"))
            if not hearing:
                continue
            days = (hearing - today).days
            if days not in settings.days_before:
                continue

            marker = user_ref.collection("alerts_sent").document(f"{case_doc.id}_{hearing.isoformat()}_{days}")
            if marker.get().exists:
                skipped += 1
                continue

            subject, body = build_email(case, hearing, days)
            try:
                delivered = await send_email(settings.email, subject, body)
            except httpx.HTTPError as exc:
                logger.warning("Reminder email to user %s failed: %s", uid, exc)
                continue
            marker.set({"sent_at": datetime.now(timezone.utc), "delivered": delivered, "subject": subject})
            sent += 1

    return ReminderRunResult(
        users_checked=users_checked,
        reminders_sent=sent,
        skipped_already_sent=skipped,
        email_configured=bool(config.RESEND_API_KEY),
    )
