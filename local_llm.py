"""Optional local LLM enhancement using Ollama.

The LLM is deliberately not used for diagnosis, treatment advice, or final
triage decisions. It can polish the doctor summary, generate safer
doctor-visit questions, and tailor a conservative rest/monitoring plan after
the rule-based agent has already decided risk.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import requests

from safety_rules import MEDICAL_DISCLAIMER


DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_LOCAL_MODEL = "llama3.2:1b"
PROJECT_ROOT = Path(__file__).resolve().parent
PROJECT_OLLAMA_EXE = PROJECT_ROOT / "tools" / "ollama" / "bin" / "ollama.exe"
PROJECT_OLLAMA_MODELS = PROJECT_ROOT / "models" / "ollama"


def check_ollama_status(base_url: str = DEFAULT_OLLAMA_URL) -> dict[str, Any]:
    """Return availability and model list for the local Ollama service."""
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=3)
        response.raise_for_status()
        data = response.json()
        models = [model.get("name", "") for model in data.get("models", [])]
        return {"available": True, "models": models, "message": "Ollama is available."}
    except requests.RequestException as exc:
        return {"available": False, "models": [], "message": str(exc)}


def ensure_local_llm_ready(
    *,
    model: str = DEFAULT_LOCAL_MODEL,
    base_url: str = DEFAULT_OLLAMA_URL,
) -> dict[str, Any]:
    """Start the project-local Ollama service if needed and report readiness."""
    status = check_ollama_status(base_url)
    if status["available"]:
        status["model"] = model
        status["model_available"] = model in status["models"]
        return status

    if not PROJECT_OLLAMA_EXE.exists():
        return {
            "available": False,
            "models": [],
            "model": model,
            "model_available": False,
            "message": f"Ollama executable not found at {PROJECT_OLLAMA_EXE}",
        }

    PROJECT_OLLAMA_MODELS.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["OLLAMA_MODELS"] = str(PROJECT_OLLAMA_MODELS)
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    subprocess.Popen(
        [str(PROJECT_OLLAMA_EXE), "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=creationflags,
    )

    for _ in range(12):
        time.sleep(1)
        status = check_ollama_status(base_url)
        if status["available"]:
            status["model"] = model
            status["model_available"] = model in status["models"]
            return status

    return {
        "available": False,
        "models": [],
        "model": model,
        "model_available": False,
        "message": "Ollama did not respond after startup attempt.",
    }


def generate_local_text(
    prompt: str,
    *,
    model: str = DEFAULT_LOCAL_MODEL,
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout: int = 120,
) -> str:
    """Generate text from a local Ollama model."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 500,
        },
    }
    response = requests.post(f"{base_url}/api/generate", json=payload, timeout=timeout)
    response.raise_for_status()
    return response.json().get("response", "").strip()


def _ensure_disclaimer(text: str) -> str:
    """Make sure generated text keeps the medical safety boundary visible."""
    if "not medical advice" in text.lower():
        return text
    return f"{text.rstrip()}\n\nDisclaimer: {MEDICAL_DISCLAIMER}"


def _parse_questions(text: str) -> list[str]:
    """Parse model output into a compact list of safe doctor questions."""
    questions: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip("-*0123456789. ").strip()
        if not line:
            continue
        if not line.endswith("?"):
            continue
        questions.append(line)
    return questions[:6]


def _sanitize_rest_plan(text: str) -> str:
    """Remove overly specific timing or scheduling from model rest plans."""
    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        lower_line = line.lower()
        if "reduce demanding activity" in lower_line and re.search(r"\d", line):
            cleaned_lines.append("- Reduce demanding activity and take breaks as needed.")
            continue
        if ("take" in lower_line and "rest" in lower_line and "every" in lower_line) or "breaks every" in lower_line:
            cleaned_lines.append("- Take breaks when symptoms or fatigue increase.")
            continue
        if "prioritise regular sleep" in lower_line and re.search(r"\d", line):
            cleaned_lines.append("- Prioritise regular sleep and short rest periods.")
            continue
        if "prioritize regular sleep" in lower_line and re.search(r"\d", line):
            cleaned_lines.append("- Prioritise regular sleep and short rest periods.")
            continue
        if "sleep" in lower_line and re.search(r"\d", line):
            cleaned_lines.append("- Rest or sleep as tolerated, without forcing a strict schedule.")
            continue
        if "rest" in lower_line and re.search(r"\d", line):
            cleaned_lines.append("- Rest as tolerated without forcing a strict schedule.")
            continue
        if "record temperature" in lower_line and "every" in lower_line:
            cleaned_lines.append("- Record temperature if relevant and as practical.")
            continue
        cleaned_lines.append(line)

    cleaned_text = "\n".join(cleaned_lines)
    cleaned_text = re.sub(r"\(\s*\d+(?:-\d+)?\s*(?:hours?|minutes?)\s*\)", "", cleaned_text)
    return cleaned_text.strip()


