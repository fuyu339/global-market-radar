# P0.5 signal-count rehearsal

Run at (UTC): 2026-12-22T09:07:08.432414+00:00
No profit, win rate or net R is computed here. Fills = order-trigger geometry only.
De-dup rule: fills of the same strategy+direction closer than 5 bars count once.
Time split (calendar): train <= 2020-11-28, valid <= 2023-09-29, oos after.

## Funnel: PA0

| Instrument | bars | touch_intact_zone | pattern | legal_target | rr_net_ge_1.5 | order | fill_in_3_bars | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 2505 | 967 | 112 | 99 | 24 | 24 | 23 | 18 | 1.87 |
| GBPUSD | 2505 | 1061 | 120 | 91 | 18 | 18 | 16 | 13 | 1.35 |
| USDJPY | 2505 | 1033 | 130 | 106 | 33 | 33 | 28 | 25 | 2.6 |
| AUDUSD | 2505 | 1202 | 166 | 140 | 40 | 40 | 33 | 29 | 3.02 |
| EURGBP | 2505 | 1381 | 159 | 148 | 25 | 25 | 18 | 17 | 1.77 |
| XAUUSD | 2492 | 939 | 122 | 110 | 24 | 24 | 20 | 19 | 1.98 |
| 510300 | 3192 | 1079 | 107 | 88 | 15 | 15 | 12 | 12 | 0.91 |

Total: {'bars': 18209, 'touch_intact_zone': 7662, 'pattern': 916, 'legal_target': 782, 'rr_net_ge_1.5': 179, 'order': 179, 'fill_in_3_bars': 150}
Strictest step (lowest pass ratio): ('touch_intact_zone', 'pattern', 0.1196)

## Funnel: GR0

| Instrument | bars | touch_intact_zone | guard_close | legal_target | rr_net_ge_1.5 | fill | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|---|
| EURUSD | 2505 | 967 | 305 | 263 | 92 | 92 | 66 | 6.87 |
| GBPUSD | 2505 | 1061 | 338 | 278 | 73 | 73 | 54 | 5.62 |
| USDJPY | 2505 | 1033 | 271 | 237 | 64 | 64 | 47 | 4.89 |
| AUDUSD | 2505 | 1202 | 365 | 315 | 72 | 72 | 53 | 5.52 |
| EURGBP | 2505 | 1381 | 395 | 357 | 71 | 71 | 58 | 6.04 |
| XAUUSD | 2492 | 939 | 276 | 242 | 75 | 75 | 56 | 5.83 |
| 510300 | 3192 | 1079 | 277 | 233 | 64 | 64 | 56 | 4.26 |

Total: {'bars': 18209, 'touch_intact_zone': 7662, 'guard_close': 2227, 'legal_target': 1925, 'rr_net_ge_1.5': 511, 'fill': 511}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.2655)

## Funnel: GB0

| Instrument | breakout_events | retest_in_6_bars | legal_target | rr_net_ge_1.5 | fill | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|
| EURUSD | 280 | 116 | 63 | 6 | 6 | 6 | 0.62 |
| GBPUSD | 315 | 124 | 73 | 13 | 13 | 12 | 1.25 |
| USDJPY | 294 | 122 | 58 | 14 | 14 | 11 | 1.15 |
| AUDUSD | 303 | 144 | 78 | 24 | 24 | 20 | 2.08 |
| EURGBP | 347 | 162 | 93 | 11 | 11 | 9 | 0.94 |
| XAUUSD | 241 | 109 | 49 | 12 | 12 | 11 | 1.15 |
| 510300 | 325 | 116 | 50 | 10 | 10 | 10 | 0.76 |

Total: {'breakout_events': 2105, 'retest_in_6_bars': 893, 'legal_target': 464, 'rr_net_ge_1.5': 90, 'fill': 90}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.194)

## Frequency rating (doc table 25.4), per instrument, fills per year

| Instrument | PA0 | GR0 | GB0 |
|---|---|---|---|
| EURUSD | 1.87 (severe shortage (<5/yr)) | 6.87 (few (5-10/yr)) | 0.62 (severe shortage (<5/yr)) |
| GBPUSD | 1.35 (severe shortage (<5/yr)) | 5.62 (few (5-10/yr)) | 1.25 (severe shortage (<5/yr)) |
| USDJPY | 2.6 (severe shortage (<5/yr)) | 4.89 (severe shortage (<5/yr)) | 1.15 (severe shortage (<5/yr)) |
| AUDUSD | 3.02 (severe shortage (<5/yr)) | 5.52 (few (5-10/yr)) | 2.08 (severe shortage (<5/yr)) |
| EURGBP | 1.77 (severe shortage (<5/yr)) | 6.04 (few (5-10/yr)) | 0.94 (severe shortage (<5/yr)) |
| XAUUSD | 1.98 (severe shortage (<5/yr)) | 5.83 (few (5-10/yr)) | 1.15 (severe shortage (<5/yr)) |
| 510300 | 0.91 (severe shortage (<5/yr)) | 4.26 (severe shortage (<5/yr)) | 0.76 (severe shortage (<5/yr)) |

## Effective sample size (N_eff = min(cluster count, design-effect method, rho=0.3))

| Strategy | Period | N fills | Clusters | N_eff | Verdict (all periods) |
|---|---|---|---|---|---|
| PA0 | all | 133 | 95 | 95 | MARGINAL (between floor and ideal targets) |
| PA0 | train | 54 | 37 | 37 |  |
| PA0 | valid | 37 | 30 | 30 |  |
| PA0 | oos | 42 | 28 | 28 |  |
| GR0 | all | 390 | 190 | 190 | FEASIBLE (meets ideal targets) |
| GR0 | train | 167 | 87 | 87 |  |
| GR0 | valid | 108 | 55 | 55 |  |
| GR0 | oos | 115 | 48 | 48 |  |
| GB0 | all | 79 | 62 | 62 | INSUFFICIENT (below floor; max grade INCONCLUSIVE) |
| GB0 | train | 28 | 21 | 21 |  |
| GB0 | valid | 28 | 23 | 23 |  |
| GB0 | oos | 23 | 18 | 18 |  |
| OR | all | 521 | 215 | 215 | FEASIBLE (meets ideal targets) |
| OR | train | 214 | 96 | 96 |  |
| OR | valid | 155 | 65 | 65 |  |
| OR | oos | 152 | 54 | 54 |  |

## Notes and limits

- ETF structure uses forward-adjusted (qfq) prices; FX/gold use raw prices.
- Zone state uses the zone's frozen ATR20; signal thresholds use ATR20 of the previous bar.
- Plateau pivots: last bar of an equal-high/low plateau is the anchor (approximation).
- Costs used for RR_net are the spec's trial assumptions, not real costs.
- This is a counting rehearsal only; it says nothing about profitability.
