# Location types 2-7 on D1 (confirm)

Run at (UTC): 2026-12-25T12:38:18.844012+00:00
Split: train <= 2019-12-13, valid <= 2023-04-07 | CONFIRMATION RUN
edge = P(+1 ATR first) - P(-1 ATR first) over 10 D1 bars. Control: random bars, same instrument/year.

| Type | N | N_eff | edge | ctrl edge (p95) | p(ctrl>=) | dir.acc | ctrl | p | MFE-MAE |
|---|---|---|---|---|---|---|---|---|---|
| T2_role_reversal | 399 | 135 | 0.015 | -0.006 (0.078) | 0.345 | 0.501 | 0.498 | 0.479 | 0.069 |
| T2_role_reversal support/long | 196 | 94 | 0.020 | -0.008 (0.112) | 0.333 | 0.510 | 0.501 | 0.409 | 0.522 |
| T2_role_reversal resistance/short | 203 | 94 | 0.010 | -0.005 (0.113) | 0.408 | 0.493 | 0.497 | 0.582 | -0.368 |
| T3_trendline | 521 | 166 | -0.075 | -0.005 (0.067) | 0.956 | 0.482 | 0.499 | 0.798 | -0.092 |
| T3_trendline support/long | 266 | 125 | -0.019 | -0.005 (0.098) | 0.601 | 0.489 | 0.497 | 0.627 | 0.188 |
| T3_trendline resistance/short | 255 | 118 | -0.133 | -0.002 (0.102) | 0.988 | 0.475 | 0.499 | 0.806 | -0.383 |
| T4_density | 474 | 165 | 0.030 | -0.004 (0.072) | 0.238 | 0.500 | 0.498 | 0.459 | 0.042 |
| T4_density support/long | 257 | 131 | 0.062 | -0.003 (0.093) | 0.132 | 0.486 | 0.498 | 0.674 | 0.213 |
| T4_density resistance/short | 217 | 109 | -0.009 | -0.005 (0.101) | 0.547 | 0.516 | 0.500 | 0.358 | -0.160 |
| T5_impulse_origin | 443 | 160 | -0.014 | -0.005 (0.074) | 0.585 | 0.492 | 0.500 | 0.629 | -0.064 |
| T5_impulse_origin support/long | 217 | 125 | 0.018 | -0.005 (0.106) | 0.357 | 0.521 | 0.498 | 0.264 | 0.140 |
| T5_impulse_origin resistance/short | 226 | 114 | -0.044 | -0.005 (0.102) | 0.746 | 0.465 | 0.497 | 0.842 | -0.260 |
| T7_gap | 128 | 47 | 0.109 | -0.004 (0.133) | 0.094 | 0.547 | 0.494 | 0.132 | 1.080 |
| T7_gap support/long | 73 | 40 | 0.260 | 0.005 (0.192) | 0.010 | 0.658 | 0.490 | 0.003 | 2.499 |
| T7_gap resistance/short | 55 | 36 | -0.091 | -0.001 (0.218) | 0.774 | 0.400 | 0.494 | 0.923 | -0.804 |
| D1 zone touches WITH fib confluence | 50 | 38 | -0.120 | | | 0.440 | | | -0.490 |
| D1 zone touches WITHOUT fib confluence | 664 | 158 | -0.077 | | | 0.470 | | | -0.111 |

## T6 Fibonacci confluence increment: edge(with) - edge(without)

diff = -0.043, 95% CI [-0.306, 0.224], p(diff<=0) = 0.645

## Holm (alpha 0.05) over six tests (N_eff < 30 counts as p = 1)

- T2_role_reversal: p=0.3450 threshold=0.0125 N_eff=135 reject=False
- T3_trendline: p=0.9560 threshold=0.0500 N_eff=166 reject=False
- T4_density: p=0.2380 threshold=0.0100 N_eff=165 reject=False
- T5_impulse_origin: p=0.5850 threshold=0.0167 N_eff=160 reject=False
- T6: p=0.6455 threshold=0.0250 N_eff=None reject=False
- T7_gap: p=0.0940 threshold=0.0083 N_eff=47 reject=False