def enhance_response_with_local_llm(
    response: dict[str, Any],
    *,
    model: str = DEFAULT_LOCAL_MODEL,
    base_url: str = DEFAULT_OLLAMA_URL,
) -> dict[str, Any]:
    """Polish outputs without changing rule-based triage decisions."""
    enhanced = dict(response)
    risk_level = response["risk_level"]
    next_step = response["suggested_next_step"]
    doctor_summary = response["doctor_summary"]

    summary_prompt = f"""
Rewrite the following doctor-visit summary in clear, concise clinical-note style.

Safety rules:
- Do not diagnose.
- Do not recommend treatment.
- Do not change the risk level.
- Preserve the suggested healthcare navigation step.
- Include that this is not medical advice.
- Return only the rewritten summary.

Risk level to preserve: {risk_level}
Suggested next step to preserve: {next_step}

Summary:
{doctor_summary}
""".strip()

    structured = response["structured_input"]
    red_flags = response["red_flag_result"]["red_flags"] or ["None reported"]
    seed_questions = "\n".join(f"- {question}" for question in response["questions_for_doctor"])

    questions_prompt = f"""
Generate 5 to 8 professional, context-aware questions the user can ask a healthcare professional.

Safety rules:
- Do not diagnose.
- Do not recommend treatment.
- Do not ask the model to decide the risk level.
- Do not reassure the user that symptoms are harmless.
- Keep questions in the user's voice, as questions they can ask a clinician.
- Use the user's symptom details below.
- Do not copy the seed questions word-for-word. Rewrite them into more specific, professional questions.
- Mention the user's symptom, duration, severity, relevant notes, and red-flag context where useful.
- Focus on warning signs, monitoring, appointment preparation, and follow-up.
- Cover only relevant areas from this checklist:
  symptom onset/timeline/progression; severity and function; triggers and relieving factors;
  medicines/allergies/supplements/existing conditions; recent illness/surgery/travel/lifestyle;
  possible serious causes to rule out; tests and what results would change; follow-up plan; urgent warning signs.
- Return each question on its own line beginning with "- ".

Risk level already decided by rules: {risk_level}
Main symptom: {structured["main_symptom"]}
Duration: {structured["duration"]}
Severity: {structured["severity"]}
Age group: {structured["age_group"]}
Red flags selected: {", ".join(red_flags)}
Optional notes: {structured["optional_notes"] or "None provided"}

Source-informed seed questions from the rule-based agent:
{seed_questions}

Doctor summary:
{doctor_summary}
""".strip()

    rest_prompt = f"""
Create a safe rest and monitoring plan for a patient to discuss or follow while waiting for appropriate care.

Safety rules:
- Do not diagnose.
- Do not recommend medicines, dosages, supplements, or treatment.
- Do not change the risk level or suggested next step.
- Do not say the user is safe to stay home if symptoms worsen or warning signs appear.
- Do not give exact sleep hours, fluid amounts, exercise frequencies, or strict schedules.
- Use flexible wording such as "as tolerated", "if able", and "avoid strenuous activity".
- Write directly to the user. Do not begin with "I can help".
- Keep it practical, conservative, and easy to scan.
- Include that this is not medical advice.
- Return only the plan text.
- Use these sections exactly:
  1. Activity and sleep
  2. Fluids and food
  3. Symptom monitoring
  4. Support and environment
  5. When to seek urgent help

Risk level already decided by rules: {risk_level}
Suggested next step to preserve: {next_step}
Main symptom: {structured["main_symptom"]}
Duration: {structured["duration"]}
Severity: {structured["severity"]}
Age group: {structured["age_group"]}
Red flags selected: {", ".join(red_flags)}
Optional notes: {structured["optional_notes"] or "None provided"}

Rule-based fallback rest plan:
{response["rest_plan"]}
""".strip()

    summary_text = generate_local_text(summary_prompt, model=model, base_url=base_url)
    question_text = generate_local_text(questions_prompt, model=model, base_url=base_url)
    rest_text = generate_local_text(rest_prompt, model=model, base_url=base_url)
    parsed_questions = _parse_questions(question_text)

    enhanced["doctor_summary"] = _ensure_disclaimer(summary_text)
    if parsed_questions:
        enhanced["questions_for_doctor"] = parsed_questions
    enhanced["rest_plan"] = _ensure_disclaimer(_sanitize_rest_plan(rest_text))
    enhanced["llm_status"] = {
        "attempted": True,
        "used": True,
        "model": model,
        "message": "Local Ollama model enhanced the wording. Rule-based triage was preserved.",
    }
    return enhanced
