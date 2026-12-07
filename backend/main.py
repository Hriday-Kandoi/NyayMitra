from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from backend.core.config import config
from backend.routers import case, ai, auth, marketplace, documents, precedents, alerts

load_dotenv()

app = FastAPI(
    title="NyayMitra API",
    description="AI-powered legal intelligence for Indian citizens",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=config.CORS_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
# eCourts lookup (/case) + user case CRUD (/api/cases)
app.include_router(case.router)
# AI chat (existing)
app.include_router(ai.router)
# AI chat history, streaming, analysis (new)
app.include_router(ai.api_router)
# Authentication
app.include_router(auth.router)
# Marketplace
app.include_router(marketplace.router)
# Document upload + plain-language summaries
app.include_router(documents.router)
# Court judgments (IndianKanoon)
app.include_router(precedents.router)
# Hearing reminders
app.include_router(alerts.router)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "NyayMitra API"}