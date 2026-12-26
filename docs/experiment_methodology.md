# Experiment Methodology

## Study objective

Evaluate whether a delivery-fee waiver increases night-order behavior among customers assigned to `free_delivery` compared with `control`.

## Assignment

- Unit of assignment: `customer_id`
- Free-delivery users: 21,098
- Control users: 20,902
- Assignment date: 28 September 2026
- All assigned customers signed up before launch

The assignment file is unique by customer. Individual orders are not treated as independent randomized units.

## Eligible population

- Cleaned delivered orders
- Timestamp at or after 28 September 2026
- Night window: 00:00 through 03:59:59 IST
- Assigned customer present in the experiment dimension

## Outcome metrics

### Night conversion

Binary customer indicator:

```text
1 = customer placed at least one eligible night order
0 = customer placed no eligible night order
```

### Orders per assigned user

```text
eligible night orders in group / assigned users in group
```

Verified result:

- Free delivery: 0.752394
- Control: 0.655009
- Relative lift: 14.867657%

### Ordering frequency among converters

Mean night orders among customers with at least one eligible night order.

- Free delivery: 3.494936
- Control: 3.093312
- Relative difference: 12.983620%

### Night average order value

Mean GMV among customers who converted in the eligible night period.

- Free delivery: INR 473.875888
- Control: INR 474.431427
- Difference: -INR 0.555539

## Statistical methods

### Randomization balance

- City proportions are compared descriptively.
- City balance uses a contingency-table chi-square test.
- City balance p-value: 0.4924894781.
- Signup-before-launch is compared with a two-proportion z-test.

### Conversion

- Two-proportion z-test
- 95% CI for absolute difference
- Free conversion: 21.528107%
- Control conversion: 21.175007%
- Absolute difference: 0.3531 percentage points
- Relative lift: 1.667531%
- P-value: 0.3772794577
- 95% CI: [-0.004307, 0.011369]

The conversion difference is not statistically significant.

### Customer means

- Customer-level bootstrap resampling
- Welch independent-samples t-test for supporting significance
- Orders-per-user absolute bootstrap difference CI: [0.066378, 0.126868]
- Orders-per-user relative lift bootstrap CI: [9.941022%, 19.771488%]

## Treatment-versus-control interpretation

The experiment supports a significant increase in night ordering frequency and repeat-style engagement. It does not provide statistically significant evidence for conversion or AOV impact.

Statistical significance should not be interpreted as financial profitability. The free-delivery group also has a more negative allocated contribution margin per assigned user:

- Free delivery: -INR 71.387883
- Control: -INR 59.740875

This is an allocated project-level cost result, not a fully attributable customer profit figure.

## Causal limitations

- Randomization balance supports, but does not prove, perfect randomization.
- No external interference or covariate log is available.
- AOV among converters is susceptible to selection into conversion.
- Weekly effects are exploratory and are not adjusted for multiple comparisons.
- Customer-level assignment does not eliminate all operational spillovers.

## No unsupported conclusion

The project does not claim that the 14.87% orders-per-user lift establishes overall financial success. Operational value must be considered together with contribution margin, refund rate and city/store economics.
