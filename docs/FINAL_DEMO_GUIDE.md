# Final Demo Guide

## 1. Start the application

From the project root:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run dashboard/app.py
```

Open `http://localhost:8501`.

## 2. Executive Overview

Use this section to explain:

- 319,394 cleaned delivered orders
- Net GMV by city
- 16.890329% night order share
- Night contribution margin of -INR 22.230519
- Day contribution margin of INR 97.186891

Point out that night margins remain negative after the allocated store-night cost.

## 3. Unit Economics

Walk through:

- Hourly delivered volume
- Hourly revenue
- Hourly variable margin
- Night and day economics
- Night contribution waterfall

## 4. City Performance

Highlight:

- Bengaluru net GMV: INR 32,366,589.84
- Mumbai net GMV: INR 29,372,372.42
- Gurugram net GMV: INR 17,152,475.89
- Hyderabad net GMV: INR 16,942,759.58
- Hyderabad night margin: -INR 53.180767

Explain that net GMV and contribution are related but not interchangeable.

## 5. Customer Analytics

Present:

- 85.805085% night repeat rate
- Night repeat and refund behavior
- Weekly customer and repeater trends

## 6. Experiment Analysis

Present:

- 21,098 free-delivery customers
- 20,902 control customers
- 0.752394 versus 0.655009 orders per assigned user
- 14.867657% relative lift
- 9.941022% to 19.771488% bootstrap lift CI

Do not claim significant conversion or AOV uplift:

- Conversion p-value: 0.3772794577
- AOV p-value: 0.856272368

## 7. Data Quality

Show:

- 1,133 duplicate extra rows removed
- 10,086 linked refund transactions
- Zero missing customer, store or rider relationships
- 102,224 UTC timestamp rows
- 319,394 cleaned delivered orders

## 8. Business conclusion

Conclude with:

1. Night demand is meaningful and repeat behavior is strong.
2. Night economics remain negative at current allocated costs.
3. Free delivery increased orders per assigned user.
4. Conversion and AOV did not show significant effects.
5. Expansion should be city- and store-gated rather than universal.
