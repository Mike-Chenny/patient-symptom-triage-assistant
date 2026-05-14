# Patient Symptom Triage Assistant Agent

GitHub repository link: https://github.com/Mike-Chenny/patient-symptom-triage-assistant

## Overview

This repository contains a small intelligent software agent prototype for COMPSCI767 Assignment 2. The project is a Streamlit-based Python web app that helps a user organise symptom information, identify selected red-flag warning signs, estimate a healthcare navigation risk level, and generate a concise doctor-visit summary.

The prototype uses transparent rule-based logic for safety-critical triage decisions and a local Ollama LLM for language generation. It does not require OpenAI, paid APIs, or external medical services. The local LLM can polish the doctor summary, generate clinician questions, and create a conservative rest plan, but it does not decide the triage level.

## Safety Statement

This prototype is not medical advice and does not provide diagnosis or treatment. It is only a symptom organisation and healthcare navigation tool. Users should consult a qualified healthcare professional for personal medical advice. If symptoms feel life-threatening, users should contact local emergency services immediately.

## Agent Capabilities

- Perceives user input from a Streamlit form.
- Structures symptom text, duration, severity, age group, optional notes, and red flags.
- Checks selected red-flag warning signs.
- Applies explainable rule-based triage logic.
- Generates a risk level: Low, Medium, High, or Emergency.
- Generates a suggested next step, doctor summary, clinician questions, and rest plan.
- Uses a local Ollama model by default for non-emergency text generation.
- Generates source-informed clinician questions about timeline, severity, medicines, tests, warning signs, and follow-up.
- Shows safety warnings and medical disclaimers.
- Saves a richer interaction memory log to `data/symptom_log.csv`.
- Displays a memory dashboard with recent records, risk distribution, and saved summaries.
- Provides a healthcare-themed Streamlit UI with light/dark mode styling and structured output cards.

## System Design

```text
User Symptom Input
        |
        v
Perception Module
        |
        v
Symptom Structuring
        |
        v
Red-Flag Safety Checker
        |
        v
Risk Decision Module
        |
        v
Action Generator
  +-------------+----------------+----------------------+----------------+
  |             |                |                      |                |
  v             v                v                      v                v
Risk Level   Next Step     Doctor Summary      Clinician Questions   Rest Plan
                  |                |                      |                |
                  |                +----------+-----------+----------------+
                  |                           |
                  |                           v
                  |                 Default Local Ollama LLM
                  |                 Text Enhancement Only
                  |                 No Risk Override
        |
        v
Rich Memory Logger
        |
        v
Saved Symptom Log CSV and Memory Dashboard
```

Implementation mapping:
- `app.py`: Streamlit interface.
- `agent.py`: Agent loop: perception, reasoning, action, and memory.
- `safety_rules.py`: Rule-based safety and triage logic.
- `local_llm.py`: Local Ollama text enhancement and conservative rest-plan generation.
- `data/symptom_log.csv`: Local memory log with structured interaction history.
- `assets/medical_hero.jpg`: Healthcare-themed visual asset used in the UI.
- `scripts/`: Windows PowerShell helper scripts for Ollama and Streamlit.
- `outputs/example_triage_summary.txt`: Example output.

## Triage Rules

- If any red-flag checkbox is selected, the prototype returns Emergency.
- If suicidal thoughts or self-harm risk is selected, the prototype shows an immediate emergency support message.
- If severity is severe and no red flag is selected, the prototype returns High.
- If severity is moderate or duration is longer than 7 days, the prototype returns at least Medium.
- If symptoms are mild and no red flags exist, the prototype can return Low.
- The system must not diagnose diseases and does not recommend treatment.
- The local LLM cannot override these rules.

## Memory Mechanism

The app uses `data/symptom_log.csv` as local memory. Each saved interaction records:

- schema version and interaction id
- timestamp
- main symptom, duration, severity, age group, and optional notes
- duration estimate in days when it can be parsed
- selected red flags and red-flag count
- self-harm risk flag
- risk level and suggested next step
- rule-based reasoning
- safety warning
- generated doctor summary
- questions to ask a doctor
- rest and monitoring plan
- local LLM status, model name, and status message

The Streamlit Memory tab displays recent records, a risk distribution chart, and a detailed saved-record viewer.

## Clinician Question Generation

The `Clinician Questions` tab generates appointment-preparation questions. The questions are informed by public patient-safety guidance from MedlinePlus, AHRQ, CDC, MyHealthfinder, and NIMH. The app focuses on:

- symptom timeline, progression, triggers, and relieving factors
- severity pattern and impact on daily activities
- medicines, allergies, supplements, existing conditions, and recent health changes
- whether tests or observations may help clarify the problem
- what results would change the next step
- warning signs that should prompt urgent care
- follow-up plan if symptoms persist or worsen
- mental health safety planning when self-harm risk is selected

The local LLM rewrites and tailors these questions using the user's symptom context by default. It still cannot diagnose, recommend treatment, or change the risk level.

## Rest and Monitoring Plan

