# Clean D1 (UTC day, flats dropped, Sunday merged into Monday)

Run at (UTC): 2026-12-21T23:20:00.950913+00:00
Fetch status: {'cached': 2, 'ok': 18, 'fail': 1, 'deadline': 1}

| Symbol | Bars | First | Last | Invalid | Dup | Holiday flats dropped | Sun merged | Sun unmerged | Non-flat Sat | Coverage vs weekdays | Gaps>4d | 2026 months present |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 2759 | 2016-01-04 | 2026-08-31 | 0 | 0 | 2 | 550 | 0 | 0 | 0.9921 | 1 | [0, 1, 2, 3, 5, 6, 7] |
| GBPUSD | 2693 | 2016-01-04 | 2026-04-30 | 0 | 0 | 2 | 536 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3] |
| USDJPY | 2693 | 2016-01-04 | 2026-04-30 | 0 | 0 | 2 | 537 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3] |
| AUDUSD | 2649 | 2016-01-04 | 2026-03-31 | 0 | 0 | 2 | 529 | 0 | 0 | 0.9914 | 1 | [1, 2] |
| EURGBP | 2671 | 2016-01-04 | 2026-03-31 | 0 | 0 | 2 | 533 | 0 | 0 | 0.9996 | 0 | [0, 1, 2] |
| XAUUSD | 2659 | 2016-01-04 | 2026-03-31 | 0 | 0 | 14 | 527 | 0 | 0 | 0.9951 | 0 | [0, 1, 2] |

## Gap examples

- EURUSD: [['2026-04-30', '2026-06-01', 32]]
- AUDUSD: [['2025-12-31', '2026-02-02', 33]]

## Hourly->daily vs official daily file (2025)

| Symbol | Days compared | Days diff>2 ticks | Max diff o/h/l/c | Mean diff o/h/l/c | Only in hourly | Only in daily | Months |
|---|---|---|---|---|---|---|---|
| EURUSD | 54 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 11] |
| XAUUSD | 0 | 0 | [0.0, 0.0, 0.0, 0.0] | [None, None, None, None] | 0 | 0 | [] |
