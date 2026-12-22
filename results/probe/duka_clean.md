# Clean D1 (UTC day, flats dropped, Sunday merged into Monday)

Run at (UTC): 2026-12-21T23:42:50.786950+00:00
Fetch status: {'cached': 22, 'ok': 13, 'fail': 3, 'deadline': 1}

| Symbol | Bars | First | Last | Invalid | Dup | Holiday flats dropped | Sun merged | Sun unmerged | Non-flat Sat | Coverage vs weekdays | Gaps>4d | 2026 months present |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 2780 | 2016-01-04 | 2026-08-31 | 0 | 0 | 2 | 555 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6, 7] |
| GBPUSD | 2759 | 2016-01-04 | 2026-07-31 | 0 | 0 | 2 | 549 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6] |
| USDJPY | 2736 | 2016-01-04 | 2026-06-30 | 0 | 0 | 2 | 546 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5] |
| AUDUSD | 2693 | 2016-01-04 | 2026-05-31 | 0 | 0 | 2 | 537 | 1 | 0 | 0.9919 | 1 | [0, 1, 2, 4] |
| EURGBP | 2714 | 2016-01-04 | 2026-06-30 | 0 | 0 | 2 | 542 | 0 | 0 | 0.9916 | 1 | [0, 1, 2, 4, 5] |
| XAUUSD | 2723 | 2016-01-04 | 2026-06-30 | 0 | 0 | 14 | 540 | 0 | 0 | 0.9949 | 0 | [0, 1, 2, 3, 4, 5] |

## Gap examples

- AUDUSD: [['2026-03-31', '2026-05-01', 31]]
- EURGBP: [['2026-03-31', '2026-05-01', 31]]

## Hourly->daily vs official daily file (2025)

| Symbol | Days compared | Days diff>2 ticks | Max diff o/h/l/c | Mean diff o/h/l/c | Only in hourly | Only in daily | Months |
|---|---|---|---|---|---|---|---|
| EURUSD | 54 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 11] |
| XAUUSD | 0 | 0 | [0.0, 0.0, 0.0, 0.0] | [None, None, None, None] | 0 | 0 | [] |