The `Rest Plan` tab uses the rule-based risk result plus the local LLM to generate a conservative plan for:

- activity level and sleep
- fluids and light food as tolerated
- symptom monitoring
- support and environment
- when to seek urgent help

This is not treatment advice. For Emergency results, the app prioritises urgent help and does not suggest home rest as a substitute for care.

## Installation on Windows PowerShell

Run these commands from the project folder:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation scripts, run this command for the current session, then activate again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

## Running the App

Recommended command:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\.venv\Scripts\Activate.ps1
.\scripts\run_app.ps1
```

Open the local URL shown in PowerShell, usually `http://localhost:8501`.

Manual alternative:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\scripts\start_ollama_project.ps1
.\.venv\Scripts\streamlit.exe run app.py
```

## Local LLM Setup

This project has been prepared to use a local lightweight Ollama model:

```text
Model: llama3.2:1b
Model storage: D:\UoA\COMPSCI767\Assignment2\models\ollama
Ollama executable: D:\UoA\COMPSCI767\Assignment2\tools\ollama\bin\ollama.exe
```

The model and Ollama runtime are intentionally ignored by Git because they are large local files.

To install the project-local Ollama runtime and download the lightweight model on a new Windows machine:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\scripts\install_ollama_standalone.ps1
```

Start the local Ollama service:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\scripts\start_ollama_project.ps1
```

If you need to re-download the lightweight model:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\scripts\pull_lightweight_model.ps1
```

Run the app and start Ollama together:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\scripts\run_app.ps1
```

The app uses the local model by default when generating non-emergency results. The risk level remains rule-based.
For Emergency results, the app skips LLM enhancement so urgent safety wording is not delayed or changed.

## User Interface

The Streamlit interface includes:

- healthcare-themed hero image and subtle page background
- light/dark mode compatible colours
- structured input form
- boxed tab controls for Overview, Doctor Summary, Clinician Questions, Rest Plan, and Memory
- output cards instead of long unstructured text blocks
- memory dashboard with recent records and risk distribution

## Visual Asset

The app uses a healthcare-themed image from Unsplash:

- Photo: "A doctor holding a stethoscope"
- Photographer: Nappy
- URL: https://unsplash.com/photos/a-doctor-holding-a-stethoscope-mXa7dxma2ag
- Local file: `assets/medical_hero.jpg`

## Example Inputs

Low risk example:
- Main symptom: Mild sore throat and tiredness
- Duration: 2 days
- Severity: mild
- Age group: adult
- Red flags: none

Medium risk example:
- Main symptom: Cough and fatigue
- Duration: 10 days
- Severity: moderate
- Age group: adult
- Red flags: none

Emergency example:
- Main symptom: Chest discomfort and shortness of breath
- Duration: 2 hours
- Severity: severe
- Age group: adult
- Red flags: chest pain, difficulty breathing

More examples are available in `sample_inputs.md`.

## Demo Video

Placeholder: Add your 2-minute demo video link here and in `DEMO_VIDEO.md`.

Example:

```text
Demo video: https://youtu.be/YOUR-DEMO-LINK
```

Suggested recording structure is available in `DEMO_VIDEO.md`.

## Screenshots

Place final screenshots in the `screenshots` folder. Suggested screenshots:
- app homepage
- filled input form
- generated triage result
- generated rest plan
- saved symptom log and memory dashboard
- terminal running Streamlit

See `report_materials/screenshot_guide.md` and `screenshots/README_screenshot_instructions.md`.

Automatically captured example screenshots are included:
- `screenshots/01_homepage_auto.png`
- `screenshots/02_filled_form_auto.png`
- `screenshots/03_triage_result_auto.png`
- `screenshots/04_rest_plan_auto.png`
- `screenshots/05_memory_auto.png`

## Report Materials

Final Word report:
- `FINAL_REPORT_2_PAGE.docx`

The `report_materials` folder contains:
- `report_outline.md`: ready-to-use 2-page report structure
- `system_design_diagram.md`: text-based system design diagram
- `screenshot_guide.md`: screenshot checklist for the report

## Suggested Git Commit Checkpoints

1. Initial project structure and Streamlit setup
2. Added triage agent logic
3. Added safety red-flag checker
4. Added memory logging
5. Added local Ollama LLM integration
6. Added rest plan and clinician questions
7. Improved UI, dark mode, and structured output cards
8. Added README and report materials
9. Final polish and screenshots

## Repository Checklist

- [x] Streamlit app
- [x] Rule-based agent
- [x] Safety red-flag checker
- [x] Default local Ollama LLM enhancement
- [x] Healthcare-themed visual UI asset
- [x] Light/dark mode compatible UI
- [x] Structured output cards
- [x] Rest and monitoring plan
- [x] Local CSV memory
- [x] Memory dashboard and richer saved interaction records
- [x] Example output
- [x] README reproduction instructions
- [x] Report outline and diagram materials
- [x] Word report generated
- [x] Example screenshots generated
- [ ] Demo video link added
