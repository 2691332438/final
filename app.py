from __future__ import annotations

import html
import os
import base64
from pathlib import Path

import streamlit as st

from petcare_ai.assistant import (
    answer_question,
    load_policy_text,
    load_test_cases,
    match_faq,
    run_evaluation,
)


SAMPLE_QUESTIONS = [
    "My cat has never boarded before. What paperwork do I need before booking?",
    "Can I drop off my cat at 7am on Saturday, and how much would two nights cost?",
    "What vaccines does my cat need before boarding?",
    "Can two cats from the same household stay together?",
    "Can you give my cat oral medication? What should I bring?",
]

ASSETS_DIR = Path(__file__).parent / "assets"

SERVICE_CARDS = [
    {
        "key": "boarding",
        "title": "Cat Boarding",
        "icon": ":material/home:",
        "question": "My cat has never boarded before. What paperwork do I need before booking?",
    },
    {
        "key": "cat_condos",
        "title": "Cat Condos",
        "icon": ":material/pets:",
        "question": "Can two cats from the same household stay together?",
    },
    {
        "key": "vaccines",
        "title": "Vaccines",
        "icon": ":material/vaccines:",
        "question": "What vaccines does my cat need before boarding?",
    },
    {
        "key": "medication",
        "title": "Medication",
        "icon": ":material/medication:",
        "question": "Can you give my cat oral medication? What should I bring?",
    },
    {
        "key": "policy",
        "title": "Policy Search",
        "icon": ":material/search:",
        "question": "Can I drop off my cat at 7am on Saturday, and how much would two nights cost?",
    },
]


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            :root {
                --pet-bg: #f5f7fb;
                --pet-panel: #ffffff;
                --pet-ink: #182433;
                --pet-muted: #617083;
                --pet-line: #dfe6ee;
                --pet-teal: #28797c;
                --pet-teal-dark: #195b60;
                --pet-coral: #c86b54;
                --pet-green: #2f7a53;
                --pet-amber: #a76820;
            }

            .stApp {
                background:
                    linear-gradient(180deg, rgba(40, 121, 124, 0.08), rgba(245, 247, 251, 0) 300px),
                    var(--pet-bg);
                color: var(--pet-ink);
            }

            .block-container {
                max-width: 1180px;
                padding-top: 2rem;
                padding-bottom: 3rem;
            }

            h1, h2, h3, h4 {
                color: var(--pet-ink);
                letter-spacing: 0;
            }

            h1 {
                font-size: 2.35rem;
                line-height: 1.05;
                margin-bottom: 0.35rem;
            }

            h2, h3 {
                margin-top: 0.2rem;
            }

            div[data-testid="stTabs"] button {
                border-radius: 8px 8px 0 0;
                font-weight: 650;
            }

            div[data-testid="stTabs"] button p {
                color: var(--pet-muted) !important;
                font-weight: 700;
            }

            div[data-testid="stTabs"] button[aria-selected="true"] {
                color: var(--pet-teal-dark);
                border-bottom-color: var(--pet-teal);
            }

            div[data-testid="stTabs"] button[aria-selected="true"] p {
                color: var(--pet-teal-dark) !important;
            }

            div[data-testid="stWidgetLabel"] p,
            label p,
            .stMarkdown,
            .stTextArea label,
            .stSelectbox label {
                color: var(--pet-ink) !important;
            }

            .stButton > button {
                border-radius: 8px;
                border: 1px solid var(--pet-line);
                font-weight: 700;
                min-height: 2.7rem;
                background: #ffffff;
                color: var(--pet-ink);
            }

            .stButton > button[kind="primary"] {
                background: var(--pet-teal);
                border-color: var(--pet-teal);
                color: #ffffff;
            }

            .stButton > button[kind="primary"] p {
                color: #ffffff !important;
            }

            .stButton > button p {
                color: inherit !important;
            }

            .stTextArea textarea,
            .stSelectbox div[data-baseweb="select"] > div {
                border-radius: 8px;
                border-color: var(--pet-line);
                background: #ffffff;
                color: var(--pet-ink);
            }

            .stTextArea textarea,
            .stTextArea textarea::placeholder,
            .stSelectbox div[data-baseweb="select"] span {
                color: var(--pet-ink) !important;
            }

            .stTextArea textarea:focus {
                border-color: var(--pet-teal);
                box-shadow: 0 0 0 1px var(--pet-teal);
            }

            .stMetric {
                background: #ffffff;
                border: 1px solid var(--pet-line);
                border-radius: 8px;
                padding: 0.8rem 0.95rem;
            }

            div[data-testid="stExpander"] {
                border: 1px solid var(--pet-line);
                border-radius: 8px;
                background: #ffffff;
            }

            .pet-shell {
                background: var(--pet-panel);
                border: 1px solid var(--pet-line);
                border-radius: 8px;
                padding: 1.15rem;
                box-shadow: 0 10px 30px rgba(24, 36, 51, 0.06);
                margin-bottom: 1rem;
            }

            .pet-header {
                border: 1px solid var(--pet-line);
                border-radius: 8px;
                padding: 1.15rem 1.25rem;
                background:
                    linear-gradient(135deg, rgba(40, 121, 124, 0.13), rgba(200, 107, 84, 0.08)),
                    #ffffff;
                margin-bottom: 1.15rem;
                overflow: hidden;
            }

            .pet-hero-grid {
                display: grid;
                grid-template-columns: minmax(0, 1fr) minmax(260px, 360px);
                gap: 1.2rem;
                align-items: center;
            }

            .pet-hero-art {
                width: 100%;
                min-height: 170px;
                border-radius: 8px;
                object-fit: cover;
                border: 1px solid rgba(40, 121, 124, 0.16);
                box-shadow: 0 12px 28px rgba(24, 36, 51, 0.08);
                background: #f4fafb;
            }

            .pet-eyebrow {
                color: var(--pet-teal-dark);
                font-size: 0.78rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.4rem;
            }

            .pet-subtitle {
                max-width: 760px;
                color: var(--pet-muted);
                font-size: 1rem;
                line-height: 1.55;
                margin: 0.35rem 0 0;
            }

            .pet-strip {
                display: flex;
                flex-wrap: wrap;
                gap: 0.55rem;
                margin-top: 1rem;
            }

            .pet-chip {
                border: 1px solid rgba(40, 121, 124, 0.23);
                background: rgba(40, 121, 124, 0.08);
                color: var(--pet-teal-dark);
                border-radius: 999px;
                padding: 0.3rem 0.62rem;
                font-size: 0.82rem;
                font-weight: 700;
            }

            .service-grid {
                margin-bottom: 0.65rem;
            }

            .pet-panel-title {
                color: var(--pet-ink);
                font-size: 0.92rem;
                font-weight: 800;
                margin-bottom: 0.55rem;
                text-transform: uppercase;
                letter-spacing: 0.06em;
            }

            .pet-help {
                color: var(--pet-muted);
                line-height: 1.55;
                font-size: 0.94rem;
                margin: 0;
            }

            .pet-result {
                border-left: 4px solid var(--pet-teal);
                background: #ffffff;
                border-radius: 8px;
                padding: 1rem 1.1rem;
                border-top: 1px solid var(--pet-line);
                border-right: 1px solid var(--pet-line);
                border-bottom: 1px solid var(--pet-line);
                margin-bottom: 0.9rem;
                line-height: 1.55;
            }

            .pet-checklist {
                display: grid;
                gap: 0.55rem;
                margin-bottom: 0.9rem;
            }

            .pet-check-item {
                border: 1px solid var(--pet-line);
                background: #ffffff;
                border-radius: 8px;
                padding: 0.68rem 0.8rem;
                line-height: 1.45;
            }

            .pet-status-ok,
            .pet-status-warn {
                border-radius: 8px;
                padding: 0.75rem 0.85rem;
                font-weight: 700;
                margin-bottom: 0.9rem;
            }

            .pet-status-ok {
                color: var(--pet-green);
                background: rgba(47, 122, 83, 0.10);
                border: 1px solid rgba(47, 122, 83, 0.26);
            }

            .pet-status-warn {
                color: var(--pet-amber);
                background: rgba(167, 104, 32, 0.12);
                border: 1px solid rgba(167, 104, 32, 0.28);
            }

            .pet-kicker {
                color: var(--pet-muted);
                font-size: 0.86rem;
                margin-top: 0.15rem;
            }

            .pet-small-list {
                margin: 0.25rem 0 0;
                padding-left: 1rem;
                color: var(--pet-muted);
                line-height: 1.55;
            }

            .pet-baseline {
                border: 1px solid rgba(200, 107, 84, 0.28);
                background: rgba(200, 107, 84, 0.07);
                border-radius: 8px;
                padding: 0.85rem;
                line-height: 1.5;
            }

            .mini-cat-row {
                display: grid;
                grid-template-columns: 74px minmax(0, 1fr);
                gap: 0.8rem;
                align-items: center;
                margin-top: 0.75rem;
                border-top: 1px solid var(--pet-line);
                padding-top: 0.75rem;
            }

            .mini-cat {
                width: 74px;
                height: 74px;
                border-radius: 8px;
                object-fit: cover;
                border: 1px solid rgba(40, 121, 124, 0.20);
                background: #f4fafb;
            }

            @media (max-width: 900px) {
                .pet-hero-grid,
                .service-grid {
                    grid-template-columns: 1fr;
                }

                .service-grid {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def html_block(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def asset_data_uri(filename: str) -> str:
    path = ASSETS_DIR / filename
    if not path.exists():
        fallback_names = ("cat_banner.png", "cat_banner.jpg", "cat_banner.jpeg", "cat_banner.webp", "cat_banner.svg", "cat_banner1.svg")
        path = next((ASSETS_DIR / name for name in fallback_names if (ASSETS_DIR / name).exists()), path)

    mime_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }
    mime_type = mime_types.get(path.suffix.lower(), "application/octet-stream")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def render_header() -> None:
    cat_art = asset_data_uri("cat_banner.png")
    st.markdown(
        f"""
        <div class="pet-header">
            <div class="pet-hero-grid">
                <div>
                    <div class="pet-eyebrow">F a f i Support Desk</div>
                    <h1>Grounded Policy Assistant</h1>
                    <p class="pet-subtitle">
                        Draft customer-ready answers for cat boarding questions, backed by policy evidence,
                        with a booking-readiness checklist and staff-review flags.
                    </p>
                    <div class="pet-strip">
                        <span class="pet-chip">Cat boarding policy search</span>
                        <span class="pet-chip">Baseline comparison</span>
                        <span class="pet-chip">Human review guardrails</span>
                    </div>
                </div>
                <img class="pet-hero-art" src="{cat_art}" alt="Cat boarding illustration">
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_service_cards() -> None:
    if "selected_service" not in st.session_state:
        st.session_state.selected_service = "boarding"

    st.markdown('<div class="pet-panel-title">Service Shortcuts</div>', unsafe_allow_html=True)
    columns = st.columns(len(SERVICE_CARDS), gap="small")
    for column, service in zip(columns, SERVICE_CARDS):
        with column:
            is_selected = st.session_state.selected_service == service["key"]
            button_type = "primary" if is_selected else "secondary"
            if st.button(
                service["title"],
                key=f"service_{service['key']}",
                icon=service["icon"],
                type=button_type,
                width="stretch",
                help=f"Load a {service['title']} example question.",
            ):
                st.session_state.selected_service = service["key"]
                st.session_state.question = service["question"]


def render_guidance_panel() -> None:
    cat_art = asset_data_uri("cat_banner.png")
    st.markdown(
        f"""
        <div class="pet-shell">
            <div class="pet-panel-title">Best Use</div>
            <p class="pet-help">
                Use one cat boarding question at a time. Strong examples include pricing, lobby hours,
                Rabies/FVRCP vaccination records, first stays, oral medication, cancellation, pickup,
                and cat condo rules.
            </p>
            <div class="mini-cat-row">
                <img class="mini-cat" src="{cat_art}" alt="Small cat illustration">
                <p class="pet-help">Built for cat boarding desk workflows, with cat-only policy evidence.</p>
            </div>
        </div>
        <div class="pet-shell">
            <div class="pet-panel-title">Human Review</div>
            <ul class="pet-small-list">
                <li>Medical advice or dosing</li>
                <li>Contagious illness or aggression</li>
                <li>After-hours exceptions</li>
                <li>Final booking approvals</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_answer_result(result, baseline_answer: str, baseline_keywords: list[str], baseline_score: int) -> None:
    st.markdown("### Draft Response")
    st.markdown(
        f'<div class="pet-result">{html_block(result.answer)}</div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Booking-Readiness Checklist")
    checklist_html = "".join(
        f'<div class="pet-check-item">{html.escape(item)}</div>' for item in result.checklist
    )
    st.markdown(f'<div class="pet-checklist">{checklist_html}</div>', unsafe_allow_html=True)

    if result.staff_review_required:
        st.markdown(
            '<div class="pet-status-warn">Staff review required before this answer is treated as final.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="pet-status-ok">No special staff escalation was triggered by this question.</div>',
            unsafe_allow_html=True,
        )

    with st.expander("Agentic search plan and retrieved evidence", expanded=True):
        st.markdown("**Search steps**")
        for step in result.search_steps:
            st.write(f"- {step.reason} Query: `{step.query}`")

        st.markdown("**Evidence used**")
        for chunk in result.evidence:
            score = result.evidence_scores.get(chunk.id, 0)
            st.write(f"**{chunk.title}** (`{chunk.id}`, score {score})")
            st.text(chunk.content)

    with st.expander("Keyword FAQ baseline comparison"):
        if baseline_score > 0:
            keyword_text = ", ".join(baseline_keywords)
            st.markdown(f"Matched baseline keywords: `{keyword_text}`")
        else:
            st.markdown("No FAQ keyword match.")
        st.markdown(
            f'<div class="pet-baseline">{html_block(baseline_answer)}</div>',
            unsafe_allow_html=True,
        )


def render_assistant_tab() -> None:
    left, right = st.columns([0.68, 0.32], gap="large")

    with left:
        with st.container(border=True):
            st.markdown('<div class="pet-panel-title">Customer Question</div>', unsafe_allow_html=True)

            if "question" not in st.session_state:
                st.session_state.question = SAMPLE_QUESTIONS[0]

            sample = st.selectbox("Load an example", SAMPLE_QUESTIONS)
            load_example = st.button("Load Selected Example", width="stretch")
            if load_example:
                st.session_state.question = sample

            question = st.text_area(
                "Customer message",
                key="question",
                height=130,
                placeholder="Paste one customer question about cat boarding policy.",
            )

            use_llm = st.toggle(
                "Use Groq generation when GROQ_API_KEY is available",
                value=True,
                help="Without a Groq API key, the app still runs in deterministic demo mode using retrieved policy evidence.",
            )

            generate = st.button("Generate Response", type="primary", width="stretch")

    with right:
        render_guidance_panel()

    if generate:
        if not question.strip():
            st.warning("Enter a customer question first.")
            return

        result = answer_question(question, use_llm=use_llm)
        baseline_answer, baseline_keywords, baseline_score = match_faq(question)

        if result.mode == "deterministic-demo" and use_llm and not os.getenv("GROQ_API_KEY"):
            st.info("GROQ_API_KEY is not set, so this run used deterministic demo mode.")

        render_answer_result(result, baseline_answer, baseline_keywords, baseline_score)

    else:
        st.markdown(
            """
            <div class="pet-shell">
                <div class="pet-panel-title">Ready State</div>
                <p class="pet-help">
                    Choose a sample or paste a real customer message, then generate a grounded response.
                    The output will appear here with the policy evidence and keyword-baseline comparison.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_evaluation_tab() -> None:
    st.markdown(
        """
        <div class="pet-shell">
            <div class="pet-panel-title">Evaluation Summary</div>
            <p class="pet-help">
                The test set compares the agentic policy search workflow against the simpler keyword FAQ baseline.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    rows, summary = run_evaluation(load_test_cases())

    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Agentic workflow passed", f"{summary['assistant_passed']}/{summary['total_cases']}")
    metric_b.metric("Keyword baseline passed", f"{summary['baseline_passed']}/{summary['total_cases']}")
    metric_c.metric("Expected policy coverage", summary["average_chunk_coverage"])

    st.dataframe(rows, width="stretch")


def render_policy_tab() -> None:
    st.markdown(
        """
        <div class="pet-shell">
            <div class="pet-panel-title">Policy Knowledge Base</div>
            <p class="pet-help">
                Synthetic F a f i policies used for retrieval and grounded answer generation.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.text(load_policy_text())


def main() -> None:
    st.set_page_config(page_title="F a f i Support Assistant", layout="wide")
    inject_styles()
    render_header()
    render_service_cards()

    assistant_tab, evaluation_tab, policy_tab = st.tabs(
        ["Assistant", "Evaluation", "Policy Knowledge Base"]
    )
    with assistant_tab:
        render_assistant_tab()
    with evaluation_tab:
        render_evaluation_tab()
    with policy_tab:
        render_policy_tab()


if __name__ == "__main__":
    main()
