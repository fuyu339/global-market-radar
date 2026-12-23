# Backtest report (oos)

Run at (UTC): 2026-12-23T08:48:17.522318+00:00
Split: train <= 2019-12-13, valid <= 2023-04-07 | THIS RUN = OOS ONLY
Results are net of the spec's trial cost assumptions; conservative same-bar path (stop first).
All figures here are EXPLORATORY unless listed under 'Hypotheses'.

## Strategy summary (R = net result / planned risk)

| Variant | N | N_eff | Win% | AvgWin | AvgLoss | Expectancy | 95% CI | PF | CumR | MaxDD(R) | Opt.Exp | Amb.bars% | Hold |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PA0 | 53 | 39 | 35.8 | 1.646 | -1.002 | -0.052 | [-0.379, 0.301] | 0.92 | -2.8 | 10.8 | -0.052 | 0.0 | 6.4 |
| PA0_strict3 | 22 | 18 | 36.4 | 1.684 | -0.954 | 0.005 | [-0.390, 0.459] | 1.01 | 0.1 | 7.0 | 0.005 | 0.0 | 5.7 |
| GR0 | 147 | 67 | 27.9 | 2.372 | -1.035 | -0.085 | [-0.414, 0.274] | 0.89 | -12.5 | 33.2 | -0.055 | 0.7 | 5.4 |
| GR0_halfbar | 22 | 19 | 31.8 | 1.885 | -0.977 | -0.066 | [-0.494, 0.290] | 0.90 | -1.5 | 8.0 | -0.066 | 0.0 | 5.9 |
| GR0_adx25 | 120 | 64 | 26.7 | 2.360 | -1.032 | -0.128 | [-0.469, 0.210] | 0.83 | -15.3 | 29.1 | -0.091 | 0.8 | 5.1 |
| GB0 | 30 | 25 | 33.3 | 1.620 | -1.000 | -0.127 | [-0.588, 0.392] | 0.81 | -3.8 | 11.3 | -0.127 | 0.0 | 5.8 |
| GB0_adx25 | 30 | 25 | 33.3 | 1.620 | -1.000 | -0.127 | [-0.588, 0.392] | 0.81 | -3.8 | 11.3 | -0.127 | 0.0 | 5.8 |
| SIMPLE | 268 | 86 | 26.5 | 2.897 | -1.039 | 0.004 | [-0.238, 0.258] | 1.00 | 1.0 | 37.7 | 0.020 | 0.4 | 4.4 |
| Z01 | 652 | 169 | 50.3 | 0.920 | -1.002 | -0.035 | [-0.109, 0.037] | 0.93 | -22.9 | 33.8 | -0.021 | 0.8 | 4.4 |
| OR | 198 | 79 | 28.8 | 2.131 | -1.036 | -0.124 | [-0.392, 0.133] | 0.83 | -24.6 | 44.0 | -0.102 | 0.5 | 5.4 |

## Cost stress (expectancy in R)

| Variant | C0 zero | C1 base | C2 x1.5 | C3 x2 | C4 x3 |
|---|---|---|---|---|---|
| PA0 | -0.010 | -0.052 | -0.073 | -0.094 | -0.137 |
| PA0_strict3 | 0.047 | 0.005 | -0.016 | -0.037 | -0.079 |
| GR0 | -0.029 | -0.085 | -0.112 | -0.140 | -0.195 |
| GR0_halfbar | -0.014 | -0.066 | -0.093 | -0.119 | -0.172 |
| GR0_adx25 | -0.069 | -0.128 | -0.157 | -0.187 | -0.245 |
| GB0 | -0.086 | -0.127 | -0.147 | -0.168 | -0.209 |
| GB0_adx25 | -0.086 | -0.127 | -0.147 | -0.168 | -0.209 |
| SIMPLE | 0.070 | 0.004 | -0.030 | -0.063 | -0.130 |
| Z01 | 0.002 | -0.035 | -0.054 | -0.072 | -0.110 |
| OR | -0.072 | -0.124 | -0.151 | -0.177 | -0.229 |

