# Demo Video Link

Demo video: `TODO: add 2-minute demo video URL here`

## Suggested 2-Minute Demo Structure

1. Show the GitHub repository and README reproduction instructions.
2. Start the app with:

```powershell
cd D:\UoA\COMPSCI767\Assignment2
.\.venv\Scripts\Activate.ps1
.\scripts\run_app.ps1
```

3. Open `http://localhost:8501`.
4. Enter a medium-risk example:
   - Main symptom: Cough, fatigue, and mild shortness of breath after a recent cold
   - Duration: 10 days
   - Severity: moderate
   - Age group: adult
   - Red flags: none
5. Show the generated Overview, Doctor Summary, Clinician Questions, and Rest Plan tabs.
6. Save the result to memory and show the Memory dashboard.
7. Briefly show an Emergency red-flag example and explain that rule-based safety overrides the LLM.

## Safety Note

Mention in the demo that the system is not medical advice, does not diagnose or treat, and uses the LLM only for wording and rest-plan generation after rule-based safety checks.
