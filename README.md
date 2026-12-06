# PAUSE BEFORE YOU PAY

**Fighting Digital Arrest and Fake Police/CBI Scams in India**

`PAUSE BEFORE YOU PAY` is an AI-powered Streamlit web application built with Python and the Google Gemini API (`google-genai`). It helps panicked victims and their families analyze suspicious SMS, WhatsApp messages, emails, and call transcripts before transferring money, sharing OTPs, or disclosing banking details.

## Core Features

1. **Suspicious Message Analyzer**: Paste SMS, WhatsApp messages, emails, or call transcripts and choose the communication channel.
2. **AI Manipulation Detector**: Detects all 6 psychological coercion vectors used in Digital Arrest scams:
   - **Authority impersonation** (Police, CBI, ED, NCB, TRAI, RBI, Customs, Courts)
   - **Fear tactics** (fake arrest warrants, drug parcels, money laundering)
   - **Urgency and threats** (countdowns, instant arrest, account freeze)
   - **Requests for money** ("RBI verification", "escrow", or "bail" transfers)
   - **Requests for OTP or personal information** (OTP, PIN, Aadhaar, PAN, screen-sharing)
   - **Isolation tactics** ("stay on video call", "lock your room", "do not tell family")
3. **Risk Score (0–100)**: Visual risk meter and severity band (`Low Risk`, `Suspicious`, `High Risk`, `Critical Scam`).
4. **Simple Explanation**: Calm, jargon-free English explanation plus a Reality Check on how real Indian law enforcement operates.
5. **Emergency Action Plan**: Practical, ordered steps to protect the victim, featuring India's **1930** National Cyber Crime Helpline and **cybercrime.gov.in**.
6. **Safety First**: Persistent and dynamic warnings never to transfer money, share OTPs, or reveal banking credentials.
7. **Sample Test Cases & Offline Heuristic Mode**: 5 one-click realistic test cases plus an optional local rule-based mode when running without an API key.

## Tech Stack

- **Frontend / UI**: Python + Streamlit (`>=1.40.0`)
- **AI Engine**: Google Gemini API via `google-genai` structured outputs (`gemini-3.5-flash-lite` default, configurable via `GEMINI_MODEL`)
- **Validation & Schemas**: Pydantic v2
- **Testing**: Pytest

## Project Structure

```text
├── app.py                   # Streamlit entry point & UI layout
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template (no real keys)
├── .streamlit/
│   └── config.toml          # Theme and headless server config
├── src/
│   ├── analyzer.py          # Gemini API integration, error handling & offline rules
│   ├── samples.py           # 5 realistic sample test cases
│   ├── schemas.py           # Pydantic schemas for structured scam detection
│   └── ui_components.py     # Responsive Streamlit UI cards and meters
└── tests/
    └── test_analyzer.py     # Automated unit and error-handling tests
```

## Installation & Local Setup

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd SEE_BEFORE_PAY
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Your Google Gemini API Key
Never hardcode API keys. Set `GEMINI_API_KEY` via your environment or a `.env` file:

```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=your_actual_key
```

Or in PowerShell:
```powershell
$env:GEMINI_API_KEY = "your_actual_key"
```

### 4. Run the Application
```bash
streamlit run app.py
```

### 5. Run Automated Tests
```bash
pytest -v
```

## Deploying to Streamlit Community Cloud

1. Push this repository to a public GitHub repository (`.env` is excluded by `.gitignore`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and select **New app**.
3. Choose your repository, branch (`main`), and main file path (`app.py`).
4. In **Advanced settings -> Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key"
   ```
5. Click **Deploy**.

> **Disclaimer:** This tool is an AI-assisted educational and cyber-safety aid. In an active financial fraud emergency in India, immediately hang up, call **1930**, and report at **https://cybercrime.gov.in**.
> ## 🌐 Live Demo

Try the application here:

[PAUSE BEFORE YOU PAY – Launch App](https://pause-before-you-pay-oef5c6jihcpswysjmw9vxb.streamlit.app/)
