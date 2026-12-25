# Location types 2-7 on D1 (sealed)

Run at (UTC): 2026-12-25T12:36:55.903531+00:00
Split: train <= 2019-12-13, valid <= 2023-04-07 | development
edge = P(+1 ATR first) - P(-1 ATR first) over 10 D1 bars. Control: random bars, same instrument/year.

| Type | N | N_eff | edge | ctrl edge (p95) | p(ctrl>=) | dir.acc | ctrl | p | MFE-MAE |
|---|---|---|---|---|---|---|---|---|---|
| T2_role_reversal | 1217 | 427 | -0.040 | -0.007 (0.041) | 0.870 | 0.498 | 0.499 | 0.540 | 0.117 |
| T2_role_reversal support/long | 604 | 310 | -0.065 | -0.007 (0.056) | 0.935 | 0.497 | 0.498 | 0.543 | 0.046 |
| T2_role_reversal resistance/short | 613 | 306 | -0.016 | -0.007 (0.055) | 0.601 | 0.499 | 0.500 | 0.525 | 0.188 |
| T3_trendline | 1757 | 503 | -0.038 | -0.008 (0.031) | 0.909 | 0.482 | 0.499 | 0.928 | 0.050 |
| T3_trendline support/long | 921 | 412 | 0.008 | -0.008 (0.045) | 0.350 | 0.514 | 0.500 | 0.211 | 0.153 |
| T3_trendline resistance/short | 836 | 389 | -0.087 | -0.009 (0.050) | 0.988 | 0.447 | 0.499 | 0.996 | -0.063 |
| T4_density | 1486 | 482 | 0.012 | -0.008 (0.036) | 0.213 | 0.509 | 0.498 | 0.210 | 0.049 |
| T4_density support/long | 841 | 401 | 0.048 | -0.009 (0.045) | 0.044 | 0.536 | 0.499 | 0.011 | 0.010 |
| T4_density resistance/short | 645 | 345 | -0.034 | -0.008 (0.056) | 0.736 | 0.473 | 0.499 | 0.913 | 0.099 |
| T5_impulse_origin | 1413 | 457 | -0.008 | -0.008 (0.034) | 0.515 | 0.493 | 0.499 | 0.709 | -0.110 |
| T5_impulse_origin support/long | 726 | 353 | -0.039 | -0.007 (0.052) | 0.807 | 0.497 | 0.500 | 0.567 | -0.179 |
| T5_impulse_origin resistance/short | 687 | 348 | 0.025 | -0.006 (0.057) | 0.211 | 0.488 | 0.499 | 0.741 | -0.036 |
| T7_gap | 272 | 116 | 0.018 | -0.003 (0.096) | 0.375 | 0.515 | 0.496 | 0.285 | 0.154 |
| T7_gap support/long | 146 | 95 | 0.048 | -0.005 (0.137) | 0.251 | 0.589 | 0.497 | 0.014 | 0.409 |
| T7_gap resistance/short | 126 | 82 | -0.016 | -0.008 (0.127) | 0.542 | 0.429 | 0.495 | 0.943 | -0.141 |
| D1 zone touches WITH fib confluence | 181 | 143 | 0.017 | | | 0.492 | | | -0.012 |
| D1 zone touches WITHOUT fib confluence | 2115 | 492 | -0.042 | | | 0.483 | | | -0.092 |

## T6 Fibonacci confluence increment: edge(with) - edge(without)

diff = 0.058, 95% CI [-0.099, 0.212], p(diff<=0) = 0.232
