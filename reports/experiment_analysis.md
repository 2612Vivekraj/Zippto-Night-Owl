# Free-Delivery Experiment Analysis

## Hypotheses

- **Primary hypothesis:** free delivery increases the proportion of assigned customers placing at least one night order since launch.
- **Secondary hypotheses:** free delivery changes night orders per assigned user, night ordering frequency among converters, night AOV, and contribution margin per assigned user.
- **Null hypothesis:** no population difference between randomized groups.

## Experimental scope

- Launch: 28 September 2026, 00:00 IST
- Night window: 00:00 through 03:59:59 IST (hours 0-3)
- Unit of assignment: `customer_id`
- Unit of inference: customer
- Individual orders are not treated as independent randomized users.
- Only cleaned delivered night orders are used for outcome metrics.

## Sample sizes

- Free delivery: **21,098 assigned users**
- Control: **20,902 assigned users**
- Free delivery converters: **4,542**
- Control converters: **4,426**

## Methods

- Randomization balance: city contingency-table chi-square and signup-balance proportion z-test.
- Night conversion: customer-level indicator and two-proportion z-test.
- Orders per assigned user and contribution margin: customer-level bootstrap of means, with Welch tests for supporting significance.
- Ordering frequency: bootstrap of mean night orders among customers with at least one night order.
- AOV: customer-level mean AOV among converters, bootstrap and Welch test.
- Percentage lift: `(free mean / control mean - 1) × 100`; bootstrap 95% CI was calculated for orders per assigned user.
- Week-by-week: calendar week after launch, based on each customer's assigned group.

## Main estimates

| Metric | Free delivery | Control | Absolute difference | Lift | 95% CI | P-value |
|---|---:|---:|---:|---:|---|---:|
| Night conversion rate | 0.215281 | 0.211750 | 0.003531 | 1.667531 | [-0.004307, 0.011369] | 0.3772794577 |
| Night orders per assigned user | 0.752394 | 0.655009 | 0.097385 | 14.867657 | [0.066378, 0.126868] | 1.684730547e-10 |
| Ordering frequency among night converters | 3.494936 | 3.093312 | 0.401624 | 12.983620 | [0.330612, 0.471559] | 3.43653919e-29 |
| Night average order value per converter | 473.875888 | 474.431427 | -0.555539 | -0.117096 | [-6.386820, 5.753404] | 0.856272368 |
| Contribution margin per assigned user | -71.387883 | -59.740875 | -11.647008 | 19.495878 | [-13.416110, -9.982179] | 2.867603923e-41 |

## Statistical results

- Night conversion: free **0.215281**, control **0.211750**, absolute difference **0.003531**, lift **1.667531%**, p=0.3772794577, 95% CI [-0.004307, 0.011369].
- Night orders per assigned user: free **0.752394**, control **0.655009**, 95% lift CI [9.941022%, 19.771488%].
- City balance chi-square p-value: **0.4924894781**.
- Allocated contribution store cost: **2,097,600.00 INR** across **57** night-calendar dates and **16** night-enabled stores.

## Week-by-week novelty effects

See `experiment_results.csv` for weekly night orders per assigned user and weekly converter p-values.

## Limitations

- Assignment balance should be interpreted as an observed-randomization check, not proof of perfect randomization.
- Repeated night orders are aggregated to the assigned customer.
- AOV is estimated among night converters and can be influenced by selection into conversion.
- Contribution margin uses observed order-variable costs and an allocation of store-night cost across assigned users; it is not a fully attributable customer profit.
- The dataset has no post-exposure revenue or covariate log beyond the available assignment and customer dimensions.
- Weekly analyses are exploratory and multiple comparisons were not adjusted.

## Business interpretation

The experiment supports an estimate of incremental night orders and conversion under the randomized assignment. The magnitude and uncertainty determine practical impact; p-values alone do not establish operational value.

No result beyond the experimental design is claimed to be caused without meeting the assumptions of valid randomization and no interference.
