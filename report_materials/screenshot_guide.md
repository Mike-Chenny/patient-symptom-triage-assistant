# Screenshot Guide

Use these screenshots for Page 2 of the final 2-page report.

## 1. App Homepage

Capture the Streamlit page showing:
- title: Patient Symptom Triage Assistant Agent
- healthcare-themed image
- project description
- medical safety disclaimer
- empty input form
- healthcare-themed image

## 2. Filled Input Form

Capture the form with one complete example before pressing Analyse Symptoms:
- main symptom text
- duration
- severity
- age group
- selected red flags if testing an emergency case
- optional notes

## 3. Generated Triage Result

Capture the page after pressing Analyse Symptoms. Include:
- structured symptom information
- red flags detected
- risk level
- suggested next step
- doctor summary
- source-informed clinician questions
- rest and monitoring plan
- safety disclaimer
- rest and monitoring plan

## 4. Saved Symptom Log

After clicking Save result to local symptom log, capture:
- Streamlit memory dashboard with metrics and risk distribution, or
- `data/symptom_log.csv` opened in VS Code or Excel

Try to include:
- saved records count
- risk distribution chart
- recent memory records table
- expanded saved-record details

## 5. Terminal Running Streamlit

Capture PowerShell showing:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

This screenshot is useful evidence that the project can be reproduced locally.

## 6. Local LLM Running

Capture PowerShell showing:

```powershell
.\scripts\start_ollama_project.ps1
.\tools\ollama\bin\ollama.exe list
```

This screenshot shows that the lightweight `llama3.2:1b` model is installed locally.
