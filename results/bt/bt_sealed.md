# Backtest report (sealed)

Run at (UTC): 2026-12-23T08:45:47.178685+00:00
Split: train <= 2019-12-13, valid <= 2023-04-07, OOS after (SEALED in this run: never loaded)
Results are net of the spec's trial cost assumptions; conservative same-bar path (stop first).
All figures here are EXPLORATORY unless listed under 'Hypotheses'.

## Strategy summary (R = net result / planned risk)

| Variant | N | N_eff | Win% | AvgWin | AvgLoss | Expectancy | 95% CI | PF | CumR | MaxDD(R) | Opt.Exp | Amb.bars% | Hold |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PA0 | 173 | 117 | 37.0 | 1.945 | -1.005 | 0.086 | [-0.118, 0.298] | 1.14 | 14.9 | 15.0 | 0.101 | 0.6 | 6.0 |
| PA0_strict3 | 78 | 67 | 32.1 | 2.318 | -1.007 | 0.059 | [-0.239, 0.395] | 1.09 | 4.6 | 9.7 | 0.091 | 1.3 | 6.0 |
| GR0 | 448 | 232 | 31.0 | 2.270 | -1.019 | 0.001 | [-0.163, 0.174] | 1.00 | 0.6 | 36.9 | 0.013 | 0.4 | 5.1 |
| GR0_halfbar | 64 | 58 | 39.1 | 2.017 | -1.030 | 0.160 | [-0.178, 0.549] | 1.25 | 10.2 | 9.0 | 0.160 | 0.0 | 7.5 |
| GR0_adx25 | 371 | 202 | 30.7 | 2.293 | -1.021 | -0.003 | [-0.191, 0.187] | 1.00 | -1.1 | 31.5 | 0.012 | 0.5 | 4.9 |
| GB0 | 84 | 67 | 28.6 | 2.017 | -1.004 | -0.141 | [-0.454, 0.194] | 0.80 | -11.8 | 18.8 | -0.111 | 1.2 | 5.7 |
| GB0_adx25 | 84 | 67 | 28.6 | 2.017 | -1.004 | -0.141 | [-0.454, 0.194] | 0.80 | -11.8 | 18.8 | -0.111 | 1.2 | 5.7 |
| SIMPLE | 899 | 308 | 28.5 | 2.594 | -1.020 | 0.009 | [-0.115, 0.138] | 1.01 | 8.5 | 55.5 | 0.025 | 0.4 | 3.8 |
| Z01 | 2252 | 505 | 52.2 | 0.915 | -1.000 | -0.000 | [-0.042, 0.040] | 1.00 | -0.1 | 48.4 | 0.008 | 0.4 | 4.5 |
| OR | 600 | 267 | 30.8 | 2.195 | -1.015 | -0.025 | [-0.158, 0.104] | 0.96 | -15.2 | 46.4 | -0.012 | 0.5 | 5.1 |

## Train vs validation expectancy

| Variant | Train N | Train Exp | Valid N | Valid Exp |
|---|---|---|---|---|
| PA0 | 123 | 0.139 | 50 | -0.043 |
| PA0_strict3 | 51 | -0.091 | 27 | 0.341 |
| GR0 | 322 | 0.037 | 126 | -0.089 |
| GR0_halfbar | 39 | 0.239 | 25 | 0.037 |
| GR0_adx25 | 264 | 0.017 | 107 | -0.051 |
| GB0 | 52 | -0.066 | 32 | -0.263 |
| GB0_adx25 | 52 | -0.066 | 32 | -0.263 |
| SIMPLE | 664 | 0.034 | 235 | -0.060 |
| Z01 | 1586 | -0.013 | 666 | 0.030 |
| OR | 421 | 0.026 | 179 | -0.146 |

## Cost stress (expectancy in R)

