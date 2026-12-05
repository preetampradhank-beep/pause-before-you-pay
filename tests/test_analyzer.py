"""Automated tests for PAUSE BEFORE YOU PAY analyzer, schemas, samples, and error handling."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.analyzer import (
    MAX_INPUT_CHARS,
    GeminiServiceError,
    InvalidInputError,
    MissingApiKeyError,
    analyze_offline_heuristic,
    analyze_with_gemini,
    validate_input_text,
)
from src.samples import SAMPLE_CASES
from src.schemas import GeminiScamOutput, score_to_risk_level


def _build_valid_payload(score: int = 92, is_digital_arrest: bool = True) -> dict:
    return {
        "risk_score": score,
        "risk_level": "Critical Scam",
        "scam_category": "Digital Arrest / Fake CBI Scam",
        "is_digital_arrest_pattern": is_digital_arrest,
        "impersonated_entity": "CBI / Mumbai Police",
        "simple_explanation": "This is a fake CBI Digital Arrest scam designed to scare you into transferring money.",
        "manipulation_tactics": {
            "authority_impersonation": {
                "detected": True,
                "severity": "high",
                "evidence": ["CBI Officer Sharma"],
                "explanation": "Impersonates a CBI officer.",
            },
            "fear_tactics": {
                "detected": True,
                "severity": "high",
                "evidence": ["arrest warrant"],
                "explanation": "Uses fake arrest threats.",
            },
            "urgency_and_threats": {
                "detected": True,
                "severity": "high",
                "evidence": ["within 45 minutes"],
                "explanation": "Forces an immediate deadline.",
            },
            "requests_for_money": {
                "detected": True,
                "severity": "high",
                "evidence": ["transfer Rs. 4,50,000"],
                "explanation": "Demands money for fake verification.",
            },
            "requests_for_otp_or_personal_info": {
                "detected": True,
                "severity": "medium",
                "evidence": ["Aadhaar number"],
                "explanation": "References Aadhaar to fabricate legitimacy.",
            },
            "isolation_tactics": {
                "detected": True,
                "severity": "high",
                "evidence": ["lock your room door", "do not inform your family"],
                "explanation": "Isolates the victim from trusted help.",
            },
        },
        "red_flags": ["Fake CBI video interrogation", "Demands RTGS transfer to RBI escrow"],
        "emergency_action_plan": [
            "Hang up immediately.",
            "Do not transfer money or share OTPs.",
            "Call 1930 or report at cybercrime.gov.in if money was sent.",
        ],
        "safety_warning": "Never transfer money, share OTPs, or reveal banking credentials.",
        "legitimate_reality_check": "Real Indian Police and CBI never conduct digital arrests on video calls.",
    }


class _FakeModels:
    def __init__(self, response=None, error: Exception | None = None):
        self._response = response
        self._error = error

    def generate_content(self, **kwargs):
        if self._error is not None:
            raise self._error
        return self._response


class _FakeClient:
    def __init__(self, response=None, error: Exception | None = None):
        self.models = _FakeModels(response=response, error=error)


def test_input_validation_errors():
    with pytest.raises(InvalidInputError):
        validate_input_text("   ")
    with pytest.raises(InvalidInputError):
        validate_input_text("short")
    with pytest.raises(InvalidInputError):
        validate_input_text("x" * (MAX_INPUT_CHARS + 1))


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr("src.analyzer.load_dotenv", lambda **kwargs: False)

    with pytest.raises(MissingApiKeyError):
        analyze_with_gemini("This is CBI officer calling about your Aadhaar parcel.")


def test_gemini_structured_parsed_success():
    parsed = GeminiScamOutput.model_validate(_build_valid_payload(score=96))
    fake_client = _FakeClient(response=SimpleNamespace(parsed=parsed, text=None))

    result = analyze_with_gemini(
        SAMPLE_CASES[0].message,
        channel="Call Transcript",
        api_key="test-key-not-real",
        client=fake_client,
    )
    assert result.risk_score == 96
    assert result.risk_level == "Critical Scam"
    assert result.is_digital_arrest_pattern is True
    assert result.analysis_source == "gemini_ai"
    assert result.manipulation_tactics.isolation_tactics.detected is True


def test_gemini_markdown_fenced_json_fallback_parsing():
    raw = "```json\n" + json.dumps(_build_valid_payload(score=60, is_digital_arrest=False)) + "\n```"
    fake_client = _FakeClient(response=SimpleNamespace(parsed=None, text=raw))

    result = analyze_with_gemini(
        "Your bank KYC is blocked, share OTP within 30 minutes.",
        channel="SMS",
        api_key="test-key-not-real",
        client=fake_client,
    )
    assert result.risk_score == 60
    assert result.risk_level == "High Risk"


def test_gemini_malformed_json_raises_service_error():
    fake_client = _FakeClient(response=SimpleNamespace(parsed=None, text="{not valid json"))
    with pytest.raises(GeminiServiceError):
        analyze_with_gemini(
            "Suspicious message asking for OTP immediately.",
            api_key="test-key-not-real",
            client=fake_client,
        )


def test_gemini_rate_limit_error_formatted_cleanly():
    fake_client = _FakeClient(error=RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded"))
    with pytest.raises(GeminiServiceError, match="rate limit or quota"):
        analyze_with_gemini(
            "Suspicious message asking for transfer.",
            api_key="test-key-not-real",
            client=fake_client,
        )


def test_score_clamping_and_risk_bands():
    payload = _build_valid_payload(score=150)
    validated = GeminiScamOutput.model_validate(payload)
    assert validated.risk_score == 100
    assert score_to_risk_level(90) == "Critical Scam"
    assert score_to_risk_level(65) == "High Risk"
    assert score_to_risk_level(35) == "Suspicious"
    assert score_to_risk_level(10) == "Low Risk"


def test_offline_heuristics_on_all_sample_cases():
    results = {case.id: analyze_offline_heuristic(case.message, case.channel) for case in SAMPLE_CASES}

    assert results["cbi_digital_arrest"].risk_score >= 80
    assert results["cbi_digital_arrest"].is_digital_arrest_pattern is True
    assert results["trai_aadhaar_whatsapp"].risk_score >= 70
    assert results["bank_kyc_otp_sms"].risk_score >= 50
    assert results["ed_email_isolation"].risk_score >= 75
    assert results["benign_bank_alert"].risk_score <= 20
    assert results["benign_bank_alert"].is_digital_arrest_pattern is False
