"""PAUSE BEFORE YOU PAY - Streamlit application fighting Digital Arrest & Fake Police/CBI Scams."""

from __future__ import annotations

import streamlit as st

from src.analyzer import (
    MAX_INPUT_CHARS,
    SUPPORTED_CHANNELS,
    AnalysisError,
    GeminiServiceError,
    InvalidInputError,
    MissingApiKeyError,
    analyze_offline_heuristic,
    analyze_with_gemini,
    get_configured_api_key,
    get_configured_model,
)
from src.samples import SAMPLE_CASES, SampleCase
from src.schemas import ScamAnalysisResult
from src.ui_components import (
    inject_custom_css,
    render_emergency_action_plan,
    render_hero_and_safety_banner,
    render_manipulation_detector,
    render_risk_score_header,
    render_simple_explanation_and_warning,
)

st.set_page_config(
    page_title="PAUSE BEFORE YOU PAY | Anti-Digital Arrest AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    defaults = {
        "message_input": "",
        "channel_input": "Auto-detect",
        "latest_result": None,
        "latest_error": None,
        "scan_history": [],
        "offline_demo_mode": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _load_sample(sample: SampleCase) -> None:
    st.session_state["message_input"] = sample.message
    st.session_state["channel_input"] = sample.channel
    st.session_state["latest_error"] = None


def _clear_workspace() -> None:
    st.session_state["message_input"] = ""
    st.session_state["channel_input"] = "Auto-detect"
    st.session_state["latest_result"] = None
    st.session_state["latest_error"] = None


def _record_history(message: str, result: ScamAnalysisResult) -> None:
    preview = " ".join(message.split())[:68]
    if len(message.strip()) > 68:
        preview += "..."
    entry = {
        "preview": preview,
        "score": result.risk_score,
        "level": result.risk_level,
        "category": result.scam_category,
        "result": result,
    }
    history: list[dict] = st.session_state["scan_history"]
    history.insert(0, entry)
    st.session_state["scan_history"] = history[:6]


def _run_analysis(message: str, channel: str, use_offline: bool) -> None:
    st.session_state["latest_error"] = None
    try:
        if use_offline:
            result = analyze_offline_heuristic(message, channel=channel)
        else:
            result = analyze_with_gemini(message, channel=channel)
        st.session_state["latest_result"] = result
        _record_history(message, result)
    except (InvalidInputError, MissingApiKeyError, GeminiServiceError, AnalysisError) as exc:
        st.session_state["latest_error"] = str(exc)
        st.session_state["latest_result"] = None


def _render_sidebar() -> bool:
    api_key_ready = get_configured_api_key() is not None
    configured_model = get_configured_model()

    with st.sidebar:
        st.header("System & Safety Status")
        if api_key_ready:
            st.success("Gemini API Key: Configured via Environment Variable")
        else:
            st.warning(
                "Gemini API Key not found in environment (`GEMINI_API_KEY` or `GOOGLE_API_KEY`). "
                "Set it in `.env` or your shell before running AI scans."
            )

        st.caption(f"Configured Model: `{configured_model}`")

        use_offline = st.toggle(
            "Offline Heuristic Mode (No API Key)",
            value=st.session_state["offline_demo_mode"],
            help=(
                "Uses built-in local scam rules instead of calling Google Gemini API. "
                "Useful for offline testing when GEMINI_API_KEY is unavailable."
            ),
        )
        st.session_state["offline_demo_mode"] = use_offline

        st.divider()
        st.subheader("What is 'Digital Arrest'?")
        st.markdown(
            """
            - Scammers pose as **CBI, Mumbai/Delhi Police, ED, NCB, or TRAI** on WhatsApp/Skype video.
            - They claim your Aadhaar/PAN is linked to **drugs or money laundering**.
            - They isolate you ("lock your door, don't tell family") and demand transfers to a **"RBI verification account"**.
            - **Fact:** Indian law has **no concept of Digital Arrest**. Hang up immediately!
            """
        )

        if st.session_state["scan_history"]:
            st.divider()
            st.subheader("Recent Scans")
            for idx, item in enumerate(st.session_state["scan_history"]):
                label = f"[{item['score']}/100] {item['preview']}"
                if st.button(label, key=f"hist_{idx}", use_container_width=True):
                    st.session_state["latest_result"] = item["result"]
                    st.session_state["latest_error"] = None

        return use_offline


def main() -> None:
    _init_session_state()
    inject_custom_css()
    use_offline = _render_sidebar()

    render_hero_and_safety_banner()

    # Sample Test Cases section
    with st.expander("Try Realistic Sample Test Cases (One-Click Load)", expanded=True):
        st.caption("Select any realistic scenario below to load it into the analyzer, or paste your own message.")
        sample_cols = st.columns(len(SAMPLE_CASES))
        for col, sample in zip(sample_cols, SAMPLE_CASES):
            with col:
                st.markdown(
                    f"**{sample.channel}**  \n"
                    f"<span style='font-size:0.82rem;color:#475569;'>{sample.title}</span>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    "Load Case",
                    key=f"sample_{sample.id}",
                    use_container_width=True,
                    help=sample.summary,
                ):
                    _load_sample(sample)
                    st.rerun()

    # Suspicious Message Analyzer input panel
    st.subheader("Suspicious Message & Call Transcript Analyzer")
    top_col1, top_col2 = st.columns([2, 3])
    with top_col1:
        channel = st.selectbox(
            "Where did you receive this?",
            options=SUPPORTED_CHANNELS,
            key="channel_input",
        )
    with top_col2:
        current_len = len(st.session_state.get("message_input", ""))
        st.markdown(
            f"<div style='text-align:right;padding-top:1.9rem;font-size:0.84rem;color:#64748B;'>"
            f"Characters: <strong>{current_len:,}</strong> / {MAX_INPUT_CHARS:,}</div>",
            unsafe_allow_html=True,
        )

    message_text = st.text_area(
        "Paste suspicious SMS, WhatsApp message, email, or call transcript here:",
        key="message_input",
        height=180,
        placeholder=(
            "Example: 'This is CBI Officer Sharma. Your Aadhaar is linked to a FedEx drug parcel. "
            "Stay on WhatsApp video call and transfer Rs. 2,00,000 to RBI verification account...'"
        ),
    )

    btn_col1, btn_col2, _ = st.columns([2, 1, 3])
    with btn_col1:
        analyze_clicked = st.button(
            "Analyze Risk Now",
            type="primary",
            use_container_width=True,
        )
    with btn_col2:
        clear_clicked = st.button("Clear", use_container_width=True)

    if clear_clicked:
        _clear_workspace()
        st.rerun()

    if analyze_clicked:
        spinner_msg = (
            "Running local safety heuristics..."
            if use_offline
            else "Analyzing with Google Gemini AI for Digital Arrest & manipulation tactics..."
        )
        with st.spinner(spinner_msg):
            _run_analysis(message_text, channel, use_offline)

    if st.session_state["latest_error"]:
        st.error(st.session_state["latest_error"])

    result: ScamAnalysisResult | None = st.session_state.get("latest_result")
    if result is not None:
        st.divider()
        render_risk_score_header(result)
        render_simple_explanation_and_warning(result)
        render_manipulation_detector(result)
        render_emergency_action_plan(result)


if __name__ == "__main__":
    main()
