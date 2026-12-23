# P0.5 signal-count rehearsal

Run at (UTC): 2026-12-23T03:10:35.821180+00:00
No profit, win rate or net R is computed here. Fills = order-trigger geometry only.
De-dup rule: fills of the same strategy+direction closer than 5 bars count once.
Time split (calendar): train <= 2019-12-13, valid <= 2023-04-07, oos after.

## Funnel: PA0

| Instrument | bars | touch_intact_zone | pattern | legal_target | rr_net_ge_1.5 | order | fill_in_3_bars | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 4070 | 1590 | 191 | 168 | 38 | 38 | 37 | 31 | 1.99 |
| GBPUSD | 4070 | 1690 | 204 | 167 | 37 | 37 | 33 | 29 | 1.86 |
| USDJPY | 4070 | 1688 | 222 | 184 | 49 | 49 | 43 | 39 | 2.5 |
| AUDUSD | 4070 | 1933 | 274 | 239 | 61 | 61 | 53 | 46 | 2.95 |
| EURGBP | 3809 | 1893 | 232 | 213 | 37 | 37 | 28 | 26 | 1.67 |
| XAUUSD | 3791 | 1529 | 197 | 176 | 42 | 42 | 36 | 31 | 2.12 |
| 510300 | 3192 | 1079 | 107 | 88 | 15 | 15 | 12 | 12 | 0.91 |
| 159915 | 3300 | 1022 | 105 | 92 | 21 | 21 | 16 | 14 | 1.03 |
| 512480 | 1478 | 567 | 65 | 58 | 10 | 10 | 9 | 9 | 1.47 |
| 513100 | 2958 | 587 | 55 | 40 | 17 | 17 | 14 | 13 | 1.07 |

Total: {'bars': 34808, 'touch_intact_zone': 13578, 'pattern': 1652, 'legal_target': 1425, 'rr_net_ge_1.5': 327, 'order': 327, 'fill_in_3_bars': 281}
Strictest step (lowest pass ratio): ('touch_intact_zone', 'pattern', 0.1217)

## Funnel: GR0

| Instrument | bars | touch_intact_zone | guard_close | legal_target | rr_net_ge_1.5 | fill | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|---|
| EURUSD | 4070 | 1590 | 492 | 420 | 138 | 138 | 100 | 6.41 |
| GBPUSD | 4070 | 1690 | 511 | 426 | 115 | 115 | 83 | 5.32 |
| USDJPY | 4070 | 1688 | 458 | 401 | 95 | 95 | 68 | 4.36 |
| AUDUSD | 4070 | 1933 | 580 | 515 | 118 | 118 | 88 | 5.64 |
| EURGBP | 3809 | 1893 | 539 | 484 | 104 | 104 | 84 | 5.38 |
| XAUUSD | 3791 | 1529 | 422 | 361 | 108 | 108 | 82 | 5.62 |
| 510300 | 3192 | 1079 | 277 | 233 | 64 | 64 | 56 | 4.26 |
| 159915 | 3300 | 1022 | 310 | 263 | 96 | 96 | 75 | 5.51 |
| 512480 | 1478 | 567 | 155 | 122 | 35 | 35 | 29 | 4.75 |
| 513100 | 2958 | 587 | 124 | 78 | 31 | 31 | 28 | 2.3 |

Total: {'bars': 34808, 'touch_intact_zone': 13578, 'guard_close': 3868, 'legal_target': 3303, 'rr_net_ge_1.5': 904, 'fill': 904}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.2737)

## Funnel: GB0

| Instrument | breakout_events | retest_in_6_bars | legal_target | rr_net_ge_1.5 | fill | fills (dedup) | per year |
|---|---|---|---|---|---|---|---|
| EURUSD | 439 | 190 | 112 | 15 | 15 | 15 | 0.96 |
| GBPUSD | 498 | 208 | 112 | 16 | 16 | 15 | 0.96 |
| USDJPY | 449 | 178 | 83 | 17 | 17 | 14 | 0.9 |
| AUDUSD | 492 | 226 | 124 | 29 | 29 | 24 | 1.54 |
| EURGBP | 487 | 236 | 132 | 18 | 18 | 16 | 1.03 |
| XAUUSD | 376 | 164 | 79 | 16 | 16 | 15 | 1.03 |
| 510300 | 325 | 116 | 50 | 10 | 10 | 10 | 0.76 |
| 159915 | 321 | 114 | 66 | 15 | 15 | 13 | 0.96 |
| 512480 | 165 | 78 | 42 | 8 | 8 | 6 | 0.98 |
| 513100 | 234 | 37 | 11 | 3 | 3 | 3 | 0.25 |

