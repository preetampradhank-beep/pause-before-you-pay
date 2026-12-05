"""Reusable, responsive UI rendering helpers for PAUSE BEFORE YOU PAY."""

from __future__ import annotations

import html
import streamlit as st

from src.schemas import ScamAnalysisResult, TacticStatus

TACTIC_METADATA: list[tuple[str, str, str]] = [
    ("authority_impersonation", "Authority Impersonation", "Claims to be Police, CBI, ED, RBI, TRAI, or Courts"),
    ("fear_tactics", "Fear Tactics", "Fake arrest warrants, drug parcels, or money laundering claims"),
    ("urgency_and_threats", "Urgency & Threats", "Countdowns, instant arrest, or account freeze threats"),
    ("requests_for_money", "Requests for Money", "Demands for 'verification', 'escrow', or 'bail' transfers"),
    ("requests_for_otp_or_personal_info", "OTP / Personal Info Requests", "Asks for OTP, PIN, Aadhaar, PAN, or screen sharing"),
    ("isolation_tactics", "Isolation Tactics", "Keeps you on video call or forbids telling family/bank"),
]


def inject_custom_css() -> None:
    """Inject clean, modern, responsive CSS for the Streamlit app."""
    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1120px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }
        .pbyp-hero {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 60%, #7F1D1D 100%);
            color: #F8FAFC;
            padding: 1.75rem 2rem;
            border-radius: 16px;
            margin-bottom: 1rem;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
        }
        .pbyp-hero-badge {
            display: inline-block;
            background: rgba(239, 68, 68, 0.22);
            border: 1px solid rgba(252, 165, 165, 0.45);
            color: #FECACA;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }
        .pbyp-hero h1 {
            margin: 0 0 0.4rem 0;
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .pbyp-hero p {
            margin: 0;
            color: #E2E8F0;
            font-size: 1rem;
            line-height: 1.5;
        }
        .pbyp-safety-banner {
            background: #FEF2F2;
            border: 1.5px solid #FCA5A5;
            border-left: 6px solid #DC2626;
            color: #7F1D1D;
            padding: 0.95rem 1.2rem;
            border-radius: 12px;
            margin-bottom: 1.25rem;
            font-size: 0.95rem;
            line-height: 1.5;
        }
        .pbyp-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 1.25rem 1.35rem;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
            margin-bottom: 1rem;
        }
        .pbyp-score-card {
            border-radius: 16px;
            padding: 1.35rem 1.5rem;
            border: 1px solid #E2E8F0;
            background: #FFFFFF;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.06);
            margin-bottom: 1rem;
        }
        .pbyp-score-row {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
        }
        .pbyp-score-number {
            font-size: 2.85rem;
            font-weight: 800;
            line-height: 1;
            margin-right: 0.35rem;
        }
        .pbyp-meter-track {
            width: 100%;
            height: 14px;
            background: #E2E8F0;
            border-radius: 999px;
            overflow: hidden;
            margin-top: 0.9rem;
        }
        .pbyp-meter-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.4s ease;
        }
        .pbyp-pill {
            display: inline-block;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        .pbyp-tactic-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1rem 1.1rem;
            margin-bottom: 0.75rem;
            min-height: 162px;
        }
        .pbyp-tactic-detected {
            border-left: 5px solid #DC2626;
            background: #FFFBFB;
        }
        .pbyp-tactic-clear {
            border-left: 5px solid #10B981;
            background: #F8FAFC;
        }
        .pbyp-quote-chip {
            display: inline-block;
            background: #FEE2E2;
            color: #991B1B;
            border: 1px solid #FECACA;
            border-radius: 6px;
            padding: 0.15rem 0.5rem;
            font-size: 0.8rem;
            margin: 0.2rem 0.3rem 0 0;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        }
        .pbyp-action-step {
            display: flex;
            align-items: flex-start;
            gap: 0.85rem;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.6rem;
        }
        .pbyp-step-num {
            flex-shrink: 0;
            width: 28px;
            height: 28px;
            border-radius: 50%;
            background: #0F172A;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 0.85rem;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .pbyp-helpline-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 0.75rem;
        }
        .pbyp-helpline-box {
            background: #0F172A;
            color: #F8FAFC;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            text-align: center;
        }
        .pbyp-helpline-box strong {
            display: block;
            font-size: 1.2rem;
            color: #FCA5A5;
        }
        .pbyp-helpline-box span {
            font-size: 0.82rem;
            color: #CBD5E1;
        }
        @media (max-width: 768px) {
            .pbyp-hero {
                padding: 1.25rem 1.15rem;
            }
            .pbyp-hero h1 {
                font-size: 1.5rem;
            }
            .pbyp-helpline-grid {
                grid-template-columns: 1fr;
            }
            .pbyp-tactic-card {
                min-height: auto;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _risk_colors(score: int) -> tuple[str, str, str]:
    """Return (accent_hex, badge_bg, badge_fg) based on risk score."""
    if score >= 75:
        return "#DC2626", "#FEE2E2", "#991B1B"
    if score >= 50:
        return "#EA580C", "#FFEDD5", "#9A3412"
    if score >= 25:
        return "#D97706", "#FEF3C7", "#92400E"
    return "#059669", "#D1FAE5", "#065F46"


def render_hero_and_safety_banner() -> None:
    """Render top brand banner and persistent Safety First warning."""
    st.markdown(
        """
        <div class="pbyp-hero">
            <div class="pbyp-hero-badge">India Cyber Safety Shield &bull; Anti-Digital Arrest AI</div>
            <h1>PAUSE BEFORE YOU PAY</h1>
            <p>
                Under pressure from a "Police", "CBI", "ED", "TRAI", or "Customs" call or message?
                Paste it below before sending a single rupee or OTP.
            </p>
        </div>
        <div class="pbyp-safety-banner">
            <strong>SAFETY FIRST:</strong> Never transfer money to any "RBI verification", "escrow", or "bail" account.
            Never share OTPs, ATM PINs, CVVs, banking passwords, or screen-sharing access (AnyDesk/TeamViewer).
            <strong>Real Indian Police, CBI, ED, and Courts NEVER conduct "Digital Arrests" on video calls.</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_risk_score_header(result: ScamAnalysisResult) -> None:
    """Render the 0-100 risk gauge, badges, and classification summary."""
    accent, badge_bg, badge_fg = _risk_colors(result.risk_score)
    digital_arrest_badge = (
        '<span class="pbyp-pill" style="background:#7F1D1D;color:#FFFFFF;margin-left:0.4rem;">'
        "DIGITAL ARREST PATTERN DETECTED</span>"
        if result.is_digital_arrest_pattern
        else ""
    )
    source_label = (
        f"Gemini AI ({html.escape(result.model_used)})"
        if result.analysis_source == "gemini_ai"
        else "Offline Local Heuristic Rules"
    )

    st.markdown(
        f"""
        <div class="pbyp-score-card" style="border-top: 5px solid {accent};">
            <div class="pbyp-score-row">
                <div>
                    <div style="font-size:0.82rem;font-weight:700;text-transform:uppercase;color:#64748B;letter-spacing:0.05em;">
                        Scam Risk Score (0&ndash;100)
                    </div>
                    <div style="display:flex;align-items:baseline;margin-top:0.25rem;">
                        <span class="pbyp-score-number" style="color:{accent};">{result.risk_score}</span>
                        <span style="font-size:1.1rem;color:#64748B;font-weight:600;">/ 100</span>
                    </div>
                </div>
                <div style="text-align:right;">
                    <span class="pbyp-pill" style="background:{badge_bg};color:{badge_fg};font-size:0.9rem;">
                        {html.escape(result.risk_level.upper())}
                    </span>
                    {digital_arrest_badge}
                    <div style="margin-top:0.55rem;font-size:0.9rem;color:#334155;">
                        <strong>Category:</strong> {html.escape(result.scam_category)}
                    </div>
                    <div style="font-size:0.86rem;color:#475569;">
                        <strong>Impersonated Authority:</strong> {html.escape(result.impersonated_entity)}
                    </div>
                </div>
            </div>
            <div class="pbyp-meter-track">
                <div class="pbyp-meter-fill" style="width:{result.risk_score}%;background:{accent};"></div>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#64748B;margin-top:0.4rem;">
                <span>0 (Safe)</span>
                <span>25 (Suspicious)</span>
                <span>50 (High Risk)</span>
                <span>75+ (Critical Scam)</span>
            </div>
            <div style="margin-top:0.65rem;font-size:0.78rem;color:#64748B;">
                Channel: <strong>{html.escape(result.channel)}</strong> &bull; Engine: <strong>{source_label}</strong>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_simple_explanation_and_warning(result: ScamAnalysisResult) -> None:
    """Render the plain-English explanation, reality check, and tailored safety warning."""
    col_left, col_right = st.columns([3, 2], gap="medium")

    with col_left:
        red_flag_items = "".join(
            f"<li style='margin-bottom:0.35rem;'>{html.escape(flag)}</li>"
            for flag in result.red_flags
        )
        st.markdown(
            f"""
            <div class="pbyp-card">
                <h3 style="margin:0 0 0.6rem 0;font-size:1.12rem;color:#0F172A;">Simple Explanation</h3>
                <p style="font-size:1rem;line-height:1.6;color:#1E293B;margin-bottom:0.9rem;">
                    {html.escape(result.simple_explanation)}
                </p>
                <div style="background:#EFF6FF;border:1px solid #BFDBFE;border-radius:10px;padding:0.8rem 0.95rem;color:#1E3A8A;font-size:0.9rem;margin-bottom:0.85rem;">
                    <strong>Reality Check:</strong> {html.escape(result.legitimate_reality_check)}
                </div>
                <div style="font-size:0.88rem;font-weight:700;color:#334155;margin-bottom:0.35rem;">Key Signals Spotted:</div>
                <ul style="margin:0;padding-left:1.2rem;color:#334155;font-size:0.9rem;">
                    {red_flag_items}
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_right:
        is_risky = result.risk_score >= 50
        warn_bg = "#FEF2F2" if is_risky else "#FFFBEB"
        warn_border = "#EF4444" if is_risky else "#F59E0B"
        warn_text = "#7F1D1D" if is_risky else "#78350F"
        st.markdown(
            f"""
            <div class="pbyp-card" style="background:{warn_bg};border:1.5px solid {warn_border};">
                <h3 style="margin:0 0 0.55rem 0;font-size:1.08rem;color:{warn_text};">
                    Safety First Warning
                </h3>
                <p style="margin:0 0 0.75rem 0;font-size:0.95rem;line-height:1.55;color:{warn_text};font-weight:600;">
                    {html.escape(result.safety_warning)}
                </p>
                <hr style="border:none;border-top:1px solid rgba(0,0,0,0.08);margin:0.75rem 0;">
                <div style="font-size:0.86rem;color:{warn_text};line-height:1.55;">
                    <strong>Golden Rules Right Now:</strong>
                    <ul style="margin:0.35rem 0 0 0;padding-left:1.15rem;">
                        <li>Never transfer money to "prove innocence".</li>
                        <li>Never share OTP, ATM PIN, CVV, or net-banking login.</li>
                        <li>Never stay isolated on a Skype/WhatsApp video call.</li>
                        <li>Always verify by calling a family member or official number.</li>
                    </ul>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_manipulation_detector(result: ScamAnalysisResult) -> None:
    """Render the 6-vector AI Manipulation Detector grid."""
    st.subheader("AI Manipulation Detector")
    st.caption("Checks the 6 core psychological traps used in Digital Arrest and Fake Police/CBI scams.")

    tactics = result.manipulation_tactics
    for row_start in range(0, len(TACTIC_METADATA), 2):
        cols = st.columns(2, gap="medium")
        for idx, col in enumerate(cols):
            meta_idx = row_start + idx
            if meta_idx >= len(TACTIC_METADATA):
                continue
            attr_name, label, subtitle = TACTIC_METADATA[meta_idx]
            status: TacticStatus = getattr(tactics, attr_name)

            card_cls = "pbyp-tactic-detected" if status.detected else "pbyp-tactic-clear"
            if status.detected:
                sev_label = status.severity.upper() if status.severity != "none" else "DETECTED"
                pill_html = (
                    f'<span class="pbyp-pill" style="background:#FEE2E2;color:#991B1B;">'
                    f"DETECTED &bull; {html.escape(sev_label)}</span>"
                )
            else:
                pill_html = (
                    '<span class="pbyp-pill" style="background:#D1FAE5;color:#065F46;">'
                    "NOT DETECTED</span>"
                )

            evidence_html = ""
            if status.evidence:
                chips = "".join(
                    f'<span class="pbyp-quote-chip">"{html.escape(q)}"</span>'
                    for q in status.evidence[:4]
                )
                evidence_html = f'<div style="margin-top:0.45rem;">{chips}</div>'

            with col:
                st.markdown(
                    f"""
                    <div class="pbyp-tactic-card {card_cls}">
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.5rem;">
                            <div>
                                <div style="font-weight:700;font-size:1rem;color:#0F172A;">{html.escape(label)}</div>
                                <div style="font-size:0.78rem;color:#64748B;">{html.escape(subtitle)}</div>
                            </div>
                            {pill_html}
                        </div>
                        <p style="margin:0.65rem 0 0 0;font-size:0.89rem;color:#334155;line-height:1.45;">
                            {html.escape(status.explanation or "Evaluated against scam indicators.")}
                        </p>
                        {evidence_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_emergency_action_plan(result: ScamAnalysisResult) -> None:
    """Render step-by-step Emergency Action Plan and India cybercrime helplines."""
    st.subheader("Emergency Action Plan")
    steps_html = ""
    for index, step in enumerate(result.emergency_action_plan, start=1):
        steps_html += (
            f'<div class="pbyp-action-step">'
            f'<div class="pbyp-step-num">{index}</div>'
            f'<div style="font-size:0.95rem;color:#0F172A;line-height:1.5;">{html.escape(step)}</div>'
            f"</div>"
        )

    st.markdown(
        f"""
        <div class="pbyp-card">
            {steps_html}
            <div class="pbyp-helpline-grid">
                <div class="pbyp-helpline-box">
                    <strong>1930</strong>
                    <span>National Cyber Crime Helpline (24x7 India)</span>
                </div>
                <div class="pbyp-helpline-box">
                    <strong>cybercrime.gov.in</strong>
                    <span>Official Govt. Cyber Crime Reporting Portal</span>
                </div>
                <div class="pbyp-helpline-box">
                    <strong>112</strong>
                    <span>Emergency Police / Immediate Local Help</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
