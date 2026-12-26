# CFO Decision Memo: Night Delivery

**To:** Chief Financial Officer  
**Subject:** Night delivery economics and free-delivery experiment  
**Decision requested:** Adopt a city- and store-gated night-delivery strategy rather than a broad, unconditional expansion.

## Recommendation

Do not scale free night delivery uniformly at current economics. The verified data show strong demand response, but the night operation remains unprofitable on an allocated contribution basis. Approve a controlled expansion only in viable city/store cohorts, with explicit store-night cost limits and a refreshed experiment.

## Three strongest quantitative facts

1. **The operation is loss-making at night, but profitable in the day.** Night contribution margin is **-INR 22.23 per delivered order**, versus **INR 97.19 per delivered order** in the day.
2. **Free delivery increased repeated night ordering.** Free delivery produced **0.752394 night orders per assigned user** versus **0.655009** for control, a **14.87% lift** with a 95% bootstrap CI of **9.94% to 19.77%**.
3. **Customers are highly repeat-prone at night, but conversion was not statistically distinctive.** The night repeat rate is **85.81%**, while the 1.67% conversion lift was not statistically significant: absolute difference **0.35 percentage points**, 95% CI **-0.43 to 1.14 percentage points**, p=0.3773.

## Night versus day economics

Night orders had lower average order value than day orders: **INR 475.10 versus INR 575.36**. Night on-time performance was higher: **80.30% versus 66.57%**, but this service advantage does not offset the night store cost in the observed allocated contribution calculation.

Night GMV/refund rate was also higher: after excluding 04:00, night refunds were **3.717257% of delivered GMV**, versus **1.661386% for day orders**.

## City-wise differences

Net GMV since launch ranks:

| City | Net GMV |
|---|---:|
| Bengaluru | INR 32.37 million |
| Mumbai | INR 29.37 million |
| Gurugram | INR 17.15 million |
| Hyderabad | INR 16.94 million |

Hyderabad is the weakest night city on the available profitability view, with a night contribution margin of **-INR 53.18 per night order**. City-level store and customer economics should determine where night delivery is retained.

## Free-delivery experiment

The experiment included **21,098 free-delivery users** and **20,902 control users**. City balance passed its chi-square check (p=0.4925). Free delivery significantly increased night orders per assigned user and ordering frequency among converters, but did not show a significant change in:

- Night conversion (p=0.3773)
- Night AOV (p=0.8563)

Free delivery also had a more negative estimated contribution margin per assigned user than control: **-INR 71.39 versus -INR 59.74**. This result reflects the 57-night, 16-store allocated night store cost and should not be interpreted as fully attributable customer profit.

## Business risks

- **Fixed-cost leakage:** night store cost is allocated across operating nights and orders, but can remain negative even when demand increases.
- **Refund exposure:** night refund rate is 2.055871 percentage points above day.
- **Lower basket value:** night AOV is approximately 17.4% below day AOV.
- **Experiment uncertainty:** conversion and AOV results do not establish a clear standalone benefit.
- **Novelty decay:** weekly effects diminish after the early experiment period, with Week 8 showing approximately 0.47% lift and p=0.3326.
- **City variability:** Hyderabad's night margin is materially weaker than the aggregate view.

## Recommended next steps

1. Pause broad expansion and freeze incremental night-enabled stores without a positive store-level unit-economics case.
2. Re-run free delivery as a narrower city/store experiment, with store-night profit and refund outcomes pre-defined.
3. Test higher order thresholds, capped delivery subsidies, or targeted customer cohorts instead of universal free delivery.
4. Build a store-night cohort model that includes actual store count, no-order nights, rider cost, and refund behavior.
5. Use early experiment results to investigate novelty decay and require sustained lift before continuation.
6. Before scale decisions, revalidate the final launch-night horizon and city store counts because fixed-cost allocation materially changes contribution margin.

**CFO disposition:** Conditional pilot, not portfolio-wide expansion.
