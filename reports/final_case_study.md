# Zippto Night Owl Final Case Study

## Executive summary

Zippto Night Owl is an analytics case study of midnight delivery economics, customer behavior and a randomized delivery-fee waiver experiment.

The validated results show a night-demand opportunity that has not yet established portfolio-level profitability:

- Night order share since launch: 16.890329%
- Night repeat rate: 85.805085%
- Night contribution margin: -INR 22.230519 per delivered night order
- Day contribution margin: INR 97.186891 per delivered day order
- Free delivery produced 0.752394 night orders per assigned user versus 0.655009 for control
- Relative orders-per-user lift: 14.867657%

The recommended strategy is a controlled, city- and store-gated pilot rather than uniform expansion.

## Business challenge

Midnight delivery competes for fixed store capacity, rider capacity and promotional investment outside normal operating hours. The project must determine whether incremental demand is sufficient to offset:

- Night-enabled store cost
- Rider cost
- Packaging cost
- Refund exposure
- Lower average basket value

The decision cannot be based on order volume alone. It requires contribution margin, city performance and customer-level experiment evidence.

## Analytical approach

The analysis used:

- 340,249 raw order records
- 319,394 cleaned delivered orders
- 10,086 processed refund transactions
- 42,000 assigned experiment users
- Independent SQL and Python reconciliation
- Six-section Streamlit dashboard

The night window is 00:00 through 03:59:59 IST. The launch boundary is 28 September 2026. The canonical reporting horizon ends 23 November 2026.

## Key findings

### Customer demand

- Night order share since launch: 16.890329%
- Night average order value: INR 475.099927
- Day average order value: INR 575.356739
- Night repeat rate: 85.805085%
- Night on-time percentage: 80.297649%
- Day on-time percentage: 66.569056%

Night delivery has strong repeat behavior and stronger on-time performance than day delivery.

### GMV

Net GMV since launch ranks:

| City | Net GMV |
|---|---:|
| Bengaluru | INR 32,366,589.84 |
| Mumbai | INR 29,372,372.42 |
| Gurugram | INR 17,152,475.89 |
| Hyderabad | INR 16,942,759.58 |

### Economics

Night contribution margin is negative after variable and fixed cost allocation:

- Night variable contribution: INR 48.718237 per night order
- Allocated store cost: INR 70.948757 per night order
- Night contribution margin: -INR 22.230519
- Day contribution margin: INR 97.186891

The fixed-cost allocation uses 16 night-enabled stores, 57 eligible calendar nights and INR 2,300 per store-night:

`16 × 57 × INR 2,300 = INR 2,097,600`

### City risk

City-level night contribution margins show material geographic differences:

| City | Night contribution margin |
|---|---:|
| Hyderabad | -INR 53.180767 |
| Gurugram | -INR 51.440941 |
| Mumbai | -INR 10.052026 |
| Bengaluru | -INR 2.302139 |

Hyderabad is the weakest city in the available night-margin view.

### Refund exposure

- Night refund rate: 3.717257%
- Day refund rate: 1.661386%
- Night refund rate is 2.055871 percentage points higher

## Experiment interpretation

The experiment assigned 21,098 customers to free delivery and 20,902 to control.

Verified treatment effects:

| Metric | Free delivery | Control | Result |
|---|---:|---:|---|
| Orders per assigned user | 0.752394 | 0.655009 | 14.867657% lift |
| Night conversion | 21.528107% | 21.175007% | 1.667531% relative lift, p=0.377279 |
| Night AOV per converter | INR 473.875888 | INR 474.431427 | No significant difference |
| Contribution margin per assigned user | -INR 71.387883 | -INR 59.740875 | Allocated-cost result |

The 95% lift CI for orders per assigned user is 9.94% to 19.77%, so the positive customer-level ordering result is statistically supported.

The conversion difference is not statistically significant. The 95% CI for the absolute conversion difference is [-0.004307, 0.011369], and AOV is also not statistically distinguished from no difference.

The experiment therefore supports incremental night ordering under the assignment, but not a standalone financial conclusion.

## Financial implications

Night service creates a negative allocated contribution even though night repeat behavior and order volume are meaningful.

Free delivery increases orders but does not show a significant conversion or AOV uplift. It also corresponds to a more negative allocated contribution margin per assigned user.

The strongest financial implication is to avoid a one-size-fits-all subsidy. Expansion should depend on store-level fixed cost, rider cost, refund behavior and city-level demand.

## Business risks

- Night operations may remain loss-making despite demand growth.
- Free delivery may increase orders without improving contribution.
- Hyderabad and Gurugram have materially weaker night margins.
- Night refunds are above day refunds.
- Night AOV is below day AOV.
- The experiment is based on available observational dimensions and historical allocation assumptions.
- Weekly novelty effects should not be extrapolated as guaranteed future lift.

## Strategic recommendations

1. Use store-level contribution margin before enabling night operations.
2. Suspend broad expansion until no-order store-nights and local rider economics are measured.
3. Test capped delivery-fee subsidies or minimum-order requirements.
4. Use Bengaluru and Mumbai as primary efficiency benchmarks.
5. Investigate Hyderabad and Gurugram store economics before scaling.
6. Predefine refund, conversion and sustained lift targets for the next experiment.
7. Review store-night allocation at least at a city and store-cohort level.

## Final conclusion

Night delivery is operationally relevant and customer behavior is strong. The data supports repeat night use and a significant increase in night orders per assigned customer for free delivery.

It does not support unconditional expansion. At the verified fixed-cost and variable-cost assumptions, night operations remain negative and free delivery has not demonstrated sufficient financial compensation.

The appropriate decision is a controlled pilot with explicit store-level contribution thresholds and continued measurement.
