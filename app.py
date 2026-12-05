"""PAUSE BEFORE YOU PAY - AI-powered scam detection application."""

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


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="PAUSE BEFORE YOU PAY | AI Scam Protection",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# PREMIUM CYBERSECURITY THEME
# --------------------------------------------------

def inject_premium_theme():

    st.markdown("""
    <style>

    /* MAIN BACKGROUND */

    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, #172554 0%, transparent 40%),
            radial-gradient(ellipse at 90% 10%, #312e81 0%, transparent 35%),
            #080d1b;

        color: #f8fafc;
    }

    .block-container {
        max-width: 1250px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* HEADINGS */

    h1, h2, h3 {
        color: #f8fafc !important;
        letter-spacing: -0.5px;
    }

    /* TEXT */

    p, label, .stMarkdown {
        color: #cbd5e1;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"] {
        background: #0b1222;
        border-right: 1px solid #263b5d;
    }

    /* TEXT AREA */

    .stTextArea textarea {
        background: #111c32 !important;
        color: #ffffff !important;
        border: 1px solid #334b72 !important;
        border-radius: 14px !important;
        font-size: 16px !important;
    }

    .stTextArea textarea:focus {
        border: 1px solid #38bdf8 !important;
        box-shadow: 0 0 15px #0ea5e955 !important;
    }

    /* BUTTONS */

    .stButton > button {
        background: linear-gradient(100deg, #2563eb, #7c3aed);
        color: white !important;
        border: none;
        border-radius: 12px;
        padding: 0.65rem 1rem;
        font-weight: 700;
        transition: 0.25s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 22px #6366f166;
        border: none;
    }

    /* SELECT BOX */

    [data-baseweb="select"] > div {
        background: #111c32;
        border-color: #334b72;
        border-radius: 10px;
    }

    /* EXPANDERS */

    [data-testid="stExpander"] {
        background: #111c32;
        border: 1px solid #263b5d;
        border-radius: 14px;
    }

    /* DIVIDERS */

    hr {
        border-color: #263b5d;
    }

    /* METRICS */

    [data-testid="stMetric"] {
        background: #111c32;
        border: 1px solid #263b5d;
        padding: 16px;
        border-radius: 14px;
    }

    /* ALERTS */

    [data-testid="stAlert"] {
        border-radius: 12px;
    }

    /* HIDE STREAMLIT BRANDING */

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    header[data-testid="stHeader"] {
        background: transparent;
    }

    </style>
    """, unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

def _init_session_state():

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


# --------------------------------------------------
# SAMPLE CASE LOADER
# --------------------------------------------------

def _load_sample(sample: SampleCase):

    st.session_state["message_input"] = sample.message

    st.session_state["channel_input"] = sample.channel

    st.session_state["latest_error"] = None


# --------------------------------------------------
# CLEAR WORKSPACE
# --------------------------------------------------

def _clear_workspace():

    st.session_state["message_input"] = ""

    st.session_state["channel_input"] = "Auto-detect"

    st.session_state["latest_result"] = None

    st.session_state["latest_error"] = None


# --------------------------------------------------
# SCAN HISTORY
# --------------------------------------------------

def _record_history(message: str, result: ScamAnalysisResult):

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


# --------------------------------------------------
# AI ANALYSIS
# --------------------------------------------------

def _run_analysis(message: str, channel: str, use_offline: bool):

    st.session_state["latest_error"] = None

    try:

        if use_offline:

            result = analyze_offline_heuristic(
                message,
                channel=channel
            )

        else:

            result = analyze_with_gemini(
                message,
                channel=channel
            )

        st.session_state["latest_result"] = result

        _record_history(message, result)

    except (
        InvalidInputError,
        MissingApiKeyError,
        GeminiServiceError,
        AnalysisError,
    ) as exc:

        st.session_state["latest_error"] = str(exc)

        st.session_state["latest_result"] = None


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

def _render_sidebar() -> bool:

    api_key_ready = get_configured_api_key() is not None

    configured_model = get_configured_model()

    with st.sidebar:

        st.markdown("## 🛡️ SECURITY CENTER")

        st.caption("PAUSE BEFORE YOU PAY")

        st.divider()

        st.subheader("System Status")

        if api_key_ready:

            st.success("Gemini AI Connected")

        else:

            st.warning(
                "Gemini API key not found. "
                "Configure GEMINI_API_KEY to enable AI scans."
            )

        st.caption(f"AI Model: `{configured_model}`")

        st.divider()

        use_offline = st.toggle(
            "Offline Demo Mode",
            value=st.session_state["offline_demo_mode"],
            help="Uses local scam detection rules without Gemini AI.",
        )

        st.session_state["offline_demo_mode"] = use_offline

        st.divider()

        st.subheader("🚨 Digital Arrest Alert")

        st.markdown(
            """
            Scammers may pretend to be:

            - CBI officers
            - Police officers
            - Enforcement Directorate
            - RBI officials
            - TRAI representatives

            **Remember:**

            There is no legal process called
            Digital Arrest in India.

            Never transfer money to prove innocence.
            """
        )

        st.divider()

        st.subheader("📋 Recent Scans")

        if st.session_state["scan_history"]:

            for idx, item in enumerate(
                st.session_state["scan_history"]
            ):

                label = (
                    f"[{item['score']}/100] "
                    f"{item['preview']}"
                )

                if st.button(
                    label,
                    key=f"hist_{idx}",
                    use_container_width=True,
                ):

                    st.session_state["latest_result"] = item["result"]

                    st.session_state["latest_error"] = None

        else:

            st.caption("Your recent scans will appear here.")

        st.divider()

        st.caption("Built to protect people from AI-powered scams.")

        return use_offline


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

def main():

    _init_session_state()

    # Apply visual themes
    inject_custom_css()

    inject_premium_theme()

    # Sidebar
    use_offline = _render_sidebar()

    # Hero section
    render_hero_and_safety_banner()

    # --------------------------------------------------
    # SAMPLE CASES
    # --------------------------------------------------

    st.markdown("## 🧪 Try a Scam Scenario")

    st.caption(
        "Test the AI using realistic scam examples "
        "or analyse a message you received."
    )

    with st.expander(
        "Explore Sample Scam Messages",
        expanded=True,
    ):

        sample_cols = st.columns(len(SAMPLE_CASES))

        for col, sample in zip(sample_cols, SAMPLE_CASES):

            with col:

                st.markdown(
                    f"**{sample.channel}**  \n"
                    f"<span style='font-size:0.82rem;color:#94a3b8;'>"
                    f"{sample.title}</span>",
                    unsafe_allow_html=True,
                )

                if st.button(
                    "Load Example",
                    key=f"sample_{sample.id}",
                    use_container_width=True,
                    help=sample.summary,
                ):

                    _load_sample(sample)

                    st.rerun()

    # --------------------------------------------------
    # MESSAGE ANALYZER
    # --------------------------------------------------

    st.markdown("---")

    st.markdown("## 🔍 AI Scam Detection Center")

    st.caption(
        "Analyse suspicious SMS, WhatsApp messages, "
        "emails and call transcripts."
    )

    top_col1, top_col2 = st.columns([2, 3])

    with top_col1:

        channel = st.selectbox(
            "Communication Channel",
            options=SUPPORTED_CHANNELS,
            key="channel_input",
        )

    with top_col2:

        current_len = len(
            st.session_state.get("message_input", "")
        )

        st.markdown(
            f"""
            <div style="
                text-align:right;
                padding-top:1.9rem;
                font-size:0.84rem;
                color:#94a3b8;
            ">
                Characters:
                <strong>{current_len:,}</strong>
                / {MAX_INPUT_CHARS:,}
            </div>
            """,
            unsafe_allow_html=True,
        )

    message_text = st.text_area(
        "Paste the suspicious message below:",
        key="message_input",
        height=180,
        placeholder=(
            "Example: This is a CBI officer. "
            "Your Aadhaar is linked to illegal activity. "
            "Join this video call immediately..."
        ),
    )

    st.caption(
        "🔒 Never paste real OTPs, passwords, PINs "
        "or sensitive banking credentials."
    )

    # --------------------------------------------------
    # ACTION BUTTONS
    # --------------------------------------------------

    btn_col1, btn_col2, _ = st.columns([2, 1, 3])

    with btn_col1:

        analyze_clicked = st.button(
            "🔍 ANALYZE MESSAGE",
            type="primary",
            use_container_width=True,
        )

    with btn_col2:

        clear_clicked = st.button(
            "Clear",
            use_container_width=True,
        )

    if clear_clicked:

        _clear_workspace()

        st.rerun()

    # --------------------------------------------------
    # RUN AI ANALYSIS
    # --------------------------------------------------

    if analyze_clicked:

        spinner_msg = (
            "Running local safety analysis..."
            if use_offline
            else "🛡️ Gemini AI is analysing the message..."
        )

        with st.spinner(spinner_msg):

            _run_analysis(
                message_text,
                channel,
                use_offline,
            )

    # --------------------------------------------------
    # ERROR DISPLAY
    # --------------------------------------------------

    if st.session_state["latest_error"]:

        st.error(st.session_state["latest_error"])

    # --------------------------------------------------
    # RESULTS DASHBOARD
    # --------------------------------------------------

    result: ScamAnalysisResult | None = (
        st.session_state.get("latest_result")
    )

    if result is not None:

        st.markdown("---")

        st.markdown("## 📊 Threat Intelligence Report")

        render_risk_score_header(result)

        render_simple_explanation_and_warning(result)

        render_manipulation_detector(result)

        render_emergency_action_plan(result)

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    st.markdown(
        """
        <div style="
            text-align:center;
            padding:30px 10px;
            margin-top:40px;
            border-top:1px solid #263b5d;
        ">
            <div style="
                font-size:22px;
                font-weight:800;
                color:#38bdf8;
            ">
                🛡️ PAUSE BEFORE YOU PAY
            </div>

            <p style="
                color:#94a3b8;
                font-size:13px;
                margin-top:8px;
            ">
                STOP. THINK. VERIFY. STAY SAFE.
            </p>

            <p style="
                color:#64748b;
                font-size:11px;
            ">
                AI-powered scam awareness and protection.
                Always independently verify suspicious communications.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    main()