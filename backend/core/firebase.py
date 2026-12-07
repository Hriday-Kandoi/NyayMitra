"""Firebase Admin SDK setup, shared by every router.

Credentials, in order of preference:
1. FIREBASE_SERVICE_ACCOUNT_KEY_PATH: path to the downloaded service-account JSON
2. FIREBASE_PROJECT_ID + FIREBASE_CLIENT_EMAIL + FIREBASE_PRIVATE_KEY (for hosts
   where you can only set env vars, e.g. Cloud Run, Render)
With neither, the app runs in mock mode: Firestore is None and authenticated
routes answer 503.
"""

import logging
from typing import Any, Optional

import firebase_admin
from fastapi import Header, HTTPException
from firebase_admin import auth, credentials, firestore

from backend.core.config import config

logger = logging.getLogger("nyaymitra.firebase")


def _build_credentials() -> Optional[credentials.Base]:
    if config.FIREBASE_SERVICE_ACCOUNT_KEY_PATH:
        return credentials.Certificate(config.FIREBASE_SERVICE_ACCOUNT_KEY_PATH)
    if config.FIREBASE_PROJECT_ID and config.FIREBASE_CLIENT_EMAIL and config.FIREBASE_PRIVATE_KEY:
        info: dict[str, Any] = {
            "type": "service_account",
            "project_id": config.FIREBASE_PROJECT_ID,
            "client_email": config.FIREBASE_CLIENT_EMAIL,
            "private_key": config.FIREBASE_PRIVATE_KEY,
            "token_uri": "https://oauth2.googleapis.com/token",
        }
        return credentials.Certificate(info)
    return None


def init_firebase() -> bool:
    """Initialise the default Firebase app once. Returns True when Firebase is usable."""
    if firebase_admin._apps:
        return True
    try:
        cred = _build_credentials()
    except Exception as exc:  # malformed key file or private key
        logger.warning("Firebase credentials invalid, running in mock mode: %s", exc)
        return False
    if cred is None:
        logger.warning("Firebase credentials not configured, running in mock mode")
        return False
    options = {"storageBucket": config.FIREBASE_STORAGE_BUCKET} if config.FIREBASE_STORAGE_BUCKET else None
    firebase_admin.initialize_app(cred, options)
    logger.info("Firebase Admin SDK initialised for project %s", config.FIREBASE_PROJECT_ID or "(from key file)")
    return True


FIREBASE_ENABLED = init_firebase()


def get_db():
    """Firestore client, or None in mock mode."""
    if not FIREBASE_ENABLED:
        return None
    try:
        return firestore.client()
    except Exception as exc:
        logger.warning("Firestore client unavailable: %s", exc)
        return None


async def verify_firebase_token(authorization: Optional[str] = Header(None)) -> str:
    """FastAPI dependency: `Authorization: Bearer <Firebase ID token>` -> user uid."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header is required")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid Authorization header format. Use: Bearer <token>")

    if not FIREBASE_ENABLED:
        raise HTTPException(status_code=503, detail="Firebase is not configured")

    try:
        decoded = auth.verify_id_token(parts[1])
    except auth.ExpiredIdTokenError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except auth.InvalidIdTokenError:
        raise HTTPException(status_code=401, detail="Invalid or malformed token")
    except Exception:
        raise HTTPException(status_code=401, detail="Token verification failed")

    uid = decoded.get("uid")
    if not uid:
        raise HTTPException(status_code=401, detail="Invalid token: no UID found")
    return uid


async def current_user(authorization: Optional[str] = Header(None)) -> str:
    """Signed-in user's uid for routes that cost money (AI, uploads, search).

    Local development without Firebase credentials stays open ("anonymous") so the
    app can be tried without setup; anywhere else a missing Firebase config is a 503,
    never a silently open API.
    """
    if not FIREBASE_ENABLED:
        if config.is_development:
            return "anonymous"
        raise HTTPException(status_code=503, detail="Sign-in is not configured on the server")
    return await verify_firebase_token(authorization)
