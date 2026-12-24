# WattWise – Team Integration & Handover Guide (Member 3 → Members 1, 2, 4, 5)

## 1. For Member 1 (Backend, Cloud & DevOps)

- **Mounting Routes:** Import and include `genai.routes.router` in your main FastAPI application:
  ```python
  from genai.routes import router as ai_router
  app.include_router(ai_router, dependencies=[Depends(verify_jwt_user)])
  ```
- **Authentication & Authorization (Critical):**
  - The `genai` module intentionally does **not** duplicate JWT auth.
  - Enforce JWT authentication and verify that the authenticated user owns `payload.household_id` before forwarding requests to `/ai/*`.
- **Production Data Source:**
  - In production, retrieve the household's validated consumption records from MongoDB Atlas as a Pandas `DataFrame` (`timestamp, household_id, consumption_kwh`) and pass it to `compute_energy_summary(...)`, rather than trusting client-supplied statistics.
- **Environment & Docker:**
  - Inject `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-flash-lite-latest`, and `AI_MOCK_MODE=false` via AWS EC2/ECS environment variables or Secrets Manager. Never bake `.env` into Docker images.

## 2. For Member 2 (Frontend – React + Vite + Tailwind + Recharts)

- **Chatbot UI (`POST /ai/chat`):**
  - Display `answer` as the assistant's message.
  - Use `authoritative_metrics` to render verified KPI cards alongside the chat.
  - Show a subtle badge when `is_mock_ai` is `true` or `authoritative_metrics.data_quality.is_synthetic` is `true`.
- **Recommendations UI (`POST /ai/recommendations`):**
  - Render `recommendations[]` cards using `title`, `priority` (`high`/`medium`/`low` badge), `description`, `supporting_evidence`, and `suggested_action`.
- **Monthly Report UI (`POST /ai/monthly-report`):**
  - Use `total_consumption_kwh`, `average_daily_consumption_kwh`, `peak_usage_periods` (bar chart), `previous_month_comparison` (delta card), `abnormal_usage_events` (table), `future_consumption_forecast` (line chart), `estimated_electricity_cost`, `data_limitations`, and `markdown_report` (download/export button).

## 3. For Member 4 (Machine Learning)

Pass your model outputs into `ml_context` (`genai.schemas.MLContext`) without changing any GenAI code:

- **Forecasting (`ml_context.forecast`):**
  - `model_name` (e.g. `"RandomForestRegressor"`), `unit` (`"kWh"`), `horizon_days`, `confidence_level`, and `points: [{date, predicted_kwh, lower_bound_kwh, upper_bound_kwh}]`.
- **Anomaly Detection (`ml_context.anomalies`):**
  - `model_name` (e.g. `"IsolationForest"`), `total_anomalies`, and `events: [{timestamp, consumption_kwh, anomaly_score, severity, reason}]`.
- **Clustering (`ml_context.cluster`):**
  - `cluster_id`, `cluster_label`, `description`.
- Set `is_mock_ml: false` for real model predictions.

## 4. For Member 5 (Data Engineering & ETL)

- **Completed & Reused:** `hourly_consumption.csv`, `daily_consumption.csv`, and `synthetic_indian_households.csv` integrate cleanly via the shared `(timestamp, household_id, consumption_kwh)` schema.
- **Optional Future Enhancement:** If appliance-level sub-metering columns (`sub_metering_1..3` from UCI) or household metadata (tariff slab, city, occupancy) are persisted per household in a separate table/CSV, Member 3 can surface appliance-specific insights without guessing.
