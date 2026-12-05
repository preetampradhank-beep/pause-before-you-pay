"""Curated sample test cases for PAUSE BEFORE YOU PAY."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SampleCase:
    """Represents a realistic test scenario users can load with one click."""

    id: str
    title: str
    channel: str
    expected_risk: str
    summary: str
    message: str


SAMPLE_CASES: list[SampleCase] = [
    SampleCase(
        id="cbi_digital_arrest",
        title="Fake CBI & FedEx Parcel 'Digital Arrest' Video Call",
        channel="Call Transcript",
        expected_risk="Critical Scam (90-100)",
        summary="Impersonates Mumbai Police & CBI over Skype/WhatsApp video, threatens arrest for a fake drug parcel, isolates the victim, and demands an 'RBI verification' transfer.",
        message=(
            "Caller (Video Call - Police Uniform Backdrop): 'This is Inspector Vikram Rathore "
            "from Mumbai Cyber Crime Branch, transferring your line to CBI Officer Sharma. "
            "A FedEx parcel booked on your Aadhaar number to Taiwan was seized with 450 grams "
            "of MDMA drugs and 5 fake passports. An arrest warrant is already issued under "
            "the Narcotics Act and PMLA. You are now under Digital Arrest. Do not disconnect "
            "this Skype video call, lock your room door, and do not inform your family, friends, "
            "or bank staff because this is a classified national security investigation. "
            "To prove your innocence and clear your bank accounts from money laundering charges, "
            "transfer Rs. 4,50,000 immediately to the RBI Supreme Court Verification Escrow "
            "Account via RTGS within 45 minutes. Once RBI verifies your funds, the amount will "
            "be refunded in 2 hours, otherwise local police will arrest you today.'"
        ),
    ),
    SampleCase(
        id="trai_aadhaar_whatsapp",
        title="Fake TRAI SIM Block & Cyber Cell WhatsApp Notice",
        channel="WhatsApp Message",
        expected_risk="Critical Scam (85-98)",
        summary="Claims mobile numbers will be disconnected in 2 hours and links Aadhaar to illegal ads before pushing a WhatsApp video interrogation.",
        message=(
            "URGENT NOTICE - TELECOM REGULATORY AUTHORITY (TRAI) & DELHI CYBER CELL: "
            "Your mobile number and Aadhaar ID have been flagged for sending illegal harassment "
            "messages and fraudulent bank links. All your SIM cards and bank accounts will be "
            "permanently blocked within 2 hours. FIR No. 409/2026 has been registered at "
            "Delhi Cyber Police Station. Join WhatsApp Video Verification immediately with "
            "DCP Rajeev Nair (Case ID: DL-9921) and keep your Aadhaar card, PAN card, and "
            "current bank balance statement ready on screen. Failure to cooperate will result "
            "in immediate arrest without bail. Keep this matter strictly confidential."
        ),
    ),
    SampleCase(
        id="bank_kyc_otp_sms",
        title="Urgent Bank KYC Freeze & OTP Phishing SMS",
        channel="SMS",
        expected_risk="High / Critical Risk (75-95)",
        summary="Threatens immediate account freeze and asks for PAN, net-banking details, and OTP via a lookalike link.",
        message=(
            "ALERT: Dear Customer, your SBI YONO account is temporarily suspended due to "
            "incomplete PAN & Aadhaar KYC. Your balance will be frozen in 30 minutes. "
            "Verify immediately at http://sbi-kyc-update-india.example/verify and share the "
            "6-digit OTP and ATM PIN with our verification officer on +91-98XXXXXX12 to avoid "
            "Rs. 15,000 penalty."
        ),
    ),
    SampleCase(
        id="ed_email_isolation",
        title="Fake Enforcement Directorate (ED) Summons Email",
        channel="Email",
        expected_risk="Critical Scam (85-98)",
        summary="Uses fake legal jargon, non-bailable warrant threats, secrecy instructions, and demands a refundable security deposit.",
        message=(
            "Subject: FINAL NON-BAILABLE SUMMONS - ENFORCEMENT DIRECTORATE (PMLA CASE #ED/882/2026)\n\n"
            "You are hereby informed that Rs. 2.4 Crore of illicit hawala funds were routed "
            "through a bank account opened with your PAN card. You are directed to appear for "
            "mandatory online statement recording today at 1:00 PM. Do not consult any lawyer "
            "or inform relatives under Section 144 confidentiality rules. To stay out of "
            "judicial custody while verification is pending, deposit a refundable Rs. 1,25,000 "
            "bail surety bond via UPI/IMPS within 60 minutes. Non-compliance will trigger "
            "immediate physical arrest and property attachment."
        ),
    ),
    SampleCase(
        id="benign_bank_alert",
        title="Legitimate Bank Debit Alert (Safe Control)",
        channel="SMS",
        expected_risk="Low Risk (0-20)",
        summary="Standard bank notification with no demands for money, OTPs, secrecy, or threats.",
        message=(
            "HDFC Bank: Rs. 640.00 debited from A/c **4821 on 05-Dec-26 to UPI/Swiggy. "
            "Ref No 634019283712. Not you? Call official HDFC customer care on 1800-202-6161 "
            "or block card via HDFC MobileBanking app. HDFC Bank never asks for OTP, PIN, or CVV."
        ),
    ),
]
