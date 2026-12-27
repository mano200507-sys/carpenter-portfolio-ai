from __future__ import annotations

import re
import sqlite3
from urllib.parse import quote

import httpx

from app.config import Settings
from app.schemas import ChatMessage, ChatResponse

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "custom_furniture": (
        "table",
        "dining",
        "bed",
        "chair",
        "sofa",
        "desk",
        "bookshelf",
        "shelf",
        "furniture",
        "cabinet",
        "teak",
        "टेबल",
        "बेड",
        "कुर्सी",
        "फर्नीचर",
    ),
    "home_interiors": (
        "wardrobe",
        "cupboard",
        "closet",
        "kitchen",
        "modular",
        "interior",
        "loft",
        "tv unit",
        "panel",
        "almirah",
        "वार्डरोब",
        "किचन",
        "इंटीरियर",
        "अलमारी",
    ),
    "repairs": (
        "repair",
        "fix",
        "broken",
        "hinge",
        "lock",
        "door",
        "polish",
        "alignment",
        "squeak",
        "drawer",
        "termite",
        "मरम्मत",
        "रिपेयर",
        "दरवाजा",
        "पॉलिश",
        "ताला",
    ),
}

PRICE_QUERY_PATTERNS = re.compile(
    r"\b(price|cost|quote|rate|how much|budget|charges?|fees?|rupees?|rs\.?|inr|₹|\$)\b"
    r"|कितना|कीमत|रेट|खर्च|दाम",
    re.IGNORECASE,
)

HANDOFF_INTENT_PATTERNS = re.compile(
    r"\b(whatsapp|call|contact|book|visit|summary|ready|send|talk|speak|consultation)\b"
    r"|व्हाट्सएप|कॉल|बात|संपर्क|बुक|विजिट",
    re.IGNORECASE,
)

TIMELINE_PATTERNS = re.compile(
    r"\b(week|month|today|tomorrow|urgent|soon|days?|asap|next|this)\b"
    r"|हफ्ते|महीने|आज|कल|जल्दी",
    re.IGNORECASE,
)

SIZE_PATTERNS = re.compile(
    r"\b(\d+[\s-]*(ft|feet|foot|cm|mm|inch|in|door|seater|x\s*\d+))\b|दरवाजे|सीटर|फुट",
    re.IGNORECASE,
)

FORBIDDEN_PRICE_OUTPUT = re.compile(
    r"(₹|\$|€|£|rs\.?\s*\d|inr\s*\d|\d+\s*/-|\b\d+(?:\.\d+)?k\b"
    r"|\b\d+(?:,\d+)*\s*(rupees|rs|inr|dollars|usd)\b"
    r"|\b(hundred|thousand|lakhs?|crores?)\s+(rupees|rs|inr|dollars|usd)\b"
    r"|\b(by|on)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow)\b"
    r"|\b(ready\s+)?(in|within)\s+\d+\s*(days?|weeks?|months?)\b"
    r"|\bguaranteed\b)",
    re.IGNORECASE,
)


class AIProviderUnavailableError(RuntimeError):
    """Raised when a configured external AI provider fails or times out."""


def detect_category(text: str) -> str:
    lowered = text.lower()
    scores: dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if kw.isascii():
                if re.search(rf"\b{re.escape(kw)}\b", lowered):
                    score += 1
            elif kw in lowered:
                score += 1
        if score:
            scores[category] = score
    if not scores:
        return "unknown"
    return max(scores, key=lambda key: scores[key])


