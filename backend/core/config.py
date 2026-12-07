import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Gemini
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    # Model ids: check https://ai.google.dev/gemini-api/docs/models before changing defaults
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GEMINI_MODEL_PRO: str = os.getenv("GEMINI_MODEL_PRO", "gemini-2.5-pro")

    # Firebase
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "")
    FIREBASE_CLIENT_EMAIL: str = os.getenv("FIREBASE_CLIENT_EMAIL", "")
    FIREBASE_PRIVATE_KEY: str = os.getenv("FIREBASE_PRIVATE_KEY", "").replace("\\n", "\n")
    FIREBASE_SERVICE_ACCOUNT_KEY_PATH: str = os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY_PATH", "")
    FIREBASE_STORAGE_BUCKET: str = os.getenv("FIREBASE_STORAGE_BUCKET", "")

    # Legal APIs
    ECOURTS_API_KEY: str = os.getenv("ECOURTS_API_KEY", "")
    INDIANKANOON_API_TOKEN: str = os.getenv("INDIANKANOON_API_TOKEN", "")

    # Hearing reminders
    CRON_SECRET: str = os.getenv("CRON_SECRET", "")  # Vercel sends it as a Bearer token to cron routes
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "")
    REMINDER_FROM_EMAIL: str = os.getenv("REMINDER_FROM_EMAIL", "NyayMitra <onboarding@resend.dev>")

    # App
    # Comma-separated browser origins allowed to call the API, e.g. https://nyaymitra.vercel.app
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:3001,http://localhost:3002,http://localhost:3003",
        ).split(",")
        if o.strip()
    ]
    # Optional regex for extra origins, e.g. Vercel preview URLs: https://nyaymitra-.*\.vercel\.app
    CORS_ORIGIN_REGEX: str = os.getenv("CORS_ORIGIN_REGEX", "")
    API_URL: str = os.getenv("NEXT_PUBLIC_API_URL", "http://localhost:8000")
    ENV: str = os.getenv("NODE_ENV", "development")

    @property
    def is_development(self) -> bool:
        return self.ENV == "development"

config = Config()