Total: {'breakout_events': 3786, 'retest_in_6_bars': 1547, 'legal_target': 811, 'rr_net_ge_1.5': 147, 'fill': 147}
Strictest step (lowest pass ratio): ('legal_target', 'rr_net_ge_1.5', 0.1813)

## Frequency rating (doc table 25.4), per instrument, fills per year

| Instrument | PA0 | GR0 | GB0 |
|---|---|---|---|
| EURUSD | 1.99 (severe shortage (<5/yr)) | 6.41 (few (5-10/yr)) | 0.96 (severe shortage (<5/yr)) |
| GBPUSD | 1.86 (severe shortage (<5/yr)) | 5.32 (few (5-10/yr)) | 0.96 (severe shortage (<5/yr)) |
| USDJPY | 2.5 (severe shortage (<5/yr)) | 4.36 (severe shortage (<5/yr)) | 0.9 (severe shortage (<5/yr)) |
| AUDUSD | 2.95 (severe shortage (<5/yr)) | 5.64 (few (5-10/yr)) | 1.54 (severe shortage (<5/yr)) |
| EURGBP | 1.67 (severe shortage (<5/yr)) | 5.38 (few (5-10/yr)) | 1.03 (severe shortage (<5/yr)) |
| XAUUSD | 2.12 (severe shortage (<5/yr)) | 5.62 (few (5-10/yr)) | 1.03 (severe shortage (<5/yr)) |
| 510300 | 0.91 (severe shortage (<5/yr)) | 4.26 (severe shortage (<5/yr)) | 0.76 (severe shortage (<5/yr)) |
| 159915 | 1.03 (severe shortage (<5/yr)) | 5.51 (few (5-10/yr)) | 0.96 (severe shortage (<5/yr)) |
| 512480 | 1.47 (severe shortage (<5/yr)) | 4.75 (severe shortage (<5/yr)) | 0.98 (severe shortage (<5/yr)) |
| 513100 | 1.07 (severe shortage (<5/yr)) | 2.3 (severe shortage (<5/yr)) | 0.25 (severe shortage (<5/yr)) |

## Effective sample size (N_eff = min(cluster count, design-effect method, rho=0.3))

| Strategy | Period | N fills | Clusters | N_eff | Verdict (all periods) |
|---|---|---|---|---|---|
| PA0 | all | 250 | 176 | 176 | FEASIBLE (meets ideal targets) |
| PA0 | train | 135 | 86 | 86 |  |
| PA0 | valid | 59 | 49 | 49 |  |
| PA0 | oos | 56 | 41 | 41 |  |
| GR0 | all | 693 | 348 | 348 | FEASIBLE (meets ideal targets) |
| GR0 | train | 360 | 172 | 172 |  |
| GR0 | valid | 160 | 91 | 91 |  |
| GR0 | oos | 173 | 85 | 85 |  |
| GB0 | all | 131 | 106 | 106 | MARGINAL (between floor and ideal targets) |
| GB0 | train | 59 | 46 | 46 |  |
| GB0 | valid | 39 | 32 | 32 |  |
| GB0 | oos | 33 | 28 | 28 |  |
| OR | all | 935 | 403 | 403 | FEASIBLE (meets ideal targets) |
| OR | train | 476 | 196 | 196 |  |
| OR | valid | 231 | 111 | 111 |  |
| OR | oos | 228 | 96 | 96 |  |

## Notes and limits

- ETF structure uses forward-adjusted (qfq) prices; FX/gold use raw prices.
- Zone state uses the zone's frozen ATR20; signal thresholds use ATR20 of the previous bar.
- Plateau pivots: last bar of an equal-high/low plateau is the anchor (approximation).
- Costs used for RR_net are the spec's trial assumptions, not real costs.
- This is a counting rehearsal only; it says nothing about profitability.
