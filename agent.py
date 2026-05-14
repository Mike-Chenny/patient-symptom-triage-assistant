"""Patient Symptom Triage Assistant Agent.

Agent loop:
1. Perception: collect and structure user input.
2. Reasoning: check red flags and apply simple safety rules.
3. Action: generate risk level, next step, doctor summary, and questions.
4. Memory: optionally append a summary to a local CSV file.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from safety_rules import (
    MEDICAL_DISCLAIMER,
    RED_FLAG_OPTIONS,
    clean_text,
    decide_triage_level,
    get_red_flag_labels,
    has_emergency_red_flag,
    has_self_harm_risk,
)


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_MEMORY_PATH = PROJECT_ROOT / "data" / "symptom_log.csv"

MEMORY_FIELDS = [
    "memory_schema_version",
    "interaction_id",
    "timestamp",
    "main_symptom",
    "duration",
    "duration_days_estimate",
    "severity",
    "age_group",
    "optional_notes",
    "red_flag_count",
    "red_flags",
    "self_harm_risk",
    "risk_level",
    "suggested_next_step",
    "decision_reasoning",
    "safety_warning",
    "doctor_summary",
    "questions_for_doctor",
    "rest_plan",
    "llm_attempted",
    "llm_used",
    "llm_model",
    "llm_message",
]

MEMORY_SCHEMA_VERSION = "3"


class PatientTriageAgent:
    """A small safety-aware, rule-based triage navigation agent."""

    def __init__(self, memory_path: Path | str = DEFAULT_MEMORY_PATH) -> None:
        self.memory_path = Path(memory_path)

    def perceive_input(self, user_input: dict[str, Any]) -> dict[str, Any]:
        """Structure raw UI input into a consistent symptom record."""
        selected_red_flags = [
            key for key in user_input.get("selected_red_flags", []) if key in RED_FLAG_OPTIONS
        ]

        structured = {
            "main_symptom": clean_text(user_input.get("main_symptom")),
            "duration": clean_text(user_input.get("duration")),
            "severity": clean_text(user_input.get("severity")).lower(),
            "age_group": clean_text(user_input.get("age_group")).lower(),
            "optional_notes": clean_text(user_input.get("optional_notes")),
            "selected_red_flag_keys": selected_red_flags,
            "selected_red_flags": get_red_flag_labels(selected_red_flags),
        }

        if not structured["main_symptom"]:
            structured["main_symptom"] = "Not provided"
        if not structured["duration"]:
            structured["duration"] = "Not provided"

        return structured

    def check_red_flags(self, structured_input: dict[str, Any]) -> dict[str, Any]:
        """Identify red flags and special safety cases."""
        selected_keys = structured_input.get("selected_red_flag_keys", [])
        selected_labels = structured_input.get("selected_red_flags", [])

        return {
            "has_red_flags": bool(selected_labels),
            "red_flags": selected_labels,
            "is_emergency": has_emergency_red_flag(selected_keys),
            "has_self_harm_risk": has_self_harm_risk(selected_keys),
        }

    def decide_risk_level(
        self,
        structured_input: dict[str, Any],
        red_flag_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make an explainable triage-level decision using rule-based logic."""
        return decide_triage_level(
            severity=structured_input.get("severity", ""),
            duration=structured_input.get("duration", ""),
            age_group=structured_input.get("age_group", ""),
            selected_red_flags=structured_input.get("selected_red_flag_keys", []),
        )

    def generate_doctor_summary(
        self,
        structured_input: dict[str, Any],
        risk_decision: dict[str, Any],
        red_flag_result: dict[str, Any],
    ) -> str:
        """Generate a concise, doctor-facing visit summary."""
        red_flags = red_flag_result["red_flags"] or ["None reported"]
        notes = structured_input.get("optional_notes") or "None provided"
        duration_days = risk_decision.get("duration_days_estimate")
        duration_estimate = (
            "unknown" if duration_days is None else f"about {duration_days:g} day(s)"
        )

        return (
            "Doctor visit summary - not a diagnosis.\n"
            f"Main symptom or concern: {structured_input['main_symptom']}\n"
            f"Duration reported: {structured_input['duration']} ({duration_estimate})\n"
            f"Severity selected: {structured_input['severity']}\n"
            f"Age group: {structured_input['age_group']}\n"
            f"Red flags selected: {', '.join(red_flags)}\n"
            f"Additional notes: {notes}\n"
            f"Prototype risk level: {risk_decision['risk_level']}\n"
            f"Suggested navigation step: {risk_decision['suggested_next_step']}\n"
            f"Disclaimer: {MEDICAL_DISCLAIMER}"
        )

    def generate_questions(
        self,
        structured_input: dict[str, Any],
        risk_decision: dict[str, Any],
        red_flag_result: dict[str, Any],
    ) -> list[str]:
        """Generate safe, non-diagnostic questions for a clinician.

        The question pattern is informed by public patient-safety guidance:
        prepare a symptom timeline, discuss medicines/supplements/allergies,
        ask what tests are for, clarify follow-up, and ask what warning signs
        should prompt urgent care.
        """
        symptom_text = structured_input.get("main_symptom", "").lower()
        optional_notes = structured_input.get("optional_notes", "")
        duration = structured_input.get("duration", "not provided")
        severity = structured_input.get("severity", "not provided")
        risk_level = risk_decision["risk_level"]

        questions: list[str] = []
        tailored_questions: list[str] = []

        if risk_level in {"High", "Emergency"}:
            questions.append(
                "Given the current risk level and symptom severity, should I be assessed urgently today or sent to an emergency service?"
            )
        elif risk_level == "Medium":
            questions.append(
                "Based on this symptom pattern, how soon should I book an appointment or seek clinical advice?"
            )

        if any(word in symptom_text for word in ["pain", "ache", "sore", "cramp"]):
            tailored_questions.append(
                "For the pain or discomfort, should I track location, character, spread, triggers, timing, and what relieves or worsens it?"
            )

        if any(word in symptom_text for word in ["fever", "temperature", "chills"]):
            tailored_questions.append(
                "For the fever or chills, what temperature pattern, hydration signs, rash, neck stiffness, confusion, or worsening symptoms should I monitor?"
            )

        if any(word in symptom_text for word in ["cough", "breath", "breathing", "wheeze", "chest"]):
            tailored_questions.extend(
                [
                    "Should my breathing rate, oxygen saturation, temperature, or chest examination be checked during the appointment?",
                    "Are there breathing or chest-related warning signs I should treat as urgent, such as worsening breathlessness, chest pain, blue lips, confusion, or coughing blood?",
                ]
            )

        if any(word in symptom_text for word in ["vomit", "nausea", "diarrhea", "stool", "abdominal", "stomach"]):
            tailored_questions.extend(
                [
                    "For digestive symptoms, should I track fluid intake, vomiting or stool frequency, blood, black stool, weight change, or signs of dehydration?",
                    "Would abdominal examination, urine testing, blood tests, stool tests, or imaging ever be considered, and what would make those necessary?",
                ]
            )

        if any(word in symptom_text for word in ["dizzy", "weak", "numb", "confus", "faint", "headache"]):
            tailored_questions.extend(
                [
                    "For neurological symptoms, what changes in weakness, numbness, confusion, fainting, vision, speech, balance, or headache pattern would be urgent?",
                    "Should I record when these symptoms occur, how long they last, and whether they are linked to posture, exertion, food, stress, or medicines?",
                ]
            )

        questions.extend(
            [
                (
                    f"What details about the timeline should I clarify, such as when it started, "
                    f"whether it is changing, and what makes it better or worse? "
                    f"My reported duration is: {duration}."
                ),
                (
                    f"How should I describe the severity pattern more precisely? "
                    f"I selected {severity}; should I track a 0 to 10 score, frequency, or impact on daily activities?"
                ),
            ]
        )
        questions.extend(tailored_questions)
        questions.extend(
            [
                "What possible causes or serious conditions do you need to consider or rule out based on this symptom pattern?",
                "Could any current medicines, allergies, supplements, existing conditions, recent illness, surgery, travel, or lifestyle factors be relevant?",
                "Would any observations or tests be appropriate to clarify the problem, and what would each test result help you decide?",
                "What warning signs or changes would mean I should seek urgent or emergency care before a planned follow-up?",
                "What follow-up plan should I use if symptoms persist, worsen, or new symptoms appear?",
            ]
        )

        if optional_notes:
            note_text = optional_notes.rstrip(".!?")
            questions.insert(
                min(4, len(questions)),
                f"My additional note was: \"{note_text}\". Does this change what you would check, ask, or monitor?",
            )

        if red_flag_result.get("has_self_harm_risk"):
            questions.insert(
                0,
                "What immediate safety plan, crisis support, and trusted contact should I use right now?"
            )

        return self._deduplicate_questions(questions)[:8]

    def generate_rest_plan(
        self,
        structured_input: dict[str, Any],
        risk_decision: dict[str, Any],
        red_flag_result: dict[str, Any],
    ) -> str:
        """Generate a conservative rest and monitoring plan.

        This is not treatment advice. It gives practical, low-risk rest
        planning language and preserves the rule-based triage next step.
        """
        symptom = structured_input["main_symptom"]
        duration = structured_input["duration"]
        severity = structured_input["severity"]
        age_group = structured_input["age_group"]
        risk_level = risk_decision["risk_level"]
        next_step = risk_decision["suggested_next_step"]

        if red_flag_result.get("has_self_harm_risk"):
            return (
                "Rest and safety plan - not medical advice.\n"
                "1. Immediate safety: Do not stay alone if you feel at risk of self-harm. "
                "Contact emergency services, a crisis line, or a trusted person who can stay with you now.\n"
                "2. Environment: Move away from anything you could use to harm yourself if you can do so safely.\n"
                "3. Support: Ask a trusted person to help you contact professional support.\n"
                "4. Monitoring: Focus on immediate safety rather than home rest planning.\n"
                f"5. Next step: {next_step}\n"
                f"Disclaimer: {MEDICAL_DISCLAIMER}"
            )

        if risk_level == "Emergency":
            return (
                "Rest and safety plan - not medical advice.\n"
                "1. Immediate action: Do not use home rest as a substitute for urgent care.\n"
                "2. Activity: Sit or lie in a safe position while arranging emergency help; avoid driving yourself if possible.\n"
                "3. Support: Ask someone nearby to stay with you and help communicate symptoms.\n"
                "4. Monitoring: Note symptom onset, changes, and selected red flags to tell emergency staff.\n"
                f"5. Next step: {next_step}\n"
                f"Disclaimer: {MEDICAL_DISCLAIMER}"
            )

        activity_line = "Use gentle pacing and avoid strenuous activity until symptoms improve."
        if risk_level == "High":
            activity_line = (
                "Rest in a calm setting and avoid strenuous activity while arranging urgent clinical advice."
            )
        elif risk_level == "Medium":
            activity_line = (
                "Reduce demanding activity, take breaks, and arrange non-emergency clinical advice if symptoms continue."
            )

        age_line = ""
        if age_group in {"child", "older adult"}:
            age_line = (
                " Because the age group is child or older adult, ask a caregiver or trusted person "
                "to help monitor changes."
            )

        return (
            "Rest and monitoring plan - not medical advice.\n"
            f"Context: {symptom}; duration: {duration}; severity: {severity}; risk level: {risk_level}.\n"
            f"1. Activity and sleep: {activity_line} Prioritise regular sleep and short rest periods.{age_line}\n"
            "2. Fluids and food: Drink fluids as tolerated and eat light, familiar food if you feel able. "
            "Seek professional advice if vomiting, dehydration signs, or inability to keep fluids down occurs.\n"
            "3. Symptom monitoring: Record temperature if relevant, symptom severity, timing, triggers, "
            "what improves or worsens symptoms, and any new red flags.\n"
            "4. Support and environment: Keep your phone nearby, avoid being isolated if symptoms feel concerning, "
            "and prepare the doctor summary for the appointment.\n"
            f"5. When to seek urgent help: Follow this suggested next step: {next_step}\n"
            f"Disclaimer: {MEDICAL_DISCLAIMER}"
        )

    @staticmethod
    def _deduplicate_questions(questions: list[str]) -> list[str]:
        """Keep generated questions unique while preserving order."""
        seen: set[str] = set()
        unique_questions: list[str] = []
        for question in questions:
            normalized = question.lower().strip()
            if normalized in seen:
                continue
            seen.add(normalized)
            unique_questions.append(question)
        return unique_questions

    def generate_response(
        self,
        user_input: dict[str, Any],
        *,
        use_local_llm: bool = True,
        llm_model: str = "llama3.2:1b",
    ) -> dict[str, Any]:
        """Run the full Perception -> Reasoning -> Action loop."""
        structured = self.perceive_input(user_input)
        red_flags = self.check_red_flags(structured)
        risk_decision = self.decide_risk_level(structured, red_flags)
        doctor_summary = self.generate_doctor_summary(structured, risk_decision, red_flags)
        questions = self.generate_questions(structured, risk_decision, red_flags)
        rest_plan = self.generate_rest_plan(structured, risk_decision, red_flags)

        response = {
            "agent_loop": {
                "perception": "Structured the user's symptom text and context.",
                "reasoning": "Checked red flags and applied rule-based triage logic.",
                "action": "Generated navigation advice, doctor summary, and questions.",
                "memory": "Can append a local CSV record when the user chooses Save.",
            },
            "structured_input": structured,
            "red_flag_result": red_flags,
            "risk_level": risk_decision["risk_level"],
            "suggested_next_step": risk_decision["suggested_next_step"],
            "duration_days_estimate": risk_decision["duration_days_estimate"],
            "decision_reasoning": risk_decision["reasoning"],
            "safety_warning": risk_decision["safety_warning"],
            "doctor_summary": doctor_summary,
            "questions_for_doctor": questions,
            "rest_plan": rest_plan,
            "disclaimer": MEDICAL_DISCLAIMER,
            "llm_status": {
                "attempted": False,
                "used": False,
                "model": llm_model,
                "message": "Local LLM enhancement was disabled.",
            },
        }

        if use_local_llm and response["risk_level"] == "Emergency":
            response["llm_status"] = {
                "attempted": False,
                "used": False,
                "model": llm_model,
                "message": "Local LLM was skipped for Emergency output so urgent safety wording is not delayed or changed.",
            }
        elif use_local_llm:
            try:
                from local_llm import enhance_response_with_local_llm

                response = enhance_response_with_local_llm(response, model=llm_model)
            except Exception as exc:
                response["llm_status"] = {
                    "attempted": True,
                    "used": False,
                    "model": llm_model,
                    "message": f"Local LLM enhancement failed, so rule-based output was used: {exc}",
                }

        return response

    def ensure_memory_schema(self) -> None:
        """Create or migrate the CSV memory file to the current schema."""
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.memory_path.exists():
            with self.memory_path.open("w", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=MEMORY_FIELDS)
                writer.writeheader()
            return

        if self.memory_path.stat().st_size == 0:
            with self.memory_path.open("w", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=MEMORY_FIELDS)
                writer.writeheader()
            return

        with self.memory_path.open("r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            existing_fields = reader.fieldnames or []
            existing_rows = list(reader)

        if existing_fields == MEMORY_FIELDS:
            return

        with self.memory_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=MEMORY_FIELDS)
            writer.writeheader()
            for old_row in existing_rows:
                migrated_row = {field: old_row.get(field, "") for field in MEMORY_FIELDS}
                migrated_row["memory_schema_version"] = (
                    migrated_row["memory_schema_version"] or MEMORY_SCHEMA_VERSION
                )
                migrated_row["interaction_id"] = migrated_row["interaction_id"] or uuid4().hex[:12]
                if old_row.get("red_flags"):
                    migrated_row["red_flag_count"] = str(
                        0 if old_row["red_flags"] == "None reported" else len(old_row["red_flags"].split(";"))
                    )
                writer.writerow(migrated_row)

    def load_memory(self) -> list[dict[str, str]]:
        """Load saved memory rows using the current schema."""
        self.ensure_memory_schema()
        with self.memory_path.open("r", newline="", encoding="utf-8") as csv_file:
            return list(csv.DictReader(csv_file))

    def build_memory_row(self, response: dict[str, Any]) -> dict[str, str]:
        """Convert a full agent response into a rich, CSV-friendly memory row."""
        structured = response["structured_input"]
        red_flags = structured["selected_red_flags"]
        questions = response["questions_for_doctor"]
        llm_status = response["llm_status"]
        duration_days = response.get("duration_days_estimate")

        return {
            "memory_schema_version": MEMORY_SCHEMA_VERSION,
            "interaction_id": uuid4().hex[:12],
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "main_symptom": structured["main_symptom"],
            "duration": structured["duration"],
            "duration_days_estimate": "" if duration_days is None else f"{duration_days:g}",
            "severity": structured["severity"],
            "age_group": structured["age_group"],
            "optional_notes": structured["optional_notes"],
            "red_flag_count": str(len(red_flags)),
            "red_flags": "; ".join(red_flags) or "None reported",
            "self_harm_risk": str(response["red_flag_result"]["has_self_harm_risk"]),
            "risk_level": response["risk_level"],
            "suggested_next_step": response["suggested_next_step"],
            "decision_reasoning": " | ".join(response["decision_reasoning"]),
            "safety_warning": response["safety_warning"],
            "doctor_summary": response["doctor_summary"],
            "questions_for_doctor": " | ".join(questions),
            "rest_plan": response["rest_plan"],
            "llm_attempted": str(llm_status["attempted"]),
            "llm_used": str(llm_status["used"]),
            "llm_model": llm_status["model"],
            "llm_message": llm_status["message"],
        }

    def save_to_memory(self, response: dict[str, Any]) -> Path:
        """Append the latest result to the local symptom log CSV."""
        self.ensure_memory_schema()
        row = self.build_memory_row(response)

        with self.memory_path.open("a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=MEMORY_FIELDS)
            writer.writerow(row)

        return self.memory_path
