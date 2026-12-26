# 12 Business Answers

Validated using independent Python calculations and the executable SQL in `sql/02_business_questions.sql`. Night means 00:00 through 03:59:59 IST (hours 0-3). Since launch means 2026-09-28 00:00:00 IST.

| Metric | Result | Unit | SQL reference |
|---|---:|---|---|
| Cleaned delivered orders | 319394 | orders | `sql/02_business_questions.sql#Q1` |
| Net GMV - Bengaluru | 32366589.84 | INR | `sql/02_business_questions.sql#Q2` |
| Net GMV - Mumbai | 29372372.42 | INR | `sql/02_business_questions.sql#Q2` |
| Net GMV - Gurugram | 17152475.89 | INR | `sql/02_business_questions.sql#Q2` |
| Net GMV - Hyderabad | 16942759.58 | INR | `sql/02_business_questions.sql#Q2` |
| Night order share since launch | 16.890329 | percent | `sql/02_business_questions.sql#Q3` |
| Night average order value | 475.099927 | INR | `sql/02_business_questions.sql#Q4` |
| Day average order value | 575.356739 | INR | `sql/02_business_questions.sql#Q4` |
| Night on-time percentage | 80.297649 | percent | `sql/02_business_questions.sql#Q5` |
| Day on-time percentage | 66.569056 | percent | `sql/02_business_questions.sql#Q5` |
| Night contribution margin per order | -22.230519 | INR per order | `sql/02_business_questions.sql#Q6` |
| Day contribution margin per order | 97.186891 | INR per order | `sql/02_business_questions.sql#Q6` |
| Worst night contribution margin city | Hyderabad | city | `sql/02_business_questions.sql#Q7` |
| Worst night contribution margin per order | -53.180767 | INR per night order | `sql/02_business_questions.sql#Q7` |
| Night repeat rate | 85.805085 | percent | `sql/02_business_questions.sql#Q8` |
| Night refund rate | 3.717257 | percent | `sql/02_business_questions.sql#Q9` |
| Day refund rate | 1.661386 | percent | `sql/02_business_questions.sql#Q9` |
| Duplicate order rows removed | 1133 | rows | `sql/02_business_questions.sql#Q10` |
| Raw UTC timestamp rows | 102224 | rows | `sql/02_business_questions.sql#Q11` |
| Free-delivery night orders per assigned user | 0.752394 | orders per assigned user | `sql/02_business_questions.sql#Q12` |
| Control night orders per assigned user | 0.655009 | orders per assigned user | `sql/02_business_questions.sql#Q12` |
| Free-delivery versus control lift | 14.867657 | percent | `sql/02_business_questions.sql#Q12` |

## Validation

- Every answer was reconciled against a separate Python calculation.
- Refund GMV is treated as negative GMV.
- Refund transactions are not included in delivered-order counts or AOV denominators.
- Night store cost includes 16 night-enabled stores over 57 eligible launch nights at INR 2,300.00 per store-night.
- Total allocated night store cost is INR 2,097,600.00; it is divided across 29565 night delivered orders.

