"""Streamlit UI for the Patient Symptom Triage Assistant Agent."""

from __future__ import annotations

import base64
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from agent import DEFAULT_MEMORY_PATH, PatientTriageAgent
from local_llm import DEFAULT_LOCAL_MODEL, ensure_local_llm_ready
from safety_rules import MEDICAL_DISCLAIMER, RED_FLAG_OPTIONS


PROJECT_ROOT = Path(__file__).resolve().parent
HERO_IMAGE = PROJECT_ROOT / "assets" / "medical_hero.jpg"


def image_data_uri(image_path: Path) -> str:
    """Return a data URI for a local image asset."""
    if not image_path.exists():
        return ""
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def apply_theme() -> None:
    """Apply a lightweight healthcare-themed visual style."""
    background_uri = image_data_uri(HERO_IMAGE)
    st.markdown(
        f"""
        <style>
        .stApp {{
            background:
                linear-gradient(90deg, var(--background-color) 0%, rgba(255, 255, 255, 0.92) 42%, rgba(255, 255, 255, 0.78) 100%),
                url("{background_uri}");
            background-size: cover;
            background-position: center right;
            background-attachment: fixed;
        }}

        @media (prefers-color-scheme: dark) {{
            .stApp {{
                background:
                    linear-gradient(90deg, var(--background-color) 0%, rgba(14, 17, 23, 0.94) 44%, rgba(14, 17, 23, 0.82) 100%),
                    url("{background_uri}");
                background-size: cover;
                background-position: center right;
                background-attachment: fixed;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        :root {
            --care-ink: var(--text-color);
            --care-muted: var(--text-color);
            --care-teal: #1f8a8a;
            --care-green: #2f8f5b;
            --care-coral: #c65b4a;
            --care-surface: var(--background-color);
            --care-card: var(--secondary-background-color);
            --care-card-alt: var(--background-color);
            --care-border: rgba(31, 138, 138, 0.36);
            --care-input: var(--background-color);
            --care-input-text: var(--text-color);
            --care-tab-active: rgba(31, 138, 138, 0.16);
        }

        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1180px;
        }

        h1, h2, h3 {
            color: var(--care-ink) !important;
            letter-spacing: 0;
        }

        .hero-panel {
            border: 1px solid var(--care-border);
            border-radius: 8px;
            padding: 1.35rem 1.35rem;
            background: var(--care-card);
            box-shadow: 0 10px 28px rgba(23, 50, 77, 0.08);
        }

        .hero-panel h1 {
            color: var(--care-ink) !important;
        }

        .hero-eyebrow {
            color: var(--care-teal);
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 0.25rem;
        }

        .hero-copy {
            color: var(--care-muted) !important;
            opacity: 0.82;
            font-size: 1.02rem;
            line-height: 1.55;
        }

        .hero-column {
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .visual-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
        }

        .visual-card {
            border: 1px solid var(--care-border);
            border-radius: 8px;
            background: var(--care-card);
            padding: 0.78rem;
            min-height: 5.5rem;
            box-shadow: 0 8px 22px rgba(23, 50, 77, 0.06);
        }

        .visual-card strong {
            display: block;
            color: var(--care-ink) !important;
            font-size: 0.92rem;
            margin-top: 0.45rem;
        }

        .visual-card span {
            color: var(--care-muted) !important;
            font-size: 0.82rem;
            opacity: 0.78;
        }

        .visual-icon {
            width: 1.55rem;
            height: 1.55rem;
            border-radius: 999px;
            display: grid;
            place-items: center;
            background: rgba(31, 138, 138, 0.14);
            color: var(--care-teal);
            font-weight: 800;
        }

        div[data-testid="stMetric"] {
            background: var(--care-card);
            border: 1px solid var(--care-border);
            border-radius: 8px;
            padding: 0.75rem 0.9rem;
        }

        div[data-testid="stMetricLabel"] {
            color: var(--care-muted) !important;
            opacity: 0.72;
        }

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricDelta"] {
            color: var(--care-ink) !important;
        }

        section[data-testid="stSidebar"] {
            background: var(--care-surface);
            border-right: 1px solid var(--care-border);
        }

        div[data-testid="stForm"] {
            border: 1px solid var(--care-border);
            border-radius: 8px;
            padding: 1rem;
            background: var(--care-card);
        }

        div[data-testid="stForm"] h1,
        div[data-testid="stForm"] h2,
        div[data-testid="stForm"] h3,
        div[data-testid="stForm"] label,
        div[data-testid="stForm"] p,
        div[data-testid="stForm"] span {
            color: var(--care-ink) !important;
        }

        div[data-testid="stTextArea"] textarea,
        div[data-testid="stTextInput"] input,
        div[data-baseweb="select"] > div {
            background-color: var(--care-input) !important;
            color: var(--care-input-text) !important;
            border-color: var(--care-border) !important;
        }

        div[data-testid="stTextArea"] textarea::placeholder,
        div[data-testid="stTextInput"] input::placeholder {
            color: var(--care-muted) !important;
            opacity: 1 !important;
        }

        div[data-testid="stAlert"] {
            border-radius: 8px;
        }

        div[data-testid="stAlert"] p {
            color: inherit !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 0.55rem;
            border-bottom: 0 !important;
            flex-wrap: wrap;
        }

        .stTabs [data-baseweb="tab"] {
            background: var(--care-card);
            border: 1px solid var(--care-border);
            border-radius: 8px;
            color: var(--care-muted) !important;
            padding: 0.55rem 0.85rem;
            min-height: 2.35rem;
        }

        .stTabs [aria-selected="true"] {
            background: var(--care-tab-active);
            border-color: var(--care-teal);
            color: var(--care-ink) !important;
            font-weight: 700;
        }

        .stTabs [data-baseweb="tab-highlight"] {
            display: none;
        }

        .stTabs [data-baseweb="tab-border"] {
            display: none;
        }

        div[data-testid="stDataFrame"],
        div[data-testid="stJson"] {
            border: 1px solid var(--care-border);
            border-radius: 8px;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--care-border) !important;
            background: var(--care-card-alt);
            border-radius: 8px;
        }

        .small-note {
            color: var(--care-muted);
            font-size: 0.9rem;
            line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def risk_style(risk_level: str) -> str:
    """Return a Streamlit status method name for the risk level."""
    if risk_level == "Emergency":
        return "error"
    if risk_level == "High":
        return "warning"
    if risk_level == "Medium":
        return "info"
    return "success"


def risk_colour_text(risk_level: str) -> str:
    """Return a compact status phrase for metric display."""
    if risk_level == "Emergency":
        return "Immediate help"
    if risk_level == "High":
        return "Urgent advice"
    if risk_level == "Medium":
        return "Book advice"
    return "Monitor"


def clean_output_line(line: str) -> str:
    """Clean simple Markdown/list markers from model output lines."""
    cleaned = line.strip()
    cleaned = cleaned.strip("*")
    cleaned = re.sub(r"^\s*[-*]\s+", "", cleaned)
    return cleaned.strip()


def parse_summary_text(summary: str) -> tuple[str, list[tuple[str, str]], str]:
    """Parse a doctor summary into title, key-value facts, and disclaimer."""
    title = "Doctor Visit Summary"
    facts: list[tuple[str, str]] = []
    disclaimer = ""

    for raw_line in summary.splitlines():
        line = clean_output_line(raw_line)
        if not line:
            continue
        if "disclaimer:" in line.lower():
            disclaimer = line.split(":", 1)[1].strip() if ":" in line else line
            continue
        if ":" in line:
            key, value = line.split(":", 1)
            facts.append((key.strip(), value.strip()))
            continue
        if title == "Doctor Visit Summary":
            title = line
        else:
            facts.append(("Note", line))

    return title, facts, disclaimer


def parse_plan_sections(plan: str) -> tuple[list[tuple[str, list[str]]], str]:
    """Parse a generated rest plan into named sections and bullet items."""
    sections: list[tuple[str, list[str]]] = []
    current_title = "Overview"
    current_items: list[str] = []
    disclaimer = ""

    def flush_section() -> None:
        nonlocal current_items
        if current_items:
            sections.append((current_title, current_items))
            current_items = []

    for raw_line in plan.splitlines():
        line = clean_output_line(raw_line)
        if not line:
            continue

        if "disclaimer:" in line.lower():
            disclaimer = line.split(":", 1)[1].strip() if ":" in line else line
            continue

        numbered_match = re.match(r"^\d+\.\s*([^:]+):\s*(.+)$", line)
        if numbered_match:
            flush_section()
            current_title = numbered_match.group(1).strip()
            current_items = [numbered_match.group(2).strip()]
            continue

        plain_heading = (
            ":" not in line
            and not re.match(r"^\d+\.", line)
            and len(line) <= 70
            and line.lower()
            in {
                "activity and sleep",
                "fluids and food",
                "symptom monitoring",
                "support and environment",
                "when to seek urgent help",
                "rest and monitoring plan - not medical advice.",
                "rest and safety plan - not medical advice.",
            }
        )
        if plain_heading:
            flush_section()
            current_title = line.rstrip(".")
            continue

        current_items.append(re.sub(r"^\d+\.\s*", "", line))

    flush_section()
    return sections, disclaimer


def render_key_value_sections(facts: list[tuple[str, str]]) -> None:
    """Render key-value output as responsive cards."""
    for index in range(0, len(facts), 2):
        cols = st.columns(2)
        for col, pair in zip(cols, facts[index : index + 2]):
            key, value = pair
            with col:
                with st.container(border=True):
                    st.markdown(f"**{key}**")
                    st.write(value or "Not provided")


def group_questions(questions: list[str]) -> list[tuple[str, list[str]]]:
    """Group clinician questions into clearer sections."""
    groups = {
        "Urgency and Red Flags": [],
        "Symptom Pattern": [],
        "Clinical Assessment": [],
        "Monitoring and Follow-up": [],
    }

    for question in questions:
        lower_question = question.lower()
        if any(word in lower_question for word in ["urgent", "emergency", "warning", "red flag", "self-harm", "crisis"]):
            groups["Urgency and Red Flags"].append(question)
        elif any(word in lower_question for word in ["timeline", "severity", "track", "duration", "trigger", "pain", "breathing", "temperature"]):
            groups["Symptom Pattern"].append(question)
        elif any(word in lower_question for word in ["test", "examination", "medicine", "allerg", "condition", "rule out", "oxygen"]):
            groups["Clinical Assessment"].append(question)
        else:
            groups["Monitoring and Follow-up"].append(question)

    return [(title, items) for title, items in groups.items() if items]


def render_bulleted_section(title: str, items: list[str]) -> None:
    """Render a named section with each item as a separate point."""
    with st.container(border=True):
        st.markdown(f"### {title}")
        for item in items:
            st.markdown(f"- {item}")


def render_hero() -> None:
    """Render the top healthcare-themed header."""
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown(
            """
            <div class="hero-column">
                <div class="hero-panel">
                    <div class="hero-eyebrow">COMPSCI767 intelligent agent prototype</div>
                    <h1>Patient Symptom Triage Assistant Agent</h1>
                    <p class="hero-copy">
                        A safety-aware web agent that structures symptom input, checks red-flag warning signs,
                        applies explainable triage navigation rules, and prepares a doctor-visit summary.
                    </p>
                </div>
                <div class="visual-strip">
                    <div class="visual-card">
                        <div class="visual-icon">1</div>
                        <strong>Perception</strong>
                        <span>Symptom context</span>
                    </div>
                    <div class="visual-card">
                        <div class="visual-icon">2</div>
                        <strong>Safety</strong>
                        <span>Red-flag checks</span>
                    </div>
                    <div class="visual-card">
                        <div class="visual-icon">3</div>
                        <strong>Action</strong>
                        <span>Summary and plan</span>
                    </div>
                    <div class="visual-card">
                        <div class="visual-icon">4</div>
                        <strong>Memory</strong>
                        <span>Local CSV log</span>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        if HERO_IMAGE.exists():
            st.image(str(HERO_IMAGE), use_container_width=True)
            st.caption("Image source: Nappy on Unsplash")

    st.error(MEDICAL_DISCLAIMER)


def display_result(response: dict) -> None:
    """Render the agent output in the Streamlit page."""
    risk_level = response["risk_level"]
    status_method = getattr(st, risk_style(risk_level))

    metric_cols = st.columns(4)
    with metric_cols[0]:
        st.metric("Risk level", risk_level, risk_colour_text(risk_level))
    with metric_cols[1]:
        st.metric("Red flags", len(response["red_flag_result"]["red_flags"]))
    with metric_cols[2]:
        st.metric("Severity", response["structured_input"]["severity"].title())
    with metric_cols[3]:
        llm_label = "Used" if response["llm_status"]["used"] else "Rule-based"
        st.metric("Text engine", llm_label)

    status_method(f"Suggested next step: {response['suggested_next_step']}")

    overview_tab, summary_tab, questions_tab, rest_tab, memory_tab = st.tabs(
        ["Overview", "Doctor Summary", "Clinician Questions", "Rest Plan", "Memory"]
    )

    with overview_tab:
        structured = response["structured_input"]
        overview_facts = [
            ("Main symptom", structured["main_symptom"]),
            ("Duration", structured["duration"]),
            ("Severity", structured["severity"].title()),
            ("Age group", structured["age_group"].title()),
            ("Optional notes", structured["optional_notes"] or "None provided"),
            ("Estimated duration in days", response.get("duration_days_estimate") or "Unknown"),
        ]
        st.subheader("Structured Symptom Information")
        render_key_value_sections(overview_facts)

        red_flags = response["red_flag_result"]["red_flags"]
        if red_flags:
            render_bulleted_section("Red Flags Detected", red_flags)
        else:
            with st.container(border=True):
                st.markdown("### Red Flags Detected")
                st.success("None reported in the checkbox list.")

        render_bulleted_section("Why This Level Was Selected", response["decision_reasoning"])

        with st.container(border=True):
            st.markdown("### Safety Warning")
            st.warning(response["safety_warning"])
            st.info(response["disclaimer"])

        llm_status = response["llm_status"]
        with st.container(border=True):
            st.markdown("### Local Model Status")
            if llm_status["attempted"]:
                if llm_status["used"]:
                    st.success(llm_status["message"])
                else:
                    st.warning(llm_status["message"])
            else:
                st.write(llm_status["message"])

    with summary_tab:
        title, facts, disclaimer = parse_summary_text(response["doctor_summary"])
        st.subheader(title)
        render_key_value_sections(facts)
        if disclaimer:
            st.info(disclaimer)

    with questions_tab:
        st.caption(
            "These are appointment-preparation questions, not diagnosis or treatment advice. "
            "The local LLM rewrites them using the symptom context while preserving rule-based safety decisions."
        )
        for group_title, group_items in group_questions(response["questions_for_doctor"]):
            render_bulleted_section(group_title, group_items)

    with rest_tab:
        st.caption(
            "This is a conservative rest and monitoring plan, not treatment advice. "
            "For Emergency results, urgent help takes priority over home rest."
        )
        rest_sections, rest_disclaimer = parse_plan_sections(response["rest_plan"])
        for section_title, section_items in rest_sections:
            render_bulleted_section(section_title, section_items)
        if rest_disclaimer:
            st.info(rest_disclaimer)

    with memory_tab:
        memory_agent = PatientTriageAgent()
        st.write("Save this result to `data/symptom_log.csv` for the prototype memory log.")
        if st.button("Save result to local symptom log", use_container_width=True):
            saved_path = memory_agent.save_to_memory(response)
            st.session_state["latest_saved"] = True
            st.success(f"Saved to {saved_path}")

        render_memory_dashboard(memory_agent)


def render_memory_dashboard(agent: PatientTriageAgent) -> None:
    """Show saved memory records as a small prototype dashboard."""
    rows = agent.load_memory()
    if not rows:
        st.caption("No saved memory records yet.")
        return

    memory_df = pd.DataFrame(rows)
    memory_df["timestamp"] = pd.to_datetime(memory_df["timestamp"], errors="coerce")
    memory_df["red_flag_count"] = pd.to_numeric(
        memory_df["red_flag_count"], errors="coerce"
    ).fillna(0)

    high_attention_count = memory_df["risk_level"].isin(["High", "Emergency"]).sum()
    llm_used_count = memory_df["llm_used"].astype(str).str.lower().eq("true").sum()

    metric_cols = st.columns(4)
    with metric_cols[0]:
        st.metric("Saved records", len(memory_df))
    with metric_cols[1]:
        st.metric("High/Emergency", int(high_attention_count))
    with metric_cols[2]:
        st.metric("LLM-enhanced", int(llm_used_count))
    with metric_cols[3]:
        latest_risk = memory_df.sort_values("timestamp").iloc[-1]["risk_level"]
        st.metric("Latest risk", latest_risk)

    st.subheader("Risk Distribution")
    risk_counts = (
        memory_df["risk_level"]
        .value_counts()
        .reindex(["Low", "Medium", "High", "Emergency"], fill_value=0)
    )
    st.bar_chart(risk_counts)

    st.subheader("Recent Memory Records")
    display_columns = [
        "timestamp",
        "risk_level",
        "main_symptom",
        "duration",
        "severity",
        "age_group",
        "red_flag_count",
        "llm_used",
    ]
    existing_columns = [column for column in display_columns if column in memory_df.columns]
    st.dataframe(
        memory_df.sort_values("timestamp", ascending=False)[existing_columns].head(10),
        use_container_width=True,
    )

    record_options = []
    sorted_df = memory_df.sort_values("timestamp", ascending=False).reset_index(drop=True)
    for index, row in sorted_df.iterrows():
        timestamp = row["timestamp"]
        timestamp_text = (
            "Unknown time" if pd.isna(timestamp) else timestamp.strftime("%Y-%m-%d %H:%M:%S")
        )
        record_options.append(
            f"{index + 1}. {timestamp_text} - {row['risk_level']} - {row['main_symptom']}"
        )

    with st.expander("Inspect Saved Record"):
        selected_label = st.selectbox("Saved interaction", record_options)
        selected_index = record_options.index(selected_label)
        selected_row = sorted_df.iloc[selected_index]

        st.write(f"**Reasoning:** {selected_row.get('decision_reasoning', '')}")
        st.write(f"**Suggested next step:** {selected_row.get('suggested_next_step', '')}")
        st.write(f"**Safety warning:** {selected_row.get('safety_warning', '')}")
        st.text_area(
            "Saved doctor summary",
            selected_row.get("doctor_summary", ""),
            height=240,
        )
        st.text_area(
            "Saved questions",
            selected_row.get("questions_for_doctor", ""),
            height=130,
        )
        st.text_area(
            "Saved rest plan",
            selected_row.get("rest_plan", ""),
            height=180,
        )


def main() -> None:
    st.set_page_config(
        page_title="Patient Symptom Triage Assistant Agent",
        layout="wide",
    )
    apply_theme()

    llm_model = DEFAULT_LOCAL_MODEL
    ensure_local_llm_ready(model=llm_model)
    render_hero()

    agent = PatientTriageAgent()

    with st.form("symptom_form"):
        st.subheader("Symptom Input")
        main_symptom = st.text_area(
            "Main symptom or concern",
            placeholder="Example: I have had a headache and dizziness...",
            height=130,
        )
        col1, col2, col3 = st.columns(3)
        with col1:
            duration = st.text_input("Duration", placeholder="Example: 3 days")
        with col2:
            severity = st.selectbox("Severity", ["mild", "moderate", "severe"])
        with col3:
            age_group = st.selectbox("Age group", ["child", "adult", "older adult"])

        st.subheader("Red-Flag Warning Signs")
        selected_red_flags: list[str] = []
        flag_columns = st.columns(3)
        for index, (flag_key, label) in enumerate(RED_FLAG_OPTIONS.items()):
            with flag_columns[index % 3]:
                if st.checkbox(label, key=f"flag_{flag_key}"):
                    selected_red_flags.append(flag_key)

        optional_notes = st.text_area(
            "Optional notes",
            placeholder="Example: medicines, relevant history, recent travel, or triggers.",
            height=90,
        )

        submitted = st.form_submit_button("Analyse Symptoms", use_container_width=True)

    if submitted:
        with st.spinner("Analysing symptoms and applying safety rules..."):
            response = agent.generate_response(
                {
                    "main_symptom": main_symptom,
                    "duration": duration,
                    "severity": severity,
                    "age_group": age_group,
                    "selected_red_flags": selected_red_flags,
                    "optional_notes": optional_notes,
                },
                use_local_llm=True,
                llm_model=llm_model,
            )
        st.session_state["latest_response"] = response
        st.session_state["latest_saved"] = False

    if "latest_response" in st.session_state:
        st.divider()
        display_result(st.session_state["latest_response"])

    with st.expander("Agent Loop"):
        st.write("Perception -> Reasoning -> Action -> Memory")
        st.write(
            "The agent structures input, checks red flags, applies transparent rules, "
            "generates safe outputs, and can append a summary to a CSV log."
        )


if __name__ == "__main__":
    main()
