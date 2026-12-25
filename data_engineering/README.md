# WattWise – Member 5 Data Engineering & ETL

This module implements the Member 5 work: dataset ingestion, validation, Pandas cleaning,
hourly/daily aggregation, synthetic Indian household data generation, data-quality scoring,
and a local PySpark processing demonstration.

## 1. Setup in VS Code (Windows PowerShell)

Install Python 3.11 and Java 17. Open this folder in VS Code and open Terminal.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. Get the UCI dataset

Download the ZIP from:
https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption

Extract `household_power_consumption.txt` and place it in `data/raw/`.

## 3. Run the real-data ETL pipeline

```powershell
python -m src.etl_pipeline --input data/raw/household_power_consumption.txt
```

The pipeline writes:
- `data/processed/cleaned_readings.csv`
- `data/processed/hourly_consumption.csv`
- `data/processed/daily_consumption.csv`
- `reports/data_quality_report.json`

The UCI file is semicolon-separated and uses `?` for missing readings.
Global_active_power is measured in kW; this pipeline converts each one-minute
reading to kWh by dividing by 60 before aggregation.

## 4. Generate synthetic Indian household data

```powershell
python -m src.generate_indian_data
```

This creates `data/raw/synthetic_indian_households.csv` with hourly readings and
an `anomaly_label` column. Run the ETL pipeline on it:

```powershell
python -m src.etl_pipeline --input data/raw/synthetic_indian_households.csv
```

## 5. Run the PySpark demonstration

Run after the ETL pipeline has generated `cleaned_readings.csv`:

```powershell
python -m src.pyspark_demo
```

The first Spark run can take a little time. Spark output is written to
`data/processed/pyspark_hourly/` as a directory containing CSV part files.

## 6. Test CSV validation

```powershell
python -m src.upload_validator data/raw/synthetic_indian_households.csv
```

Expected WattWise upload schema:
`timestamp, household_id, consumption_kwh`

## 7. Integration contract for the team

- Backend: call `validate_uploaded_csv()` before accepting a CSV upload.
- Backend: run the ETL pipeline on an uploaded file and persist the cleaned records.
- ML member: use `hourly_consumption.csv` or `daily_consumption.csv` as model input.
- Frontend: display quality score and validation errors from `data_quality_report.json`.

## Notes

- The pipeline uses a simple, documented interpolation policy (up to three consecutive
  missing readings per household, then zero fallback). Discuss this with your guide
  and document it in the report.
- The UCI source contains a single household; use synthetic Indian data for multi-home
  demonstrations.
- The `anomaly_label` in the synthetic dataset is for controlled demonstration.
- This is a local development module, not a production upload service. Add file-size
  limits, authentication, malware scanning, storage controls and robust logging before
  exposing uploads publicly.
