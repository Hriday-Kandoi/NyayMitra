"""All Gemini calls for NyayMitra live here (google-genai SDK)."""

import json
from typing import Any, AsyncGenerator, Optional

from google import genai
from google.genai import types

from backend.core.config import config
from backend.models.case import CaseResponse

DISCLAIMER = (
    "This is legal information, not legal advice. "
    "Please consult a licensed advocate for your specific situation."
)

SYSTEM_PROMPT = f"""You are NyayMitra, a knowledgeable Indian legal information assistant.
You help ordinary Indian citizens understand their legal situation, rights, and options.

Your rules:
- Explain legal concepts in simple, clear language, in Hindi or English to match the user
- Cite specific statutory sections (BNS/BNSS/BSA and, for older matters, IPC/CrPC/CPC) or real court judgments when relevant
- Never give legal advice; give legal information only
- Always end responses with: "{DISCLAIMER}"
- Be empathetic: most users are stressed and confused about their legal situation
- Keep responses concise and actionable

You are NOT a licensed advocate. You help people understand, not represent them."""

_client: Optional[genai.Client] = None


def get_client() -> genai.Client:
    """Create the Gemini client lazily so the app starts without a key."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def build_case_context(case: CaseResponse) -> str:
    return f"""

ACTIVE CASE CONTEXT:
- Case: {case.case_type} | {case.filing_number}
- Court: {case.court_name}
- Judge: {case.judge_name or 'Not assigned'}
- Petitioner: {case.petitioner}
- Respondent: {case.respondent}
- Status: {case.status}
- Next Hearing: {case.next_hearing_date or 'Not scheduled'}
- Last Order: {case.last_order or 'None'}
"""


def build_contents(conversation_history: list[dict[str, str]], user_message: str) -> list[types.Content]:
    """Convert {role, content} messages into Gemini contents ('assistant' -> 'model')."""
    contents = [
        types.Content(
            role="model" if msg.get("role") == "assistant" else "user",
            parts=[types.Part(text=msg.get("content", ""))],
        )
        for msg in conversation_history
        if msg.get("content")
    ]
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))
    return contents


def disclaimer_suffix(full_text: str) -> str:
    """Text to append so the answer ends with the disclaimer ('' if already present)."""
    if DISCLAIMER in full_text:
        return ""
    return f"\n\n{DISCLAIMER}"


async def chat_with_gemini(
    user_message: str,
    case: Optional[CaseResponse] = None,
    conversation_history: Optional[list[dict[str, str]]] = None,
    model: Optional[str] = None,
    extra_context: str = "",
) -> AsyncGenerator[str, None]:
    """Stream a Gemini answer, optionally grounded in a case and related judgments.
    Always ends with the disclaimer."""
    system = SYSTEM_PROMPT + (build_case_context(case) if case else "") + extra_context
    contents = build_contents(conversation_history or [], user_message)

    stream = await get_client().aio.models.generate_content_stream(
        model=model or config.GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=system),
    )

    full_text = ""
    async for chunk in stream:
        text = chunk.text or ""
        if text:
            full_text += text
            yield text

    suffix = disclaimer_suffix(full_text)
    if suffix:
        yield suffix


async def generate_json(prompt: str, model: Optional[str] = None) -> dict[str, Any]:
    """One-shot structured answer. Returns {} if the model output is not valid JSON."""
    response = await get_client().aio.models.generate_content(
        model=model or config.GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
        ),
    )
    try:
        data = json.loads(response.text or "")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


DOCUMENT_PROMPT = """Read the attached Indian legal document (it may be an FIR, summons,
legal notice, court order, chargesheet, agreement or similar) and explain it to a
non-lawyer.

Return JSON with exactly these keys:
- document_type: string (e.g. "FIR", "Summons", "Legal notice", "Court order")
- title: short title
- summary: 3 to 6 plain sentences on what the document says and what it means for the reader
- key_points: list of strings (sections of law cited, amounts, allegations, orders)
- parties: list of strings, each "Name: role"
- deadlines: list of {{"date": string or null, "description": string}} for every date by which
  someone must act or appear
- next_steps: list of practical steps the reader can take (information, not advice)

Write every value in {language}. If the file is not a legal document or is unreadable,
set document_type to "Unknown" and explain in summary. Do not invent facts that are
not in the document."""

LANGUAGE_NAMES = {"en": "simple English", "hi": "simple Hindi (Devanagari script)"}


async def summarize_document(data: bytes, mime_type: str, language: str = "en") -> dict[str, Any]:
    """Plain-language summary of a PDF or image, as a dict (empty if the model output is unusable)."""
    response = await get_client().aio.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=[
            types.Part.from_bytes(data=data, mime_type=mime_type),
            DOCUMENT_PROMPT.format(language=LANGUAGE_NAMES.get(language, LANGUAGE_NAMES["en"])),
        ],
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
        ),
    )
    try:
        parsed = json.loads(response.text or "")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
