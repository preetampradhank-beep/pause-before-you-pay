"""Pydantic schemas for PAUSE BEFORE YOU PAY scam analysis."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator


SeverityLevel = Literal["none", "low", "medium", "high"]
RiskBand = Literal["Low Risk", "Suspicious", "High Risk", "Critical Scam"]


class TacticStatus(BaseModel):
    """Detection outcome for a single psychological manipulation tactic."""

    detected: bool = Field(
        description="True if this manipulation tactic appears in the message or transcript."
    )
    severity: SeverityLevel = Field(
        default="none",
        description="Severity of this tactic: none, low, medium, or high.",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Short exact quotes or phrases from the input showing this tactic.",
    )
    explanation: str = Field(
        default="",
        description="One concise plain-English sentence explaining how this tactic is used here.",
    )


class ManipulationTactics(BaseModel):
    """All six manipulation vectors targeted in Digital Arrest and Police/CBI scams."""

    authority_impersonation: TacticStatus = Field(
        description="Pretending to be Police, CBI, ED, NCB, RBI, TRAI, Courts, or Customs."
    )
    fear_tactics: TacticStatus = Field(
        description="Creating panic via fake arrest warrants, drug parcels, money laundering, or legal ruin."
    )
    urgency_and_threats: TacticStatus = Field(
        description="Demanding immediate compliance, countdowns, or threatening instant arrest/account freeze."
    )
    requests_for_money: TacticStatus = Field(
        description="Asking for transfers to 'RBI verification/escrow' accounts, bail, fines, or security deposits."
    )
    requests_for_otp_or_personal_info: TacticStatus = Field(
        description="Asking for OTPs, PINs, Aadhaar, PAN, bank balance, card details, or screen-sharing."
    )
    isolation_tactics: TacticStatus = Field(
        description="Telling the victim to stay on video call, lock doors, or not tell family, friends, or bank staff."
    )


class GeminiScamOutput(BaseModel):
    """Structured schema expected directly from the Google Gemini model."""

    risk_score: int = Field(
        ge=0,
        le=100,
        description="Overall scam risk score from 0 (completely safe) to 100 (certain Digital Arrest / scam).",
    )
    risk_level: RiskBand = Field(
        description="Risk band: Low Risk, Suspicious, High Risk, or Critical Scam."
    )
    scam_category: str = Field(
        description="Short category label, e.g., 'Digital Arrest / Fake CBI Scam' or 'Safe / Routine Message'."
    )
    is_digital_arrest_pattern: bool = Field(
        description="True if the input resembles an Indian Digital Arrest or fake law-enforcement coercion scam."
    )
    impersonated_entity: str = Field(
        description="Authority or organization impersonated (e.g., 'CBI / Mumbai Police'), or 'None detected'."
    )
    simple_explanation: str = Field(
        description="Clear, jargon-free explanation in simple English for a stressed victim or elderly family member."
    )
    manipulation_tactics: ManipulationTactics
    red_flags: list[str] = Field(
        default_factory=list,
        description="3 to 6 concise red flags spotted in the message.",
    )
    emergency_action_plan: list[str] = Field(
        default_factory=list,
        description="Ordered, practical steps to protect the victim immediately (including 1930 / cybercrime.gov.in if risky).",
    )
    safety_warning: str = Field(
        description="Direct warning never to transfer money, share OTPs, or reveal banking credentials."
    )
    legitimate_reality_check: str = Field(
        description="Brief factual reminder about how real Indian police, CBI, courts, or banks actually operate."
    )

    @field_validator("risk_score", mode="before")
    @classmethod
    def clamp_risk_score(cls, value: int | float) -> int:
        numeric = int(round(float(value)))
        return max(0, min(100, numeric))


class ScamAnalysisResult(GeminiScamOutput):
    """Full analysis result including execution metadata."""

    analysis_source: Literal["gemini_ai", "offline_heuristic"] = "gemini_ai"
    model_used: str = "gemini-3.5-flash-lite"
    channel: str = "Auto-detect"


def score_to_risk_level(score: int) -> RiskBand:
    """Map a 0-100 risk score consistently to a human-readable risk band."""
    if score >= 75:
        return "Critical Scam"
    if score >= 50:
        return "High Risk"
    if score >= 25:
        return "Suspicious"
    return "Low Risk"
