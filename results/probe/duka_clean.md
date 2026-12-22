# Clean D1 (UTC day, flats dropped, Sunday merged into Monday)

Run at (UTC): 2026-12-22T01:37:27.224804+00:00
Fetch status: {'cached': 46, 'ok': 24, 'fail': 3, '404': 5}

| Symbol | Bars | First | Last | Invalid | Dup | Holiday flats dropped | Sun merged | Sun unmerged | Non-flat Sat | Coverage vs weekdays | Gaps>4d | 2026 months present |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 2824 | 2016-01-04 | 2026-10-30 | 0 | 0 | 2 | 563 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9] |
| GBPUSD | 2845 | 2016-01-04 | 2026-11-30 | 0 | 0 | 2 | 567 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| USDJPY | 2823 | 2016-01-04 | 2026-11-30 | 0 | 0 | 2 | 564 | 0 | 0 | 0.9919 | 1 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 10] |
| AUDUSD | 2845 | 2016-01-04 | 2026-11-30 | 0 | 0 | 2 | 568 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| EURGBP | 2845 | 2016-01-04 | 2026-11-30 | 0 | 0 | 2 | 568 | 0 | 0 | 0.9996 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| XAUUSD | 2832 | 2016-01-04 | 2026-11-30 | 0 | 0 | 14 | 562 | 0 | 0 | 0.9951 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |

## Gap examples

- USDJPY: [['2026-09-30', '2026-11-02', 33]]

## Hourly->daily vs official daily file (2025)

| Symbol | Days compared | Days diff>2 ticks | Max diff o/h/l/c | Mean diff o/h/l/c | Only in hourly | Only in daily | Months |
|---|---|---|---|---|---|---|---|
| EURUSD | 81 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 6, 11] |
| XAUUSD | 81 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 6, 11] |