## By asset class (N / expectancy)

| Variant | FX | Gold | ETF |
|---|---|---|---|
| PA0 | 37 / 0.071 | 7 / -0.119 | 9 / -0.507 |
| PA0_strict3 | 17 / -0.013 | 2 / 0.405 | 3 / -0.160 |
| GR0 | 100 / -0.045 | 18 / -0.363 | 29 / -0.048 |
| GR0_halfbar | 16 / 0.218 | 2 / -1.000 | 4 / -0.738 |
| GR0_adx25 | 83 / -0.108 | 15 / -0.517 | 22 / 0.065 |
| GB0 | 23 / -0.215 | 4 / 0.395 | 3 / -0.145 |
| GB0_adx25 | 23 / -0.215 | 4 / 0.395 | 3 / -0.145 |
| SIMPLE | 192 / 0.022 | 27 / 0.293 | 49 / -0.229 |
| Z01 | 406 / -0.083 | 74 / 0.146 | 172 / 0.001 |
| OR | 140 / -0.058 | 21 / -0.315 | 37 / -0.269 |

## Baselines

| Strategy | Actual mean R | Random mean | Random 5-95% | P(random >= actual) |
|---|---|---|---|---|
| PA0 | -0.052 | 0.054 | [-0.286, 0.409] | 0.687 |
| GR0 | -0.085 | -0.039 | [-0.360, 0.342] | 0.549 |
| GB0 | -0.127 | -0.002 | [-0.464, 0.502] | 0.653 |

## Pairwise comparisons (block bootstrap, mean R difference)

| Comparison | Diff | 95% CI | P(diff<=0) |
|---|---|---|---|
| PA0_strict3_vs_PA0 | 0.057 | [-0.466, 0.612] | 0.452 |
| GR0_halfbar_vs_GR0 | 0.018 | [-0.558, 0.555] | 0.460 |
| GR0_adx25_vs_GR0 | -0.043 | [-0.567, 0.438] | 0.570 |
| GB0_adx25_vs_GB0 | 0.000 | [-0.679, 0.766] | 0.492 |
| PA0_vs_Z01 | -0.017 | [-0.364, 0.337] | 0.549 |
| GR0_vs_SIMPLE | -0.088 | [-0.495, 0.322] | 0.668 |

## Exploratory sweeps (N / expectancy)

| Strategy | Param | Value | N | Expectancy |
|---|---|---|---|---|
| GB0 | max_hold | 12 | 30 | -0.070 |
| GB0 | max_hold | 40 | 30 | -0.074 |
| GB0 | rr_min | 1.2 | 35 | -0.121 |
| GB0 | rr_min | 2.0 | 18 | -0.000 |
| GB0 | rr_min | 2.5 | 10 | -0.133 |
| GR0 | max_hold | 12 | 151 | -0.116 |
| GR0 | max_hold | 40 | 145 | -0.083 |
| GR0 | rr_min | 1.2 | 181 | -0.044 |
| GR0 | rr_min | 2.0 | 103 | 0.076 |
| GR0 | rr_min | 2.5 | 68 | 0.061 |
| OR | max_hold | 12 | 203 | -0.159 |
| OR | max_hold | 40 | 194 | -0.107 |
| OR | rr_min | 1.2 | 233 | -0.121 |
| OR | rr_min | 2.0 | 133 | -0.063 |
| OR | rr_min | 2.5 | 90 | -0.116 |
| PA0 | max_hold | 12 | 53 | -0.046 |
| PA0 | max_hold | 40 | 52 | 0.003 |
| PA0 | rr_min | 1.2 | 69 | -0.122 |
| PA0 | rr_min | 2.0 | 28 | -0.557 |
| PA0 | rr_min | 2.5 | 19 | -0.729 |

## Stratified by ADX regime (trend>=25)

