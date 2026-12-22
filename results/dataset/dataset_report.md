# Research dataset report

Snapshot: snap-2026-07-31 (cutoff 2026-07-31)
Built at (UTC): 2026-12-22T21:42:16.844422+00:00
Bars after the cutoff are stored as HOLDOUT and must not be inspected until rules are frozen.

| ID | Name | Class | Bars | Holdout | First | Last | Invalid | Dup | Gaps>4d | Coverage | Avg turnover 20d (CNY) | Grade |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | EUR/USD | FX | 2759 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9996 | None | A |
| GBPUSD | GBP/USD | FX | 2759 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9996 | None | A |
| USDJPY | USD/JPY | FX | 2759 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9996 | None | A |
| AUDUSD | AUD/USD | FX | 2759 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9996 | None | A |
| EURGBP | EUR/GBP | FX | 2759 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9996 | None | A |
| XAUUSD | XAU/USD | METAL | 2746 | 86 | 2016-01-04 | 2026-07-31 | 0 | 0 | 0 | 0.9949 | None | A |
| 510300 | 沪深300ETF华泰柏瑞 | ETF | 3446 | 96 | 2012-05-28 | 2026-07-31 | 0 | 0 | 57 | None | 6915548308 | S |
| 159915 | 159915 | ETF | 3554 | 96 | 2011-12-09 | 2026-07-31 | 0 | 0 | 61 | None | None | B |
| 512480 | 512480 | ETF | 1732 | 96 | 2019-06-12 | 2026-07-31 | 0 | 0 | 28 | None | None | B |
| 513100 | 513100 | ETF | 3212 | 96 | 2013-05-15 | 2026-07-31 | 0 | 0 | 53 | None | None | B |

## ETF details

- 510300: {'unadjusted_source': 'eastmoney (cache)', 'adjusted_source': 'eastmoney_qfq (cache)', 'xcheck': {'common': 3542, 'match': 3540, 'match_rate': 0.9994, 'coverage_vs_eastmoney': 1.0, 'tencent_vol_to_amount_ratio_median': 1.0, 'first_mismatches': [['2014-04-23', [2.181, 2.194, 2.177, 2.184], [2.181, 2.194, 2.177, 2.186]], ['2016-01-04', [3.776, 3.776, 3.528, 3.535], [3.776, 3.776, 3.528, 3.53]]]}, 'dropped_incomplete_bars': 0, 'bars_without_adjusted_value': 0}; gaps>10d: [['2020-01-23', '2020-02-03', 11], ['2023-09-28', '2023-10-09', 11], ['2024-02-08', '2024-02-19', 11], ['2026-02-13', '2026-02-24', 11]]
- 159915: {'unadjusted_source': 'tencent', 'adjusted_source': 'MISSING (structure uses unadjusted)', 'dropped_incomplete_bars': 0, 'bars_without_adjusted_value': 3650}; gaps>10d: [['2020-01-23', '2020-02-03', 11], ['2023-09-28', '2023-10-09', 11], ['2024-02-08', '2024-02-19', 11], ['2026-02-13', '2026-02-24', 11]]
- 512480: {'unadjusted_source': 'tencent', 'adjusted_source': 'MISSING (structure uses unadjusted)', 'dropped_incomplete_bars': 0, 'bars_without_adjusted_value': 1828}; gaps>10d: [['2020-01-23', '2020-02-03', 11], ['2023-09-28', '2023-10-09', 11], ['2024-02-08', '2024-02-19', 11], ['2026-02-13', '2026-02-24', 11]]
- 513100: {'unadjusted_source': 'tencent', 'adjusted_source': 'MISSING (structure uses unadjusted)', 'dropped_incomplete_bars': 0, 'bars_without_adjusted_value': 3308}; gaps>10d: [['2020-01-23', '2020-02-03', 11], ['2023-09-28', '2023-10-09', 11], ['2024-02-08', '2024-02-19', 11], ['2026-02-13', '2026-02-24', 11]]
