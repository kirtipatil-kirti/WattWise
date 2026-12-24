# WattWise – Generative AI Module (Member 3)

## Overview

This module implements **Member 3's Generative AI Development** responsibilities for **WattWise – AI-Powered Energy Consumption Intelligence**:

- **Deterministic Energy Data Summary Engine** (`data_summary.py`) grounded in Member 5's ETL datasets (`hourly_consumption.csv`, `daily_consumption.csv`, `synthetic_indian_households.csv`).
- **Google Gemini SDK Integration** (`llm_client.py`) using `google-genai` (`gemini-flash-lite-latest` free-tier model) with configurable timeouts, bounded retries, structured JSON responses, and a deterministic **mock mode** for zero-cost local development and testing.
- **AI Energy Assistant Chatbot** (`chatbot.py`) with bounded conversation history and optional ML forecast/anomaly context.
- **Personalized Energy-Saving Recommendations** (`recommendations.py`) backed by explicit consumption evidence.
- **Automated Monthly Energy Report Generator** (`report_generator.py`) returning structured JSON for React/Recharts and optional Markdown export.
- **Hallucination Prevention & Safeguards** (`validators.py`) separating deterministic Python metrics from LLM narratives, validating unit-bearing numbers, and blocking prompt-injection attempts.
- **FastAPI `APIRouter`** (`routes.py`) and standalone local test app (`main.py`).

## Architecture & Workflow

```text
Member 5 CSVs / Backend DataFrame ──▶ data_summary.py (Deterministic Pandas Metrics)
                                               │
Member 4 ML Context (Optional) ────────────────┼──▶ prompts.py (Compact JSON Context)
                                               │            │
                                               ▼            ▼
                                      llm_client.py (OpenAI SDK or Mock Mode)
                                               │
                                               ▼
                                      validators.py (Number & Injection Checks)
                                               │  (Fallback if invalid/unavailable)
                                               ▼
                                      routes.py (/ai/chat, /recommendations, /monthly-report, /health)
```

## Folder Structure

```text
genai/
├── __init__.py
├── config.py
├── schemas.py
├── data_summary.py
├── llm_client.py
├── prompts.py
├── validators.py
├── chatbot.py
├── recommendations.py
├── report_generator.py
├── routes.py
├── main.py
├── requirements.txt
├── .env.example
├── README.md
├── TEAM_INTEGRATION.md
└── tests/
    ├── __init__.py
    ├── test_data_summary.py
    ├── test_safeguards_and_llm.py
    └── test_api_endpoints.py
```

## Setup & Installation (Windows PowerShell)

```powershell
# From the project root (WattWise_ETL_Project)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r genai\requirements.txt
```

### Environment Variables

Copy `genai\.env.example` to `genai\.env` and configure:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-flash-lite-latest
GEMINI_TIMEOUT_SECONDS=30
GEMINI_MAX_RETRIES=2
GEMINI_TEMPERATURE=0.2
AI_MOCK_MODE=true
```

> **Security:** Never commit `.env` or real API keys to Git. If `GEMINI_API_KEY` is blank or `AI_MOCK_MODE=true`, the module automatically runs in deterministic **mock mode** (`is_mock_ai: true`).

## Dataset Requirements

The module reads Member 5's datasets from `../WattWise_Member5_ETL/data/` by default (configurable via `WATTWISE_DATA_DIR`):

- `data/raw/synthetic_indian_households.csv`: `timestamp, household_id, consumption_kwh, anomaly_label` (`IN_HOME_001` .. `IN_HOME_020`, hourly kWh).
- `data/processed/hourly_consumption.csv`: `household_id, timestamp, consumption_kwh` (`UCI_HOUSEHOLD_1`, hourly kWh).
- `data/processed/daily_consumption.csv`: `household_id, timestamp, consumption_kwh` (`UCI_HOUSEHOLD_1`, daily kWh).

## Running Locally

### FastAPI + Swagger UI
```powershell
python -m uvicorn genai.main:app --reload --port 8001
```

- **Swagger UI:** `http://127.0.0.1:8001/docs`
- **Health Check:** `GET http://127.0.0.1:8001/ai/health`

### Optional Streamlit Demo UI
```powershell
python -m streamlit run genai/streamlit_app.py
```

## API Endpoints & Example Payloads

### 1. `GET /ai/health`
Returns service status, active mode (`live` or `mock`), model name, and dataset availability (no secrets).

### 2. `POST /ai/chat`
```json
{
  "household_id": "IN_HOME_001",
  "message": "When do I consume the most electricity?",
  "history": [],
  "dataset_source": "auto",
  "tariff_per_kwh": 7.5,
  "currency": "INR"
}
```

### 3. `POST /ai/recommendations`
```json
{
  "household_id": "IN_HOME_001",
  "dataset_source": "auto",
  "tariff_per_kwh": 7.5,
  "currency": "INR",
  "household_profile": {"occupants": 4, "location": "Pune"},
  "max_recommendations": 4
}
```

### 4. `POST /ai/monthly-report`
```json
{
  "household_id": "IN_HOME_001",
  "year": 2026,
  "month": 6,
  "dataset_source": "auto",
  "tariff_per_kwh": 7.5,
  "currency": "INR",
  "include_markdown": true
}
```

## Running Tests

```powershell
python -m pytest genai/tests -v
```

All tests mock external Google Gemini calls so they run offline with zero API cost.

## Known Limitations & Security Considerations

- **No Appliance Sub-Metering in Summary Schema:** `synthetic_indian_households.csv` and `hourly_consumption.csv` only contain total `consumption_kwh`, so appliance-level causes are never claimed by the AI.
- **Validation Scope:** `validators.py` validates unit-bearing numerical claims (`kWh`, `%`, currency) against `authoritative_metrics` and `ml_context`.
- **Production Auth:** `genai/main.py` is for local testing only. In production, Member 1 must enforce JWT authentication and household-level ownership checks before calling `genai.routes.router`.
