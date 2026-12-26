# ZIPTTO Night Owl Final Repository Audit

**Audit date:** 26 December 2026

## Repository status

The project is suitable for academic and industry-level review, with repository publication items remaining where noted below.

No original dataset was modified or deleted. No source repository was pushed or uploaded.

## Audit findings

### Structural

- Raw sources are under `data/raw/`.
- Processed outputs are under `data/processed/`.
- SQL is under `sql/`.
- Python analytics and cleaning are under `src/`.
- The dashboard is under `dashboard/`.
- Reports are under `reports/`.
- Documentation is under `docs/`.
- Tests are under `tests/`.
- A notebooks placeholder is under `notebooks/`.

### Data and calculations

- Raw rows: 340,249
- Delivered orders: 319,394
- Refund transactions: 10,086
- Cancelled orders: 8,725
- Exact duplicate extra rows removed: 1,133
- Night definition: 00:00 through 03:59:59 IST
- Night and day contribution values reconcile with the verified 12-answer outputs.
- All 12 SQL questions are present.

### Functional defect repaired

The dashboard refund merge could expand refund rows when a delivered `order_id` was repeated. It now deduplicates the order-to-experiment join key, preserving the processed refund fact cardinality of 10,086 rows.

No dashboard calculation or visualization business definition was changed.

## Testing

| Check | Result |
|---|---|
| Complete pytest suite | 29 passed |
| Repository readiness tests | 6 passed |
| Dashboard AppTest startup | Passed |
| Night-boundary tests | Passed |
| KPI reconciliation tests | Passed |
| Experiment assignment tests | Passed |
| SQL availability tests | Passed |
| Python compilation | Passed |
| Documentation links | 71 local links checked, 0 broken |
| Ruff lint | 112 style findings remain; no runtime test failure |

## Files created

- `notebooks/README.md`
- `docs/PROJECT_DOCUMENTATION.md`
- `docs/FINAL_DEMO_GUIDE.md`
- `docs/SUBMISSION_CHECKLIST.md`
- `tests/test_repository_readiness.py`
- `reports/final_repository_audit.md`

## Files updated

- `README.md`
- `requirements.txt`
- `.gitignore`
- `dashboard/data_loader.py`

## Intentionally unchanged

- Raw datasets
- Processed analytical results
- Dashboard visual design
- Existing chart calculations
- SQL 12-question logic
- Existing reports and analytical source modules

## Missing inputs

- Dashboard screenshots
- Author or project-owner name
- Repository URL
- License choice and copyright owner

## GitHub readiness

**READY FOR CONTENT REVIEW WITH FOUR MANUAL PRESENTATION ITEMS**

The repository has verified findings, professional documentation, a complete test suite, reproducible setup instructions, secret and environment ignore rules, and no credential or token evidence.

It still needs owner identity, repository URL, screenshots and an explicit license decision before public publication.

## Run commands

```powershell
python -m venv .venv
& ".\.venv\Scripts\Activate.ps1"
python -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" scripts\run_cleaning.py
& ".\.venv\Scripts\python.exe" src\analysis.py
& ".\.venv\Scripts\python.exe" src\experiment.py
& ".\.venv\Scripts\python.exe" -m pytest -q
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

Open `http://localhost:8501`.

No GitHub push or deployment was performed.
