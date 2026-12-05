"""Gemini AI and safety-net scam analysis engine for PAUSE BEFORE YOU PAY."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from src.schemas import (
    GeminiScamOutput,
    ManipulationTactics,
    ScamAnalysisResult,
    TacticStatus,
    score_to_risk_level,
)

MAX_INPUT_CHARS = 12000
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash")

SUPPORTED_CHANNELS = [
    "Auto-detect",
    "WhatsApp Message",
    "SMS",
    "Call Transcript",
    "Email",
]

SYSTEM_INSTRUCTION = """You are PAUSE BEFORE YOU PAY, an expert Indian cyber-safety AI protector specializing in detecting Digital Arrest scams, fake Police/CBI/ED/NCB/TRAI/Customs/RBI impersonation, and financial/OTP extortion in India.

Your audience may be a panicked victim or an anxious family member right in the middle of a scam call or threatening message.

Analyze the user's pasted SMS, WhatsApp message, email, or call transcript carefully and return ONLY valid JSON matching the required schema.

Evaluation guidelines:
1. Check all 6 manipulation tactics explicitly:
   - authority_impersonation: Claims to be Police, CBI, Crime Branch, ED, NCB, TRAI, RBI, Income Tax, Customs, FedEx/DHL security, or Supreme/High Court.
   - fear_tactics: Claims of arrest warrants, drug parcels, money laundering, PMLA, hawala, SIM misuse, or ruined reputation.
   - urgency_and_threats: Countdowns ("within 2 hours", "30 minutes"), immediate arrest, bank freeze, or non-bailable action.
   - requests_for_money: Asking to transfer money for "RBI verification", "escrow", "bail surety", "clearance fee", "fine", or "safe account".
   - requests_for_otp_or_personal_info: Asking for OTP, PIN, CVV, net-banking login, Aadhaar/PAN photos, bank balances, or screen sharing (AnyDesk/TeamViewer).
   - isolation_tactics: Telling the victim to stay on video/audio call, lock the room, not tell family/friends/bank staff/lawyers, or claiming "national security secrecy".

2. Calibration:
   - If multiple Digital Arrest markers appear (e.g., fake police/CBI + video call/isolation + warrant + money transfer), score 85-100 ("Critical Scam") and set is_digital_arrest_pattern=true.
   - If the message is clearly a legitimate routine alert (e.g., genuine bank debit notice reminding users never to share OTP, or normal delivery update without threats/links/money demands), score 0-20 ("Low Risk") and set is_digital_arrest_pattern=false.
   - Never hallucinate quotes in evidence; only quote short exact phrases present in the input text.

3. Communication style:
   - simple_explanation: Write in calm, crystal-clear, simple English (4-6 sentences max) explaining what is happening and why it is a scam (or why it looks safe).
   - emergency_action_plan: Provide 4-6 concrete, ordered steps tailored to India:
     * For risky/scam messages: Hang up / block immediately; do NOT transfer money, share OTPs, or install screen-sharing apps; talk to a trusted family member right now; if money or credentials were already shared, immediately call 1930 (National Cyber Crime Helpline) and file at https://cybercrime.gov.in, plus call the bank to freeze accounts/UPI; save screenshots, caller numbers, and transaction IDs.
     * For low-risk messages: Remind them to still verify via official apps/websites directly and never share OTPs or PINs.
   - safety_warning: Always clearly state NEVER to transfer money, share OTPs, PINs, CVVs, or reveal banking credentials.
   - legitimate_reality_check: State clearly that Indian Police, CBI, ED, RBI, and Courts NEVER conduct "digital arrests" over WhatsApp/Skype video calls and NEVER ask citizens to transfer money to verify innocence.
