# P0.5 signal-count rehearsal

Run at (UTC): 2026-12-22T21:42:38.467300+00:00
No profit, win rate or net R is computed here. Fills = order-trigger geometry only.
De-dup rule: fills of the same strategy+direction closer than 5 bars count once.
Time split (calendar): train <= 2020-09-20, valid <= 2023-08-26, oos after.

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
| 159915 | 3300 | 1022 | 105 | 92 | 21 | 21 | 16 | 14 | 1.03 |
| 512480 | 1478 | 573 | 68 | 58 | 11 | 11 | 9 | 9 | 1.47 |
| 513100 | 2958 | 594 | 55 | 39 | 23 | 23 | 17 | 17 | 1.4 |

Total: {'bars': 25945, 'touch_intact_zone': 9851, 'pattern': 1144, 'legal_target': 971, 'rr_net_ge_1.5': 234, 'order': 234, 'fill_in_3_bars': 192}
Strictest step (lowest pass ratio): ('touch_intact_zone', 'pattern', 0.1161)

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
| 159915 | 3300 | 1022 | 310 | 263 | 96 | 96 | 75 | 5.51 |
| 512480 | 1478 | 573 | 154 | 125 | 36 | 36 | 29 | 4.75 |
| 513100 | 2958 | 594 | 123 | 76 | 31 | 31 | 28 | 2.3 |

Total: {'bars': 25945, 'touch_intact_zone': 9851, 'guard_close': 2814, 'legal_target': 2389, 'rr_net_ge_1.5': 674, 'fill': 674}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.2821)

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
| 159915 | 321 | 114 | 66 | 15 | 15 | 13 | 0.96 |
| 512480 | 162 | 78 | 46 | 8 | 8 | 6 | 0.98 |
| 513100 | 242 | 40 | 12 | 3 | 3 | 3 | 0.25 |

Total: {'breakout_events': 2830, 'retest_in_6_bars': 1125, 'legal_target': 588, 'rr_net_ge_1.5': 116, 'fill': 116}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.1973)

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
| 159915 | 1.03 (severe shortage (<5/yr)) | 5.51 (few (5-10/yr)) | 0.96 (severe shortage (<5/yr)) |
| 512480 | 1.47 (severe shortage (<5/yr)) | 4.75 (severe shortage (<5/yr)) | 0.98 (severe shortage (<5/yr)) |
| 513100 | 1.4 (severe shortage (<5/yr)) | 2.3 (severe shortage (<5/yr)) | 0.25 (severe shortage (<5/yr)) |

## Effective sample size (N_eff = min(cluster count, design-effect method, rho=0.3))

| Strategy | Period | N fills | Clusters | N_eff | Verdict (all periods) |
|---|---|---|---|---|---|
| PA0 | all | 173 | 131 | 131 | MARGINAL (between floor and ideal targets) |
| PA0 | train | 70 | 52 | 52 |  |
| PA0 | valid | 55 | 45 | 45 |  |
| PA0 | oos | 48 | 34 | 34 |  |
| GR0 | all | 522 | 271 | 271 | FEASIBLE (meets ideal targets) |
| GR0 | train | 217 | 114 | 114 |  |
| GR0 | valid | 152 | 85 | 85 |  |
| GR0 | oos | 153 | 73 | 73 |  |
| GB0 | all | 101 | 84 | 84 | INSUFFICIENT (below floor; max grade INCONCLUSIVE) |
| GB0 | train | 31 | 26 | 26 |  |
| GB0 | valid | 41 | 34 | 34 |  |
| GB0 | oos | 29 | 24 | 24 |  |
| OR | all | 698 | 318 | 318 | FEASIBLE (meets ideal targets) |
| OR | train | 275 | 134 | 134 |  |
| OR | valid | 224 | 103 | 103 |  |
| OR | oos | 199 | 83 | 83 |  |

## Notes and limits

- ETF structure uses forward-adjusted (qfq) prices; FX/gold use raw prices.
- Zone state uses the zone's frozen ATR20; signal thresholds use ATR20 of the previous bar.
- Plateau pivots: last bar of an equal-high/low plateau is the anchor (approximation).
- Costs used for RR_net are the spec's trial assumptions, not real costs.
- This is a counting rehearsal only; it says nothing about profitability.
