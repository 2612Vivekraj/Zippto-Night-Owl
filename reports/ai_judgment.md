# AI Judgment and Verification Record

## Where AI assisted

AI assisted with:

- Profiling and cleaning the source datasets.
- Proposing the data model and modular Python architecture.
- Drafting source-specific SQL for the 12 business questions.
- Writing independent Python validation and experiment calculations.
- Building the Streamlit and Plotly dashboard.
- Drafting executive and governance reports.

## How AI-generated SQL and analysis were verified

1. Raw source files were copied under `data/raw/` without rewriting the original files.
2. The cleaning pipeline produced processed fact and audit files.
3. SQL outputs were compared with independent Python calculations for all 12 business answers.
4. Experiment sample sizes and order totals were independently reconciled:
   - 42,000 assigned users
   - 29,565 delivered night orders since launch
   - 15,874 free-delivery and 13,691 control night orders
5. Repeated analysis runs used the same inputs and produced deterministic report outputs.
6. Dashboard tests covered processed-data loading, city, week, hour-band, experiment-group filters, and every chart factory.
7. Final reports cite verified project outputs and do not use values outside validated cleaned data or approved reports.

## One actual AI mistake and correction

An implementation run in the experiment analysis compared timezone-naive signup dates with a timezone-aware launch timestamp. This caused a runtime `TypeError` in the signup balance check.

**Correction:** The signup date was made timezone-naive and the launch boundary was compared using a timezone-naive normalized calendar date. This allowed the randomization balance calculation to run consistently while preserving the timezone-aware IST handling for order timestamps.

## Judgment limitations

- AI can draft calculations and code, but it does not establish that source definitions or accounting choices are correct.
- The final interpretation is constrained by the definitions in `questions.md`, the delivered/refund cleaning rules, and the observed cost inputs.
- Statistical significance does not prove operational or financial value.
- Fixed-cost allocation, refund treatment, and launch-calendar boundaries should receive CFO/finance review before external decision use.
