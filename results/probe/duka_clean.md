# Clean D1 (UTC day, flats dropped, Sunday merged into Monday)

Run at (UTC): 2026-12-23T03:09:34.272245+00:00
Fetch status: {'cached': 72, '404': 6}

| Symbol | Bars | First | Last | Invalid | Dup | Holiday flats dropped | Sun merged | Sun unmerged | Non-flat Sat | Coverage vs weekdays | Gaps>4d | 2026 months present |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 4410 | 2010-01-01 | 2026-11-30 | 0 | 0 | 2 | 881 | 0 | 0 | 0.9995 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| GBPUSD | 4410 | 2010-01-01 | 2026-11-30 | 0 | 0 | 2 | 880 | 0 | 0 | 0.9995 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| USDJPY | 4410 | 2010-01-01 | 2026-11-30 | 0 | 0 | 2 | 881 | 0 | 0 | 0.9995 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| AUDUSD | 4410 | 2010-01-01 | 2026-11-30 | 0 | 0 | 2 | 881 | 0 | 0 | 0.9995 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| EURGBP | 4149 | 2010-01-01 | 2026-11-30 | 0 | 0 | 2 | 829 | 0 | 0 | 0.9404 | 1 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |
| XAUUSD | 4131 | 2011-01-03 | 2026-11-30 | 0 | 0 | 19 | 821 | 0 | 0 | 0.9952 | 0 | [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] |

## Gap examples

- EURGBP: [['2012-12-31', '2014-01-01', 366]]

## Hourly->daily vs official daily file (2025)

| Symbol | Days compared | Days diff>2 ticks | Max diff o/h/l/c | Mean diff o/h/l/c | Only in hourly | Only in daily | Months |
|---|---|---|---|---|---|---|---|
| EURUSD | 81 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 6, 11] |
| XAUUSD | 81 | 0 | [0.0, 0.0, 0.0, 0.0] | [0.0, 0.0, 0.0, 0.0] | 0 | 0 | [0, 6, 11] |