| Variant | C0 zero | C1 base | C2 x1.5 | C3 x2 | C4 x3 |
|---|---|---|---|---|---|
| PA0 | 0.121 | 0.086 | 0.069 | 0.052 | 0.017 |
| PA0_strict3 | 0.095 | 0.059 | 0.040 | 0.022 | -0.014 |
| GR0 | 0.044 | 0.001 | -0.020 | -0.041 | -0.084 |
| GR0_halfbar | 0.195 | 0.160 | 0.142 | 0.125 | 0.089 |
| GR0_adx25 | 0.040 | -0.003 | -0.025 | -0.046 | -0.090 |
| GB0 | -0.096 | -0.141 | -0.163 | -0.186 | -0.231 |
| GB0_adx25 | -0.096 | -0.141 | -0.163 | -0.186 | -0.231 |
| SIMPLE | 0.067 | 0.009 | -0.020 | -0.049 | -0.106 |
| Z01 | 0.031 | -0.000 | -0.015 | -0.031 | -0.062 |
| OR | 0.017 | -0.025 | -0.047 | -0.068 | -0.110 |

## By asset class (N / expectancy)

| Variant | FX | Gold | ETF |
|---|---|---|---|
| PA0 | 133 / 0.108 | 25 / 0.240 | 15 / -0.365 |
| PA0_strict3 | 57 / 0.096 | 14 / 0.092 | 7 / -0.310 |
| GR0 | 308 / -0.035 | 65 / -0.049 | 75 / 0.194 |
| GR0_halfbar | 43 / 0.008 | 11 / 0.452 | 10 / 0.493 |
| GR0_adx25 | 257 / -0.025 | 54 / -0.154 | 60 / 0.226 |
| GB0 | 58 / -0.025 | 11 / -0.666 | 15 / -0.203 |
| GB0_adx25 | 58 / -0.025 | 11 / -0.666 | 15 / -0.203 |
| SIMPLE | 648 / -0.022 | 127 / 0.016 | 124 / 0.168 |
| Z01 | 1497 / -0.020 | 308 / 0.055 | 447 / 0.029 |
| OR | 427 / -0.041 | 79 / -0.078 | 94 / 0.088 |

## Baselines

| Strategy | Actual mean R | Random mean | Random 5-95% | P(random >= actual) |
|---|---|---|---|---|
| PA0 | 0.086 | -0.063 | [-0.245, 0.122] | 0.098 |
| GR0 | 0.001 | -0.056 | [-0.179, 0.079] | 0.220 |
| GB0 | -0.141 | -0.028 | [-0.317, 0.292] | 0.725 |

## Pairwise comparisons (block bootstrap, mean R difference)

| Comparison | Diff | 95% CI | P(diff<=0) |
|---|---|---|---|
| PA0_strict3_vs_PA0 | -0.028 | [-0.398, 0.388] | 0.580 |
| GR0_halfbar_vs_GR0 | 0.159 | [-0.228, 0.573] | 0.224 |
| GR0_adx25_vs_GR0 | -0.004 | [-0.269, 0.250] | 0.502 |
| GB0_adx25_vs_GB0 | 0.000 | [-0.431, 0.465] | 0.482 |
| PA0_vs_Z01 | 0.086 | [-0.136, 0.310] | 0.233 |
| GR0_vs_SIMPLE | -0.008 | [-0.225, 0.198] | 0.522 |

## Exploratory sweeps (N / expectancy)

| Strategy | Param | Value | N | Expectancy |
|---|---|---|---|---|
| GB0 | max_hold | 12 | 85 | -0.151 |
| GB0 | max_hold | 40 | 84 | -0.168 |
| GB0 | rr_min | 1.2 | 115 | -0.151 |
| GB0 | rr_min | 2.0 | 50 | -0.030 |
| GB0 | rr_min | 2.5 | 32 | -0.212 |
| GR0 | max_hold | 12 | 450 | -0.012 |
| GR0 | max_hold | 40 | 444 | 0.028 |
| GR0 | rr_min | 1.2 | 575 | -0.017 |
| GR0 | rr_min | 2.0 | 304 | 0.016 |
| GR0 | rr_min | 2.5 | 205 | 0.132 |
| OR | max_hold | 12 | 604 | -0.042 |
| OR | max_hold | 40 | 589 | -0.019 |
| OR | rr_min | 1.2 | 763 | -0.039 |
| OR | rr_min | 2.0 | 396 | -0.010 |
| OR | rr_min | 2.5 | 263 | 0.071 |
| PA0 | max_hold | 12 | 173 | 0.038 |
| PA0 | max_hold | 40 | 172 | 0.086 |
| PA0 | rr_min | 1.2 | 241 | 0.077 |
| PA0 | rr_min | 2.0 | 93 | 0.058 |
| PA0 | rr_min | 2.5 | 50 | 0.030 |

