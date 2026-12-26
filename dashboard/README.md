# Zippto Night Owl Dashboard

## Purpose

The dashboard provides an executive view of delivered orders, GMV, night/day performance, city profitability, hourly economics, repeat behavior, delivery performance, refunds, experiment results, and data quality.

All figures are calculated from validated files in `data/processed/`, experiment and answer reports, and the source cost files. Raw files are never modified.

## Run

From the project root:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

If dependencies are not installed:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

Open the URL printed by Streamlit, typically `http://localhost:8501`.

## Filters

- **City:** filters delivered and refund records by the cleaned canonical city.
- **Date range:** clips to launch and validated reporting horizon, and recalculates eligible night-store dates.
- **Week:** week index measured from 3 August 2026; the dashboard uses the cleaned IST timestamps.
- **Hour band:** `Night (00-before 04)`, `Business day (05-17)`, `Evening (18-23)`, or `All`.
- **Experiment group:** `free_delivery`, `control`, or `All`.

## Cost and metric conventions

- Night: 00:00 through 03:59:59 IST (hours 0–3).
- Launch: 28 September 2026, 00:00 IST.
- Net GMV: delivered GMV minus absolute refund GMV.
- On-time: delivered minutes less than or equal to promised minutes.
- Night repeat rate: customers with at least two night orders divided by customers with at least one night order.
- Contribution margin: 22% of `(GMV - discount) + delivery fee - packaging - rider cost`, with night store cost allocated to night orders.

## Drill-down

Use sidebar filters and Plotly hover data to inspect city, week, hour, and experiment cohorts. Chart tooltips show exact source-derived values. Tables beside charts provide supporting detail.
