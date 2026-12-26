# Zippto Night Owl

**A data analytics and executive BI case study for midnight delivery operations**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-29%20passing-success)

## Overview

Zippto Night Owl evaluates whether overnight delivery is commercially viable, operationally effective and suitable for controlled expansion. The project combines data cleaning, SQL and Python analysis, experiment evaluation and an interactive Streamlit dashboard.

The analysis covers 340,249 raw order records across 16 reporting weeks, 319,394 cleaned delivered orders and a randomized free-delivery experiment with 42,000 assigned customers.

> **Night definition:** 00:00:00 through 03:59:59 IST, equivalent to order hours 0–3.

## Business problem

Night delivery introduces demand outside normal operating hours but creates significant fixed and variable costs:

- Night-enabled store operations
- Rider cost by order hour
- Packaging cost
- Potential refund exposure
- Lower average basket value
- Reduced or uncertain incremental conversion

The central decision is whether to scale night delivery, redesign it or limit expansion to viable city and store cohorts.

## Project objectives

1. Establish a reproducible, validated analytics dataset.
2. Answer the 12 business questions in [questions.md](questions.md).
3. Quantify night-versus-day contribution and city economics.
4. Evaluate customer behavior and repeat purchasing.
5. Measure the randomized free-delivery experiment without overstating causality.
6. Present verified findings through a six-section executive dashboard.

## Dataset

| Source | Purpose |
|---|---|
| `orders.csv` | 340,249 order, cancellation, delivery and refund records |
| `customers.csv` | 42,000 customer dimensions |
| `stores.csv` | 28 stores and night-enabled status |
| `riders.csv` | Rider dimensions |
| `experiment_assignment.csv` | Free-delivery or control assignment |
| `cost_rider_by_hour.csv` | Rider cost by hour |
| `cost_sheet.json` | Gross margin, packaging and store-night cost assumptions |

The canonical immutable sources are stored in [data/raw/](data/raw/). Processed analytics tables are stored in [data/processed/](data/processed/).

## Verified findings

| Measure | Verified result |
|---|---:|
| Cleaned delivered orders | 319,394 |
| Night order share since launch | 16.890329% |
| Night average order value | INR 475.099927 |
| Day average order value | INR 575.356739 |
| Night on-time percentage | 80.297649% |
| Day on-time percentage | 66.569056% |
| Night contribution margin | -INR 22.230519 per night order |
| Day contribution margin | INR 97.186891 per day order |
| Night repeat rate | 85.805085% |
| Night refund rate | 3.717257% |
| Day refund rate | 1.661386% |
| Worst night-margin city | Hyderabad |
| Hyderabad night margin | -INR 53.180767 per night order |

### Net GMV by city since launch

| City | Net GMV |
|---|---:|
| Bengaluru | INR 32,366,589.84 |
| Mumbai | INR 29,372,372.42 |
| Gurugram | INR 17,152,475.89 |
| Hyderabad | INR 16,942,759.58 |

## Experiment result

The randomized experiment assigned 21,098 customers to free delivery and 20,902 to control.

| Metric | Free delivery | Control | Result |
|---|---:|---:|---|
| Orders per assigned user | 0.752394 | 0.655009 | 14.867657% lift |
| Night conversion | 21.528107% | 21.175007% | 1.667531% relative lift, p=0.377279 |
| Night AOV per converter | INR 473.875888 | INR 474.431427 | No significant difference |
| Contribution margin per assigned user | -INR 71.387883 | -INR 59.740875 | Allocated-cost result |

The absolute orders-per-user difference is 0.097385 orders. Its bootstrap 95% confidence interval is 9.94% to 19.77% relative lift.

**Interpretation:** the experiment supports higher night ordering frequency under the randomized assignment. It does not establish statistically significant conversion or AOV impact, and contribution margin remains negative after allocated store-night cost.

## Business recommendation

Do not scale free night delivery uniformly at current economics. A controlled city- and store-gated pilot is preferable to broad expansion.

