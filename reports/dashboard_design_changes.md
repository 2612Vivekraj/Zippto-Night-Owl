# Dashboard Design Changes

## Design outcome

The Zippto Night Owl dashboard was redesigned as a compact enterprise retail analytics interface inspired by professional business intelligence products. The previous presentation was replaced while preserving the validated data, filters, formulas, and chart calculations.

## Brand and navigation

- Added a compact ZIPTO Night Owl brand bar.
- Added the `Business Intelligence Platform` subtitle.
- Added a validated-data status indicator.
- Added reporting-period, city, and week context in the header.
- Replaced the long single-page sequence with six navigation tabs:
  - Executive Overview
  - Unit Economics
  - City Performance
  - Customer Analytics
  - Experiment Analysis
  - Data Quality

## Filter panel

- Replaced the earlier broad filter presentation with compact sidebar controls.
- Preserved city, week, date range, hour band, and experiment-group filters.
- Added Clear All behavior through the reset control.
- Added a neutral filter-summary color treatment rather than large red selected tags.
- Kept all existing filter interactions connected to the same processed fact tables.

## Executive KPI presentation

The dashboard retains the six validated executive KPIs:

- Delivered Orders
- Net GMV
- Night Order Share
- Night Contribution Margin / Order
- Day Contribution Margin / Order
- Blended Contribution Margin / Order

Cards are compact, light, and consistent. Negative night contribution margin is clearly presented in currency format; positive day contribution uses the same unit and card system.

## Chart system

- Added restrained enterprise Plotly styling with navy typography and blue, green, red and neutral palettes.
- Added a night/day contribution grouped chart.
- Added a night contribution waterfall.
- Added city/night/day contribution comparison.
- Added city/hour demand heatmap.
- Added hourly orders, revenue and variable-margin charts.
- Added weekly GMV/refund, repeat-customer and experiment charts.
- Preserved useful tooltips and INR formatting.

## Data and calculation preservation

No business calculation was changed during redesign. The app continues to use:

- Validated processed delivered and refund tables
- `00:00` inclusive to `04:00` exclusive night classification
- 22% gross margin formula
- Rider-cost lookup by order hour
- Packaging cost
- Filtered night-enabled store count and eligible calendar nights
- Separate night, day and blended contribution margins

## Responsive behavior

- Added desktop-first layout rules.
- Added tablet and mobile breakpoints.
- Added compact sidebar and tab sizing.
- Chart widths use responsive stretch sizing.
- Added explicit empty states for no matching delivered orders.

## Verification

- Existing dashboard tests pass: 21 tests.
- Streamlit AppTest completed with zero exceptions.
- Live headless HTTP smoke check returned 200.
