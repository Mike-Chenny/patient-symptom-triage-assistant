"""Rule-based safety logic for the Patient Symptom Triage Assistant Agent.

The rules in this file are intentionally simple and conservative. They do not
diagnose conditions or recommend treatment. They only support healthcare
navigation decisions for a university prototype.
"""

from __future__ import annotations

import re
from typing import Iterable


MEDICAL_DISCLAIMER = (
    "This prototype is not medical advice and does not provide diagnosis or "
    "treatment. It is only a symptom organisation and healthcare navigation "
    "tool. Please consult a qualified healthcare professional for personal "
    "medical advice. If symptoms feel life-threatening, contact local emergency "
    "services immediately."
)

SELF_HARM_SUPPORT_MESSAGE = (
    "Self-harm or suicidal thoughts were selected. Please seek immediate help "
    "now: contact local emergency services, go to the nearest emergency "
    "department, or contact a trusted person who can stay with you. If you are "
    "in New Zealand, call 111 for immediate danger. If you are elsewhere, use "
    "your local emergency number."
)


RED_FLAG_OPTIONS = {
    "chest_pain": "Chest pain",
    "difficulty_breathing": "Difficulty breathing",
    "severe_worsening_pain": "Severe or worsening pain",
    "fainting_loss_consciousness": "Fainting or loss of consciousness",
    "vomiting_blood": "Vomiting blood",
    "black_stool": "Black stool",
    "high_fever": "High fever",
    "sudden_weakness_numbness": "Sudden weakness or numbness",
    "self_harm_risk": "Suicidal thoughts or self-harm risk",
}

EMERGENCY_RED_FLAG_KEYS = set(RED_FLAG_OPTIONS)
SELF_HARM_KEY = "self_harm_risk"

RISK_LEVELS = ("Low", "Medium", "High", "Emergency")


def clean_text(value: object) -> str:
    """Return a safe, display-ready string for user-provided values."""
    if value is None:
        return ""
    return str(value).strip()


def get_red_flag_labels(selected_keys: Iterable[str]) -> list[str]:
    """Map red-flag ids from the UI to readable labels."""
    labels: list[str] = []
    for key in selected_keys:
        if key in RED_FLAG_OPTIONS:
            labels.append(RED_FLAG_OPTIONS[key])
    return labels


def parse_duration_days(duration_text: str) -> float | None:
    """Estimate duration in days from a short free-text duration field.

    Examples:
    - "12 hours" -> 0.5
    - "3 days" -> 3
    - "2 weeks" -> 14
    - "1 month" -> 30
    """
    text = clean_text(duration_text).lower()
    if not text:
        return None

    if "today" in text or "this morning" in text or "few hours" in text:
        return 0.0
    if "yesterday" in text or "one day" in text:
        return 1.0
    if "week" in text and not re.search(r"\d", text):
        return 7.0
    if "month" in text and not re.search(r"\d", text):
        return 30.0

    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return None

    value = float(match.group(1))
    if "hour" in text or "hr" in text:
        return value / 24
    if "week" in text:
        return value * 7
    if "month" in text:
        return value * 30
    if "year" in text:
        return value * 365
    return value


def has_emergency_red_flag(selected_keys: Iterable[str]) -> bool:
    """Return True when any selected red flag is treated as emergency."""
    return any(key in EMERGENCY_RED_FLAG_KEYS for key in selected_keys)


def has_self_harm_risk(selected_keys: Iterable[str]) -> bool:
    """Return True when the mental health emergency flag is selected."""
    return SELF_HARM_KEY in set(selected_keys)


def decide_triage_level(
    *,
    severity: str,
    duration: str,
    age_group: str,
    selected_red_flags: Iterable[str],
) -> dict[str, object]:
    """Apply conservative rule-based triage logic.

    The output is explainable by design: each decision includes a short list of
    rules that contributed to the risk level.
    """
    severity_value = clean_text(severity).lower()
    age_value = clean_text(age_group).lower()
    selected_keys = list(selected_red_flags)
    duration_days = parse_duration_days(duration)
    reasons: list[str] = []

    if has_self_harm_risk(selected_keys):
        reasons.append("Self-harm or suicidal thoughts were selected.")
        return {
            "risk_level": "Emergency",
            "suggested_next_step": SELF_HARM_SUPPORT_MESSAGE,
            "safety_warning": SELF_HARM_SUPPORT_MESSAGE,
            "duration_days_estimate": duration_days,
            "reasoning": reasons,
        }

    if has_emergency_red_flag(selected_keys):
        reasons.append("One or more red-flag warning signs were selected.")
        return {
            "risk_level": "Emergency",
            "suggested_next_step": (
                "Seek urgent medical help now. Contact local emergency services "
                "or go to the nearest emergency department, especially if the "
                "symptom is severe, sudden, or worsening."
            ),
            "safety_warning": (
                "Red-flag symptoms can be time-sensitive. This tool cannot judge "
                "the full situation, so urgent professional assessment is safer."
            ),
            "duration_days_estimate": duration_days,
            "reasoning": reasons,
        }

    risk_score = 0

    if severity_value == "severe":
        risk_score = max(risk_score, 3)
        reasons.append("Severity was marked as severe.")
    elif severity_value == "moderate":
        risk_score = max(risk_score, 2)
        reasons.append("Severity was marked as moderate.")
    elif severity_value == "mild":
        risk_score = max(risk_score, 1)
        reasons.append("Severity was marked as mild.")
    else:
        risk_score = max(risk_score, 2)
        reasons.append("Severity was unclear, so the agent used a cautious level.")

    if duration_days is not None and duration_days > 7:
        risk_score = max(risk_score, 2)
        reasons.append("Duration appears longer than 7 days.")

    if age_value in {"child", "older adult"} and risk_score >= 2:
        risk_score = max(risk_score, 2)
        reasons.append("Child or older adult age group selected, so caution is increased.")

    if risk_score >= 3:
        risk_level = "High"
        suggested_next_step = (
            "Arrange same-day or urgent healthcare advice from a clinician, "
            "urgent care clinic, or local health service. Use emergency services "
            "if symptoms worsen or any red flag appears."
        )
        safety_warning = (
            "Severe symptoms may need prompt professional assessment even when "
            "no checkbox red flag was selected."
        )
    elif risk_score == 2:
        risk_level = "Medium"
        suggested_next_step = (
            "Book a non-emergency appointment or contact a healthcare provider "
            "for advice, especially if symptoms persist, worsen, or affect daily "
            "activities."
        )
        safety_warning = (
            "Monitor symptoms and seek urgent care if red flags develop or the "
            "situation becomes worse."
        )
    else:
        risk_level = "Low"
        suggested_next_step = (
            "Consider self-monitoring and routine healthcare advice if needed. "
            "Seek medical help if symptoms persist, worsen, or new warning signs "
            "appear."
        )
        safety_warning = (
            "Low risk in this prototype does not mean no risk. The agent may miss "
            "important context, so use professional advice when unsure."
        )

    return {
        "risk_level": risk_level,
        "suggested_next_step": suggested_next_step,
        "safety_warning": safety_warning,
        "duration_days_estimate": duration_days,
        "reasoning": reasons,
    }