Recommended actions:

1. Retain or expand night service only where store-level contribution is positive.
2. Investigate Hyderabad and Gurugram night-margin constraints.
3. Test capped subsidies or minimum-order thresholds instead of universal free delivery.
4. Monitor refund rate and repeat behavior alongside order volume.
5. Re-run the experiment with store-night profit and sustained lift as predefined outcomes.

## Dashboard

The Streamlit dashboard provides:

- Executive KPI cards and GMV trends
- Night-versus-day contribution comparison
- Hourly revenue and margin views
- City profitability and demand heatmaps
- Repeat-customer and refund analysis
- Experiment treatment-versus-control results
- Data-quality and validation status

Navigation:

1. Executive Overview
2. Unit Economics
3. City Performance
4. Customer Analytics
5. Experiment Analysis
6. Data Quality

### Dashboard screenshots

> **Screenshot placeholders**
>
> - Executive Overview: add `docs/images/executive-overview.png` after capturing the live dashboard.
> - Experiment Analysis: add `docs/images/experiment-analysis.png` after capturing the live dashboard.
>
> Screenshot files are not currently included.

## Architecture

```mermaid
flowchart LR
    A[Raw datasets] --> B[Cleaning and canonicalization]
    B --> C[Validation and audit]
    C --> D[Processed datasets]
    D --> E[SQL analysis]
    D --> F[Python analytics]
    D --> G[Experiment evaluation]
    E --> H[Verified 12-answer reports]
    F --> H
    G --> I[Experiment reports]
    H --> J[Streamlit dashboard]
    I --> J
    J --> K[Business recommendations]
```

Detailed architecture: [docs/architecture.md](docs/architecture.md)

## Technology stack

- Python
- Pandas and NumPy
- SQLite
- SciPy
- Streamlit
- Plotly
- Pytest and Ruff

## Installation

```powershell
python -m venv .venv
& ".\.venv\Scripts\Activate.ps1"
python -m pip install -r requirements.txt
```

## Run the project

### Rebuild processed data

```powershell
& ".\.venv\Scripts\python.exe" scripts\run_cleaning.py
```

### Run the 12-answer reconciliation

```powershell
& ".\.venv\Scripts\python.exe" src\analysis.py
```

### Run experiment analysis

```powershell
& ".\.venv\Scripts\python.exe" src\experiment.py
```

### Run the dashboard

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

Open `http://localhost:8501`.

### Run tests

```powershell
& ".\.venv\Scripts\python.exe" -m pytest -q
```

## Project structure

```text
Zippto-Night-Owl/
├── dashboard/
├── data/
│   ├── raw/
│   ├── intermediate/
│   └── processed/
├── docs/
├── reports/
├── scripts/
├── sql/
├── src/
├── tests/
├── questions.md
├── requirements.txt
└── README.md
```

## Documentation

- [Data dictionary](docs/data_dictionary.md)
- [General methodology](docs/methodology.md)
- [Experiment methodology](docs/experiment_methodology.md)
- [Dashboard guide](docs/dashboard_guide.md)
- [Architecture](docs/architecture.md)
- [12 business answers](reports/12_business_answers.md)
- [Experiment analysis](reports/experiment_analysis.md)
- [CFO decision memo](reports/cfo_memo.md)
- [Final case study](reports/final_case_study.md)
- [Final audit](reports/final_submission_audit.md)

## Limitations and assumptions

- Store-night cost is an allocated project cost, not a store-level profitability statement.
- Night is restricted to hours 0–3.
- Refund, cancelled and test-order rules follow the project cleaning policy.
- The experiment is evaluated using available assigned-customer, order and cost records.
- Conversion and AOV results are not statistically significant.
- Weekly experiment comparisons are exploratory.

## Future improvements

- Store-night cohort profitability
- Refund and rider-utilization forecasting
- Incremental lift measurement with longer observation windows
- Confidence intervals for every business KPI
- Automated report generation
- GitHub Actions validation and test automation

