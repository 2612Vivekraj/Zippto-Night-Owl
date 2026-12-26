# Project Architecture

This document describes the implemented end-to-end workflow for the Zippto Night Owl project.

## Workflow

```mermaid
flowchart TD
    R[Raw datasets<br/>data/raw] --> I[Ingestion]
    I --> V[Schema, relationship and range validation]
    V --> C[Cleaning]
    C --> P[Processed datasets<br/>data/processed]
    P --> SQL[SQLite SQL analysis]
    P --> PY[Python business analytics]
    P --> EXP[Experiment evaluation]
    SQL --> ANSWERS[12 verified answers]
    PY --> ANSWERS
    EXP --> EXPREPORT[Experiment report]
    ANSWERS --> DASH[Streamlit dashboard]
    EXPREPORT --> DASH
    P --> QUALITY[Data-quality report]
    QUALITY --> DASH
    DASH --> REC[Business recommendations]
```

## Raw datasets

[data/raw/](../data/raw/) contains immutable source copies:

- `orders.csv`
- `customers.csv`
- `stores.csv`
- `riders.csv`
- `experiment_assignment.csv`
- `cost_rider_by_hour.csv`
- `cost_sheet.json`

The cleaning pipeline records source hashes and does not rewrite these files.

## Data cleaning

[src/cleaning.py](../src/cleaning.py) and [scripts/run_cleaning.py](../scripts/run_cleaning.py):

- Canonicalize known city variants.
- Convert UTC `Z` timestamps to IST.
- Preserve timezone-naive app timestamps as IST.
- Remove exact full-row duplicate extra occurrences.
- Preserve repeated but conflicting order IDs for audit.
- Exclude test orders from business facts.
- Partition delivered, refunded and cancelled records.
- Link refund suffixes to base delivered order IDs.
- Create the transformation audit.

## Validation

[src/validation.py](../src/validation.py) validates:

- Raw and cleaned row reconciliation
- Status partition totals
- Duplicate handling
- Refund linkage
- Customer, store and rider relationships
- Numeric amount validity
- Delivered-duration validity

Validation findings are exported to:

- [data/processed/manifest.json](../data/processed/manifest.json)
- [reports/cleaning_validation_report.md](../reports/cleaning_validation_report.md)
- [reports/cleaning_validation_summary.csv](../reports/cleaning_validation_summary.csv)
- [reports/data_quality_report.md](../reports/data_quality_report.md)

## Processed datasets

[data/processed/](../data/processed/) contains reproducible analytics-ready files:

- `delivered_orders.csv`
- `refund_transactions.csv`
- `cancelled_orders.csv`
- `cleaned_orders.csv`
- `test_orders.csv`
- `customers.csv`
- `stores.csv`
- `riders.csv`
- `experiment_assignment.csv`
- `cost_rider_by_hour.csv`
- `transformation_audit.csv`
- `manifest.json`

## SQL analysis

[sql/02_business_questions.sql](../sql/02_business_questions.sql) implements the 12 business questions. [sql/01_data_quality.sql](../sql/01_data_quality.sql) implements duplicate, refund and relationship checks.

SQL is loaded into an in-memory SQLite database by [src/analysis.py](../src/analysis.py) for independent reconciliation.

## Python analytics

[src/analysis.py](../src/analysis.py) independently calculates the 12 answers and compares them with SQL outputs.

Shared economics and reporting-horizon logic are in [src/economics.py](../src/economics.py).

## Experiment evaluation

[src/experiment.py](../src/experiment.py) evaluates the randomized delivery-fee waiver using assigned customers as the unit of analysis.

Outputs:

- [reports/experiment_results.csv](../reports/experiment_results.csv)
- [reports/experiment_analysis.md](../reports/experiment_analysis.md)

## Streamlit dashboard

[dashboard/app.py](../dashboard/app.py) renders the interface. [dashboard/data_loader.py](../dashboard/data_loader.py) loads processed data and applies global filters. [dashboard/components.py](../dashboard/components.py) creates Plotly visualizations.

The dashboard has six sections:

1. Executive Overview
2. Unit Economics
3. City Performance
4. Customer Analytics
5. Experiment Analysis
6. Data Quality

## Business recommendations

The final recommendations combine:

- Night-versus-day economics
- City contribution
- Repeat behavior
- Refund and on-time performance
- Experiment estimates and uncertainty

Source: [reports/cfo_memo.md](../reports/cfo_memo.md) and [reports/final_case_study.md](../reports/final_case_study.md).

## Reproducible execution

```powershell
& ".\.venv\Scripts\python.exe scripts\run_cleaning.py"
& ".\.venv\Scripts\python.exe src\analysis.py"
& ".\.venv\Scripts\python.exe src\experiment.py"
& ".\.venv\Scripts\python.exe -m pytest -q"
& ".\.venv\Scripts\python.exe -m streamlit run dashboard/app.py"
```