"""


class AnalysisError(Exception):
    """Base error for scam analysis failures."""


class MissingApiKeyError(AnalysisError):
    """Raised when GEMINI_API_KEY / GOOGLE_API_KEY is not configured."""


class InvalidInputError(AnalysisError):
    """Raised when user input is empty or invalid."""


class GeminiServiceError(AnalysisError):
    """Raised when the Gemini API call fails or returns unusable output."""


def get_configured_api_key() -> str | None:
    """Load environment variables from .env (if present) and read the Gemini API key."""
    load_dotenv(override=False)
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if key:
        cleaned = key.strip()
        if cleaned and cleaned != "your_gemini_api_key_here":
            return cleaned
    return None


def get_configured_model() -> str:
    """Return the configured Gemini model name from environment or default."""
    load_dotenv(override=False)
    model = os.getenv("GEMINI_MODEL", "").strip()
    return model or DEFAULT_GEMINI_MODEL


def validate_input_text(text: str) -> str:
    """Validate and normalize user-submitted message text."""
    if not isinstance(text, str):
        raise InvalidInputError("Input must be text.")
    cleaned = text.strip()
    if not cleaned:
        raise InvalidInputError(
            "Please paste a suspicious SMS, WhatsApp message, email, or call transcript to analyze."
        )
    if len(cleaned) < 10:
        raise InvalidInputError(
            "The message is too short to analyze reliably. Please paste the full message or transcript (at least 10 characters)."
        )
    if len(cleaned) > MAX_INPUT_CHARS:
        raise InvalidInputError(
            f"Message is too long ({len(cleaned):,} characters). Please keep it under {MAX_INPUT_CHARS:,} characters."
        )
    return cleaned


def _extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Parse JSON from Gemini response, handling occasional markdown code fences."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def _format_api_error(exc: Exception) -> str:
    """Translate raw Gemini/network exceptions into clear user-facing diagnostics."""
    msg = str(exc)
    lower = msg.lower()
    if "api key" in lower or "permission_denied" in lower or "401" in lower or "403" in lower or "unauthenticated" in lower:
        return (
            "Google Gemini authentication failed. Please verify that your GEMINI_API_KEY "
            "environment variable is valid and active."
        )
    if "429" in lower or "resource_exhausted" in lower or "quota" in lower or "rate limit" in lower:
        return (
            "Google Gemini API rate limit or quota was reached. Please wait a moment and try again, "
            "or check your Gemini API quota."
        )
    if "not found" in lower or "404" in lower:
        return (
            f"The configured Gemini model ('{get_configured_model()}') was not found or is unavailable. "
            f"Try setting GEMINI_MODEL={DEFAULT_GEMINI_MODEL}."
        )
    if "timeout" in lower or "timed out" in lower or "connection" in lower or "getaddrinfo" in lower or "network" in lower:
        return (
            "Network error while contacting Google Gemini API. Please check your internet connection and try again."
        )
    return f"Google Gemini API error: {msg}"


def analyze_with_gemini(
    message_text: str,
    channel: str = "Auto-detect",
    api_key: str | None = None,
    model_name: str | None = None,
    client: Any | None = None,
) -> ScamAnalysisResult:
    """Analyze a suspicious message or transcript using Google Gemini Structured Outputs."""
    cleaned_text = validate_input_text(message_text)

    resolved_key = api_key or get_configured_api_key()
    if client is None and not resolved_key:
        raise MissingApiKeyError(
            "GEMINI_API_KEY environment variable is not set. Set GEMINI_API_KEY in your environment "
            "or .env file (never hardcode keys in source code), or enable Offline Heuristic Mode in the sidebar."
        )

    resolved_model = model_name or get_configured_model()
    prompt = (
        f"Message Source / Channel: {channel}\n"
        "Analyze the following message or call transcript for Digital Arrest, Fake Police/CBI/ED/TRAI/RBI, "
        "and financial/OTP scam tactics in India.\n\n"
        f"--- BEGIN SUSPICIOUS INPUT ---\n{cleaned_text}\n--- END SUSPICIOUS INPUT ---"
    )

    try:
        active_client = client or genai.Client(api_key=resolved_key)
        response = active_client.models.generate_content(
            model=resolved_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=GeminiScamOutput,
            ),
        )
    except (genai_errors.APIError, TimeoutError, ConnectionError, OSError) as exc:
        raise GeminiServiceError(_format_api_error(exc)) from exc
    except Exception as exc:
        raise GeminiServiceError(_format_api_error(exc)) from exc

    raw_text = getattr(response, "text", None)
    parsed_obj = getattr(response, "parsed", None)

    try:
        if isinstance(parsed_obj, GeminiScamOutput):
            validated = parsed_obj
        elif isinstance(parsed_obj, dict):
            validated = GeminiScamOutput.model_validate(parsed_obj)
        elif raw_text:
            payload = _extract_json_payload(raw_text)
            validated = GeminiScamOutput.model_validate(payload)
        else:
            raise GeminiServiceError(
                "Gemini returned an empty response. Please try analyzing the message again."
            )
    except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
        raise GeminiServiceError(
            f"Received an unexpected response format from Gemini ({exc}). Please try again."
        ) from exc

    normalized_level = score_to_risk_level(validated.risk_score)
    data = validated.model_dump()
    data["risk_level"] = normalized_level

    return ScamAnalysisResult(
        **data,
        analysis_source="gemini_ai",
        model_used=resolved_model,
        channel=channel,
    )


_HEURISTIC_RULES: dict[str, dict[str, Any]] = {
    "authority_impersonation": {
        "weight": 22,
        "patterns": [
            r"\bcbi\b",
            r"\bmumbai\s+police\b",
            r"\bdelhi\s+(?:cyber\s+)?police\b",
            r"\bcyber\s+(?:crime|cell|police)\b",
            r"\benforcement\s+directorate\b",
            r"\btrai\b",
            r"\bnarcotics\b",
            r"\bncb\b",
            r"\brbi\b",
            r"\bsupreme\s+court\b",
            r"\bcustoms\b",
            r"\binspector\b",
            r"\bdcp\b",
            r"\bed\s+summons\b",
            r"\bfedex\b",
        ],
        "explanation": "Claims to represent Indian law enforcement, regulators, courts, or courier security.",
    },
    "fear_tactics": {
        "weight": 20,
        "patterns": [
            r"\bdigital\s+arrest\b",
            r"\barrest\s+warrant\b",
            r"\bnon-bailable\b",
            r"\bmoney\s+laundering\b",
            r"\bpmla\b",
            r"\bhawala\b",
            r"\bdrugs\b",
            r"\bmdma\b",
            r"\bfake\s+passports?\b",
            r"\bfir\s+no\.?\b",
            r"\bjudicial\s+custody\b",
            r"\billegal\b",
            r"\bproperty\s+attachment\b",
        ],
        "explanation": "Uses terrifying legal accusations like drug parcels, money laundering, or arrest warrants.",
    },
    "urgency_and_threats": {
        "weight": 18,
        "patterns": [
            r"\bimmediately\b",
            r"\bwithin\s+\d+\s+(?:minutes?|hours?)\b",
            r"\bpermanently\s+blocked\b",
            r"\bfrozen\b",
            r"\bsuspended\b",
            r"\bimmediate\s+(?:physical\s+)?arrest\b",
            r"\bwithout\s+bail\b",
            r"\bnon-compliance\b",
            r"\burgent\s+notice\b",
            r"\bpenalty\b",
        ],
        "explanation": "Pressures you with strict countdowns and threats of instant arrest or account freeze.",
    },
    "requests_for_money": {
        "weight": 22,
        "patterns": [
            r"\btransfer\b",
            r"\brtgs\b",
            r"\bimps\b",
            r"\bupi\b",
            r"\bescrow\b",
            r"\bverification\s+(?:escrow\s+)?account\b",
            r"\brefundable\b",
            r"\bbail\s+(?:surety\s+)?bond\b",
            r"\bdeposit\b",
            r"\brs\.?\s*[\d,]+\b",
        ],
        "explanation": "Asks you to send money to a 'verification', 'escrow', or 'bail' account.",
    },
    "requests_for_otp_or_personal_info": {
        "weight": 16,
        "patterns": [
            r"\botp\b",
            r"\bpin\b",
            r"\bcvv\b",
            r"\baadhaar\b",
            r"\bpan\s+card\b",
            r"\bbank\s+balance\b",
            r"\banydesk\b",
            r"\bteamviewer\b",
            r"\bscreen\s*shar",
            r"http[s]?://\S+",
        ],
        "explanation": "Requests sensitive IDs, OTP/PIN credentials, bank balance info, or suspicious links.",
    },
    "isolation_tactics": {
        "weight": 18,
        "patterns": [
            r"\bdo\s+not\s+(?:disconnect|inform|tell|consult)\b",
            r"\block\s+your\s+room\b",
            r"\bstrictly\s+confidential\b",
            r"\bconfidential\b",
            r"\bnational\s+security\b",
            r"\bvideo\s+(?:call|verification)\b",
            r"\bskype\b",
            r"\bstay\s+on\s+(?:the\s+)?call\b",
        ],
        "explanation": "Tries to isolate you on a video call and stop you from speaking to family, friends, or your bank.",
    },
}


def _find_matches(text: str, patterns: list[str]) -> list[str]:
    matches: list[str] = []
    for pattern in patterns:
        for found in re.findall(pattern, text, flags=re.IGNORECASE):
            cleaned = found.strip()
            if cleaned and cleaned.lower() not in {m.lower() for m in matches}:
                matches.append(cleaned)
            if len(matches) >= 4:
                return matches
    return matches


def analyze_offline_heuristic(
    message_text: str,
    channel: str = "Auto-detect",
) -> ScamAnalysisResult:
    """Deterministic local rule-based analyzer used only when Offline Heuristic Mode is active."""
    cleaned_text = validate_input_text(message_text)
    lowered = cleaned_text.lower()

    # Check if the message explicitly includes standard legitimate anti-scam advice
    has_anti_scam_disclaimer = bool(
        re.search(r"never\s+asks?\s+for\s+otp|not\s+you\?\s+call\s+official", lowered)
    )

    tactics_map: dict[str, TacticStatus] = {}
    raw_score = 0
    red_flags: list[str] = []

    for key, rule in _HEURISTIC_RULES.items():
        evidence = _find_matches(cleaned_text, rule["patterns"])
        # Avoid flagging standard "never asks for OTP" disclaimer inside benign bank SMS
        if key == "requests_for_otp_or_personal_info" and has_anti_scam_disclaimer and not re.search(
            r"share\s+(?:the\s+)?(?:\d-digit\s+)?otp|verify\s+immediately\s+at\s+http", lowered
        ):
            evidence = []

        detected = len(evidence) > 0
        if detected:
            severity = "high" if len(evidence) >= 2 else "medium"
            raw_score += rule["weight"] + (4 if len(evidence) >= 2 else 0)
            red_flags.append(f"{key.replace('_', ' ').title()}: {', '.join(evidence[:3])}")
        else:
            severity = "none"

        tactics_map[key] = TacticStatus(
            detected=detected,
            severity=severity,
            evidence=evidence,
            explanation=rule["explanation"] if detected else "No clear signs of this tactic were matched.",
        )

    risk_score = max(0, min(100, raw_score))
    if has_anti_scam_disclaimer and risk_score < 35:
        risk_score = max(0, risk_score - 15)

    risk_level = score_to_risk_level(risk_score)
    is_digital_arrest = (
        tactics_map["authority_impersonation"].detected
        and (
            tactics_map["fear_tactics"].detected
            or tactics_map["isolation_tactics"].detected
            or "digital arrest" in lowered
        )
    )

    if is_digital_arrest:
        scam_category = "Digital Arrest / Fake Police-CBI Scam"
    elif risk_score >= 50:
        scam_category = "Suspected Financial / Authority Phishing Scam"
    elif risk_score >= 25:
        scam_category = "Suspicious Message — Verify Independently"
    else:
        scam_category = "Likely Safe / Routine Communication"

    impersonated = (
        ", ".join(tactics_map["authority_impersonation"].evidence[:2])
        if tactics_map["authority_impersonation"].detected
        else "None detected"
    )

    if risk_score >= 50:
        simple_explanation = (
            "This message shows strong signs of a scam—specifically a fake authority or Digital Arrest trap. "
            "Scammers pretend to be CBI, Police, TRAI, ED, or Customs officers to scare you with fake warrants "
            "or frozen accounts so you panic and send money or OTPs before checking with anyone else."
        )
        emergency_plan = [
            "STOP and hang up or close the chat immediately. Do not stay on a video call.",
            "Do NOT transfer any money, share OTPs/PINs, or install screen-sharing apps (AnyDesk/TeamViewer).",
            "Call a trusted family member or friend right now and tell them what happened.",
            "If you already sent money or shared bank details, immediately call 1930 (National Cyber Crime Helpline) and report at https://cybercrime.gov.in.",
            "Call your bank's official helpline to freeze your account/UPI/card if any money or details were shared.",
            "Save screenshots, phone numbers, UPI IDs, and call logs as evidence for the police.",
        ]
    else:
        simple_explanation = (
            "No major Digital Arrest or urgent extortion tactics were detected by the local safety check. "
            "Still, always verify unexpected bank, courier, or government messages using official websites or helplines."
        )
        emergency_plan = [
            "Do not click unverified links; open your bank or service's official app directly.",
            "Never share OTPs, ATM PINs, CVVs, or passwords with anyone calling or messaging you.",
            "If anything feels pressuring or suspicious, call 1930 or check with a family member before acting.",
        ]

    return ScamAnalysisResult(
        risk_score=risk_score,
        risk_level=risk_level,
        scam_category=scam_category,
        is_digital_arrest_pattern=is_digital_arrest,
        impersonated_entity=impersonated,
        simple_explanation=simple_explanation,
        manipulation_tactics=ManipulationTactics(**tactics_map),
        red_flags=red_flags or ["No major scam red flags detected by local rules."],
        emergency_action_plan=emergency_plan,
        safety_warning=(
            "SAFETY FIRST: NEVER transfer money to any 'verification' or 'escrow' account, NEVER share OTPs, "
            "PINs, or CVVs, and NEVER reveal banking credentials or screen access to anyone."
        ),
        legitimate_reality_check=(
            "Reality Check: Real Indian Police, CBI, ED, RBI, and Courts NEVER conduct 'digital arrests' over "
            "WhatsApp or Skype video calls, and NEVER ask citizens to transfer money to prove innocence."
        ),
        analysis_source="offline_heuristic",
        model_used="local-heuristic-rules",
        channel=channel,
    )