def find_matching_projects(conn: sqlite3.Connection, category: str) -> list[str]:
    if category in CATEGORY_KEYWORDS:
        rows = conn.execute(
            """
            SELECT id FROM projects
            WHERE published = 1 AND category = ?
            ORDER BY featured DESC, sort_order ASC
            LIMIT 3
            """,
            (category,),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT id FROM projects
            WHERE published = 1 AND featured = 1
            ORDER BY sort_order ASC
            LIMIT 2
            """
        ).fetchall()
    return [str(row["id"]) for row in rows]


def _category_label(category: str, is_local: bool) -> str:
    labels_en = {
        "custom_furniture": "Custom Furniture",
        "home_interiors": "Home Interiors",
        "repairs": "Repairs",
        "unknown": "General Carpentry",
    }
    labels_local = {
        "custom_furniture": "कस्टम फर्नीचर",
        "home_interiors": "होम इंटीरियर",
        "repairs": "रिपेयर / मरम्मत",
        "unknown": "सामान्य कारपेंटरी काम",
    }
    return (labels_local if is_local else labels_en).get(category, "General Carpentry")


def build_draft_summary(
    user_messages: list[str],
    category: str,
    language: str,
    settings: Settings,
) -> str:
    is_local = language != "en"
    combined = " | ".join(msg.strip() for msg in user_messages if msg.strip())
    short_need = combined[:320] + ("…" if len(combined) > 320 else "")
    cat_label = _category_label(category, is_local)

    if is_local:
        return (
            f"नमस्ते, मुझे कारपेंटरी काम के लिए जानकारी चाहिए:\n"
            f"काम का प्रकार: {cat_label}\n"
            f"विवरण: {short_need}\n"
            f"इलाका: [अपना इलाका लिखें]\n"
            f"कृपया उपलब्धता और आगे के चरण बताएं।"
        )

    return (
        f"Hi {settings.business_name}, I'd like to inquire about carpentry work:\n"
        f"Work type: {cat_label}\n"
        f"Details: {short_need}\n"
        f"Area: [Add your area]\n"
        f"Please share availability for a consultation or next steps."
    )


def build_whatsapp_url(settings: Settings, summary: str) -> str:
    digits = settings.whatsapp_digits
    encoded = quote(summary, safe="")
    if digits:
        return f"https://wa.me/{digits}?text={encoded}"
    return f"https://wa.me/?text={encoded}"


def _build_deterministic_reply(
    messages: list[ChatMessage],
    language: str,
    category: str,
    settings: Settings,
) -> ChatResponse:
    user_messages = [m.content.strip() for m in messages if m.role == "user"]
    combined_text = " ".join(user_messages)
    latest_text = user_messages[-1] if user_messages else ""
    is_local = language != "en"

    asked_price = bool(PRICE_QUERY_PATTERNS.search(latest_text)) or bool(
        PRICE_QUERY_PATTERNS.search(combined_text)
    )
    wants_handoff = bool(HANDOFF_INTENT_PATTERNS.search(latest_text))
    has_details = bool(SIZE_PATTERNS.search(combined_text)) or bool(
        TIMELINE_PATTERNS.search(combined_text)
    )
    handoff_ready = (
        wants_handoff
        or len(user_messages) >= 2
        or (category != "unknown" and has_details)
    )

    price_note_en = (
        "I can't quote prices or exact dates directly because cost depends on wood, dimensions, "
        "and finish — the carpenter will confirm a proper estimate after reviewing your need. "
    )
    price_note_local = (
        "मैं यहाँ सीधे कीमत या पक्की तारीख नहीं बता सकता क्योंकि खर्च लकड़ी, साइज और फिनिश पर "
        "निर्भर करता है — कारपेंटर आपका विवरण देखकर सही अनुमान बताएंगे। "
    )

    if handoff_ready:
        summary = build_draft_summary(user_messages, category, language, settings)
        wa_url = build_whatsapp_url(settings, summary)
        if is_local:
            prefix = price_note_local if asked_price else ""
            reply = (
                f"{prefix}मैंने आपकी जानकारी का संक्षिप्त सारांश तैयार कर दिया है। "
                "नीचे इसे जांचें या बदलें, फिर WhatsApp पर भेजें या सीधे कॉल करें।"
            )
        else:
            prefix = price_note_en if asked_price else ""
            reply = (
                f"{prefix}I've prepared a plain-language summary of your request below. "
                "Review or edit it anytime, then tap Send on WhatsApp or Call Now."
            )
        return ChatResponse(
            reply=reply,
            status="completed",
            handoff_ready=True,
            draft_summary=summary,
            whatsapp_url=wa_url,
            matched_projects=[],
        )

    if is_local:
        prefix = price_note_local if asked_price else ""
        if category == "unknown":
            reply = (
                f"{prefix}मैं मदद करने के लिए तैयार हूँ! यह काम कस्टम फर्नीचर, "
                "होम इंटीरियर या रिपेयर में से किससे जुड़ा है? कृपया थोड़ा साइज और अपना इलाका भी बताएं।"
            )
        else:
            reply = (
                f"{prefix}बढ़िया, यह {_category_label(category, True)} से जुड़ा काम है। "
                "कृपया अनुमानित साइज, पसंदीदा समय (कब तक चाहिए) और अपना इलाका बताएं "
                "ताकि मैं आपका WhatsApp सारांश तैयार कर सकूँ।"
            )
    else:
        prefix = price_note_en if asked_price else ""
        if category == "unknown":
            reply = (
                f"{prefix}Happy to help! Is this for custom furniture, home interiors, "
                "or a repair? Share a quick description, rough size, and your area so I can "
                "prepare your summary."
            )
        else:
            reply = (
                f"{prefix}Got it — this sounds like {_category_label(category, False)}. "
                "Roughly what size/details are you looking for, what area are you in, "
                "and when would you like to start?"
            )

    return ChatResponse(
        reply=reply,
        status="qualifying",
        handoff_ready=False,
        draft_summary=None,
        whatsapp_url=None,
        matched_projects=[],
    )


def _call_external_provider(
    conn: sqlite3.Connection,
    messages: list[ChatMessage],
    language: str,
    settings: Settings,
) -> str:
    endpoint = settings.ai_provider_base_url.rstrip("/") + "/chat/completions"
    rows = conn.execute(
        "SELECT title_en, category FROM projects WHERE published = 1 "
        "ORDER BY sort_order ASC LIMIT 10"
    ).fetchall()
    project_context = ", ".join(f"{r['title_en']} ({r['category']})" for r in rows) or "None yet"
    system_prompt = (
        f"You are a helpful inquiry assistant for {settings.business_name}, a carpenter offering "
        "custom furniture, home interiors, and repairs. Keep replies concise (2-3 sentences). "
        f"Known portfolio items: {project_context}. "
        "Ask short qualifying questions (work type, rough size, area, timeline). "
        "STRICT RULE: Never quote prices, estimates, or promise delivery dates. "
        f"Respond in language code '{language}'."
    )
    payload = {
        "model": settings.ai_provider_model or "gpt-4o-mini",
        "messages": [{"role": "system", "content": system_prompt}]
        + [{"role": m.role, "content": m.content} for m in messages],
        "temperature": 0.3,
        "max_tokens": 220,
    }
    headers = {
        "Authorization": f"Bearer {settings.ai_provider_api_key}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(endpoint, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return str(data["choices"][0]["message"]["content"]).strip()
    except Exception as exc:  # noqa: BLE001
        raise AIProviderUnavailableError("External AI provider request failed") from exc


def run_ai_helper(
    conn: sqlite3.Connection,
    messages: list[ChatMessage],
    language: str,
    settings: Settings,
) -> tuple[ChatResponse, str]:
    user_messages = [m.content for m in messages if m.role == "user"]
    category = detect_category(" ".join(user_messages))
    matched_projects = find_matching_projects(conn, category)

    response = _build_deterministic_reply(messages, language, category, settings)

    if settings.ai_provider_api_key and settings.ai_provider_base_url:
        external_text = _call_external_provider(conn, messages, language, settings)
        no_quotes = settings.pricing_policy in {"no_quotes", "pending_owner_decision"}
        if external_text and not (no_quotes and FORBIDDEN_PRICE_OUTPUT.search(external_text)):
            response = response.model_copy(update={"reply": external_text})

    response = response.model_copy(update={"matched_projects": matched_projects})
    return response, category