- PA0: {'range': {'N': 36, 'exp': -0.30899105974543933}, 'trend': {'N': 17, 'exp': 0.4912385631618564}}
- GR0: {'range': {'N': 99, 'exp': -0.15163659784346817}, 'trend': {'N': 48, 'exp': 0.05301549926960871}}
- GB0: {'range': {'N': 18, 'exp': 0.13965213485282346}, 'trend': {'N': 12, 'exp': -0.5262692599139739}}
- OR: {'range': {'N': 134, 'exp': -0.17590968852600042}, 'trend': {'N': 64, 'exp': -0.01652515220482965}}

## Stratified by Volatility regime

- PA0: {'high': {'N': 17, 'exp': 0.017394657621500928}, 'low': {'N': 24, 'exp': 0.14341100081865987}, 'mid': {'N': 12, 'exp': -0.5425163146914674}}
- GR0: {'high': {'N': 39, 'exp': 0.08281310350084703}, 'low': {'N': 68, 'exp': -0.04886127914955017}, 'mid': {'N': 40, 'exp': -0.3093605818981439}}
- GB0: {'high': {'N': 9, 'exp': -0.23814620292455324}, 'low': {'N': 13, 'exp': 0.2839963979781406}, 'mid': {'N': 8, 'exp': -0.668766254876464}}
- OR: {'high': {'N': 53, 'exp': -0.04088962958703699}, 'low': {'N': 91, 'exp': 0.014780435233726383}, 'mid': {'N': 54, 'exp': -0.4408773563286907}}

## Stratified by Direction

- PA0: {'L': {'N': 32, 'exp': 0.05421164679749187}, 'S': {'N': 21, 'exp': -0.21463787021923808}}
- GR0: {'L': {'N': 96, 'exp': -0.03179646891186785}, 'S': {'N': 51, 'exp': -0.18460427854946695}}
- GB0: {'L': {'N': 14, 'exp': -0.11109918155875118}, 'S': {'N': 16, 'exp': -0.14038150936214672}}
- OR: {'L': {'N': 124, 'exp': -0.13669339959534058}, 'S': {'N': 74, 'exp': -0.10377738451041796}}

## Skipped plans (reasons)

- PA0: {'rr_below_min': 991, 'overlap_open_position': 26, 'no_fill': 41, 'etf_short_not_allowed': 132}
- PA0_strict3: {'overlap_open_position': 7, 'rr_below_min': 305, 'no_fill': 20, 'etf_short_not_allowed': 37}
- GR0: {'rr_below_min': 2150, 'overlap_open_position': 206, 'open_at_end': 2, 'etf_short_not_allowed': 336}
- GR0_halfbar: {'rr_below_min': 517, 'overlap_open_position': 3, 'etf_short_not_allowed': 71}
- GR0_adx25: {'rr_below_min': 2041, 'overlap_open_position': 149, 'open_at_end': 2, 'etf_short_not_allowed': 316}
- GB0: {'rr_below_min': 588, 'overlap_open_position': 18, 'etf_short_not_allowed': 86}
- GB0_adx25: {'rr_below_min': 588, 'overlap_open_position': 18, 'etf_short_not_allowed': 86}
- SIMPLE: {'overlap_open_position': 573, 'rr_below_min': 2678, 'open_at_end': 2, 'etf_short_not_allowed': 561}
- Z01: {'overlap_open_position': 2282, 'no_fill': 1207, 'invalid_fill': 21, 'open_at_end': 1, 'etf_short_not_allowed': 834}
- OR: {'overlap_open_position': 387, 'rr_below_min': 3729, 'no_fill': 41, 'open_at_end': 2, 'etf_short_not_allowed': 554}

## HYPOTHESES (confirmatory, Holm alpha=0.05, one-sided)

| H | p | Holm threshold | Reject H0? |
|---|---|---|---|
| H1 | 0.5490 | 0.0125 | False |
| H2 | 0.6800 | 0.0250 | False |
| H3 | 0.6905 | 0.0500 | False |
| H4 | 0.5695 | 0.0167 | False |
| H5 | 0.5415 | 0.0100 | False |

H5 best single = PA0; non-inferiority margin 0.05R.
