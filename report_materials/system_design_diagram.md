# System Design Diagram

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
                  |                |                      |
                  |                +----------+-----------+
                  |                           |
                  |                           v
                  |                 Default Local LLM
                  |                 Text Enhancement
                  |                 (No Risk Override)
  |             |                |                      |
  +-------------+----------------+----------------------+
        |
        v
Safety Disclaimer and Warning
        |
        v
Rich Memory Logger
        |
        v
Saved Symptom Log CSV
        |
        v
Memory Dashboard
```

## Module Mapping

- `app.py`: Streamlit user interface and interaction flow.
- `agent.py`: Agent loop implementation: perception, reasoning, action, and memory.
- `safety_rules.py`: Explainable rule-based triage and safety logic.
- `local_llm.py`: Default local Ollama enhancement for wording and conservative rest planning.
- Clinician questions are generated from user context plus source-informed safety categories.
- `data/symptom_log.csv`: Local CSV memory file with input, reasoning, action output, safety, and LLM status.
- `outputs/example_triage_summary.txt`: Example generated output for the report and README.
