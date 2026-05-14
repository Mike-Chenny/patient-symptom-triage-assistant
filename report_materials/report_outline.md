# Two-Page Report Outline

## Page 1 - System Design

### GitHub Repository Link

Placeholder: `https://github.com/YOUR-USERNAME/patient-symptom-triage-agent`

### Project Goal

This project implements a small intelligent software agent prototype called the Patient Symptom Triage Assistant Agent. The goal is to help a user organise symptom information, identify selected red-flag warning signs, estimate an appropriate healthcare navigation level, and generate a concise doctor-visit summary.

The prototype does not provide diagnosis or treatment. It uses transparent rule-based logic and displays safety disclaimers in the interface and generated outputs. A local Ollama LLM is enabled by default for non-emergency outputs to improve wording of the doctor summary, clinician questions, and rest plan, but it cannot override the rule-based risk decision.

### System Design Diagram

Paste or adapt the diagram from `report_materials/system_design_diagram.md`.

### Design Explanation

Perception:
The Streamlit interface collects the user's symptom text, duration, severity, age group, optional notes, and red-flag checkbox selections. The `PatientTriageAgent.perceive_input()` method structures this into a consistent dictionary.

Reasoning:
The agent checks selected red flags using `check_red_flags()` and applies the explainable rules in `safety_rules.py`. Any selected red flag produces an Emergency level. Severe symptoms produce at least High, while symptoms lasting longer than 7 days or moderate severity produce at least Medium.

Action:
The agent generates the risk level, suggested next step, safety warning, doctor summary, source-informed questions to ask a healthcare professional, and a rest and monitoring plan. These questions focus on symptom timeline, severity, medicines, tests, warning signs, and follow-up. The local LLM is enabled by default for non-emergency results to rewrite the summary, questions, and rest plan in clearer, context-aware language, but the wording avoids diagnosis and treatment recommendations.

Memory:
When the user clicks Save, the agent appends a rich interaction record to `data/symptom_log.csv`. The record includes timestamp, interaction id, symptom details, optional notes, duration estimate, red flags, risk level, rule reasoning, safety warning, doctor summary, questions, rest plan, and local LLM status. The Streamlit Memory tab then displays a small dashboard with recent records and risk distribution.

Safety:
The system is safety-aware by design. It treats red flags conservatively, includes a special self-harm safety message, keeps final triage decisions deterministic, and repeatedly states that the prototype is not medical advice.

## Page 2 - Screenshots and Demonstration

### Screenshot 1: App Homepage

Placeholder: Insert screenshot of the title, project description, disclaimer, and input form.

Explanation: The homepage shows the user-facing perception interface with a healthcare-themed image and safety disclaimer before collecting symptom information.

### Screenshot 2: Filled Input Form

Placeholder: Insert screenshot of an example symptom form before analysis.

Explanation: This demonstrates how the agent perceives structured and unstructured information, including symptom text, duration, severity, age group, notes, and red flags.

### Screenshot 3: Generated Triage Result

Placeholder: Insert screenshot of the generated output after clicking Analyse Symptoms.

Explanation: This shows the reasoning and action stages: red flags detected, risk level, suggested next step, doctor summary, clinician questions, rest plan, local LLM status, and disclaimer.

### Screenshot 4: Saved Symptom Log

Placeholder: Insert screenshot of the Streamlit memory dashboard or saved CSV log.

Explanation: This demonstrates the memory mechanism. The saved row records the input, reasoning, action output, safety warning, and LLM status for later review.

### Demo Video Explanation

Placeholder: Add a 2-minute demo video link in the README and GitHub repository. The video should show launching Streamlit, entering one low or medium risk example, entering one emergency example, and saving a result to the CSV memory log.