## Stratified by ADX regime (trend>=25)

- PA0: {'range': {'N': 127, 'exp': 0.02721857381986287}, 'trend': {'N': 46, 'exp': 0.24938388563579356}}
- GR0: {'range': {'N': 305, 'exp': -0.030370680427201938}, 'trend': {'N': 143, 'exp': 0.06865870959346175}}
- GB0: {'range': {'N': 63, 'exp': -0.1334755095628901}, 'trend': {'N': 21, 'exp': -0.1628615992698997}}
- OR: {'range': {'N': 423, 'exp': -0.05850820586007818}, 'trend': {'N': 177, 'exp': 0.05369871094806299}}

## Stratified by Volatility regime

- PA0: {'high': {'N': 31, 'exp': 0.1999516658776926}, 'low': {'N': 97, 'exp': 0.13457442753540502}, 'mid': {'N': 45, 'exp': -0.0960845221949704}}
- GR0: {'high': {'N': 107, 'exp': -0.2709682887643408}, 'low': {'N': 204, 'exp': 0.16028827355339645}, 'mid': {'N': 137, 'exp': -0.022993160332408502}}
- GB0: {'high': {'N': 20, 'exp': -0.28652111991995044}, 'low': {'N': 45, 'exp': 0.1206009793971584}, 'mid': {'N': 19, 'exp': -0.6066143348212154}}
- OR: {'high': {'N': 137, 'exp': -0.17091908390866029}, 'low': {'N': 292, 'exp': 0.10513089872271954}, 'mid': {'N': 171, 'exp': -0.13173454486873434}}

## Stratified by Direction

- PA0: {'L': {'N': 92, 'exp': 0.152791287831193}, 'S': {'N': 81, 'exp': 0.010760730048139962}}
- GR0: {'L': {'N': 262, 'exp': -0.03257327766000019}, 'S': {'N': 186, 'exp': 0.04886740155101333}}
- GB0: {'L': {'N': 55, 'exp': 0.024719536555325765}, 'S': {'N': 29, 'exp': -0.45478017923009945}}
- OR: {'L': {'N': 352, 'exp': -0.0490894685670632}, 'S': {'N': 248, 'exp': 0.008206426187904545}}

## Skipped plans (reasons)

- PA0: {'rr_below_min': 779, 'overlap_open_position': 20, 'no_fill': 31, 'open_at_end': 1, 'etf_short_not_allowed': 87}
- PA0_strict3: {'overlap_open_position': 6, 'rr_below_min': 243, 'no_fill': 13, 'open_at_end': 1, 'etf_short_not_allowed': 27}
- GR0: {'rr_below_min': 1626, 'overlap_open_position': 154, 'etf_short_not_allowed': 245}
- GR0_halfbar: {'rr_below_min': 374, 'overlap_open_position': 3, 'etf_short_not_allowed': 52}
- GR0_adx25: {'rr_below_min': 1533, 'overlap_open_position': 116, 'etf_short_not_allowed': 230}
- GB0: {'rr_below_min': 456, 'overlap_open_position': 13, 'etf_short_not_allowed': 48}
- GB0_adx25: {'rr_below_min': 456, 'overlap_open_position': 13, 'etf_short_not_allowed': 48}
- SIMPLE: {'overlap_open_position': 429, 'rr_below_min': 2010, 'etf_short_not_allowed': 404}
- Z01: {'overlap_open_position': 1850, 'no_fill': 952, 'invalid_fill': 12, 'open_at_end': 5, 'etf_short_not_allowed': 574}
- OR: {'overlap_open_position': 292, 'rr_below_min': 2861, 'no_fill': 31, 'open_at_end': 1, 'etf_short_not_allowed': 380}
