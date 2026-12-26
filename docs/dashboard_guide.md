# Dashboard Guide

## Launch

From the project root:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

Open the URL reported by Streamlit, typically `http://localhost:8501`.

## Global filters

The same filters apply across the dashboard sections:

| Filter | Behavior |
|---|---|
| City | Filters delivered and refund records by canonical city |
| Week | Uses the project week index beginning 3 August 2026 |
| Reporting period | Filters by normalized IST date |
| Hour band | All, night, business-day or evening |
| Experiment | All, free delivery or control |
| Reset | Restores the default filter state |

## Sections

### Executive Overview

- Delivered orders
- Net GMV
- Night-order share
- Night, day and blended contribution margin
- Net GMV trend
- Weekly delivered and refund orders
- Night-versus-day performance
- City profitability
- Night contribution waterfall
- Experiment novelty

### Unit Economics

- Hourly delivered volume
- Hourly revenue
- Hourly variable margin
- Night-versus-day contribution margin
- Night contribution waterfall

### City Performance

- Night-versus-day contribution by city
- City delivered orders
- City GMV
- City-hour demand heatmap

### Customer Analytics

- Night customer frequency
- Repeat-customer table
- Weekly night customer and repeater chart
- Night-versus-day repeat and refund behavior

### Experiment Analysis

- Weekly treatment-versus-control order behavior
- Experiment estimate table
- Relative lift and absolute treatment differences
- 95% confidence intervals where supported

### Data Quality

- Validation status
- Duplicate row removal
- Refund and cancelled counts
- UTC timestamp normalization
- Data-quality issue volume
- Relationship and audit indicators

## Analytical conventions

- Night: 00:00 through 03:59:59 IST
- Net GMV: delivered GMV minus absolute refund GMV
- On-time: delivered minutes less than or equal to promised minutes
- Night repeat: at least two night orders by a customer
- Contribution: 22% of `(GMV - discount) + delivery_fee - packaging - rider cost`, plus allocated night store cost where applicable

## Hover information

Plotly charts provide exact source-derived values, axis units and relevant labels. For example:

- GMV charts use INR
- Volume charts use thousands separators
- Margin charts use INR per order
- Refund charts use GMV or transaction counts as applicable

## Filtered contribution caution

The dashboard may calculate filtered night-store cost by selected city and eligible dates. This can differ from the canonical 12-answer result:

- 16 night-enabled stores
- 57 eligible launch nights
- INR 2,300 per store-night
- INR 2,097,600 total canonical allocated cost

Canonical report values are the authority for project-wide submissions.
