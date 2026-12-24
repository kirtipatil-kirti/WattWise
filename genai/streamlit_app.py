"""Optional standalone Streamlit demo for Member 3's WattWise Generative AI module.

Run with:
    python -m streamlit run genai/streamlit_app.py
"""

from __future__ import annotations

import streamlit as st

from genai.chatbot import answer_energy_question
from genai.config import get_settings
from genai.data_summary import check_datasets_available
from genai.recommendations import generate_recommendations
from genai.report_generator import generate_monthly_report
from genai.schemas import (
    ChatMessage,
    ChatRequest,
    MonthlyReportRequest,
    RecommendationRequest,
)

st.set_page_config(page_title="WattWise AI – Member 3 Demo", page_icon="⚡", layout="wide")
st.title("⚡ WattWise – Generative AI Energy Assistant (Member 3 Demo)")

settings = get_settings()
datasets = check_datasets_available(settings)

with st.sidebar:
    st.header("Configuration")
    st.write(f"**Provider:** `Google Gemini`")
    st.write(f"**Mode:** `{'MOCK' if settings.use_mock_mode else 'LIVE (Gemini)'}`")
    st.write(f"**Model:** `{settings.gemini_model}`")
    st.write("**Datasets:**")
    for name, ok in datasets.items():
        st.write(f"- `{name}`: {'✅' if ok else '❌'}")

    household_id = st.selectbox(
        "Household ID",
        options=["IN_HOME_001", "IN_HOME_002", "IN_HOME_003", "UCI_HOUSEHOLD_1"],
        index=0,
    )
    dataset_source = st.selectbox(
        "Dataset Source",
        options=["auto", "synthetic_indian", "uci_hourly", "uci_daily"],
        index=0,
    )
    tariff = st.number_input("Tariff (per kWh)", min_value=0.0, value=7.5, step=0.5)
    currency = st.text_input("Currency", value="INR")

tab_chat, tab_recs, tab_report = st.tabs(
    ["💬 AI Energy Assistant", "💡 Recommendations", "📊 Monthly Report"]
)

with tab_chat:
    st.subheader("Ask About Your Electricity Consumption")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    question = st.text_input(
        "Your question",
        placeholder="e.g., When do I consume the most electricity and why?",
    )
    if st.button("Ask WattWise AI", type="primary") and question.strip():
        history_objs = [
            ChatMessage(role=m["role"], content=m["content"])
            for m in st.session_state.chat_history
        ]
        req = ChatRequest(
            household_id=household_id,
            message=question.strip(),
            history=history_objs,
            dataset_source=dataset_source,
            tariff_per_kwh=tariff if tariff > 0 else None,
            currency=currency,
        )
        resp = answer_energy_question(req, settings=settings)
        st.session_state.chat_history.append({"role": "user", "content": question.strip()})
        st.session_state.chat_history.append({"role": "assistant", "content": resp.answer})

        st.markdown(f"**Answer (`{'Mock' if resp.is_mock_ai else 'Live'}`):**")
        st.info(resp.answer)
        if resp.warnings:
            st.warning(" | ".join(resp.warnings))
        with st.expander("Authoritative Metrics (Deterministic Python)"):
            st.json(resp.authoritative_metrics.model_dump(mode="json"))

with tab_recs:
    st.subheader("Personalized Energy-Saving Recommendations")
    max_recs = st.slider("Max recommendations", min_value=1, max_value=8, value=4)
    if st.button("Generate Recommendations"):
        req = RecommendationRequest(
            household_id=household_id,
            dataset_source=dataset_source,
            tariff_per_kwh=tariff if tariff > 0 else None,
            currency=currency,
            max_recommendations=max_recs,
        )
        resp = generate_recommendations(req, settings=settings)
        for rec in resp.recommendations:
            with st.container(border=True):
                st.markdown(f"### {rec.title} `[{rec.priority.upper()}]`")
                st.write(rec.description)
                st.caption(f"**Evidence:** {rec.supporting_evidence}")
                st.write(f"**Action:** {rec.suggested_action}")

with tab_report:
    st.subheader("Automated Monthly Energy Report")
    col1, col2 = st.columns(2)
    year = col1.number_input("Year", min_value=2006, max_value=2030, value=2026)
    month = col2.number_input("Month", min_value=1, max_value=12, value=6)
    if st.button("Generate Monthly Report"):
        req = MonthlyReportRequest(
            household_id=household_id,
            year=int(year),
            month=int(month),
            dataset_source=dataset_source,
            tariff_per_kwh=tariff if tariff > 0 else None,
            currency=currency,
            include_markdown=True,
        )
        try:
            resp = generate_monthly_report(req, settings=settings)
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Consumption", f"{resp.total_consumption_kwh} kWh")
            m2.metric("Daily Average", f"{resp.average_daily_consumption_kwh} kWh")
            if resp.estimated_electricity_cost:
                m3.metric(
                    "Estimated Cost",
                    f"{resp.estimated_electricity_cost.estimated_total_cost} {resp.estimated_electricity_cost.currency}",
                )
            st.markdown(resp.markdown_report or resp.executive_summary)
        except Exception as exc:
            st.error(f"Could not generate report for {year}-{month:02d}: {exc}")
