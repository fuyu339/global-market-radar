# Multi-timeframe reaction study v2 (confirm)

Run at (UTC): 2026-12-24T12:08:59.402323+00:00
Split: train <= 2019-12-13, valid <= 2023-04-07 | CONFIRMATION RUN (bars after valid_end)
edge = P(+1 ATR first) - P(-1 ATR first) over 10 D1 bars; control = random bars, same instrument/year.

| Group | N | N_eff | edge | ctrl edge (p95) | p(ctrl>=) | dir.acc | ctrl | p | MFE-MAE | target reach |
|---|---|---|---|---|---|---|---|---|---|---|
| W1/MN zones, stars>=3.5 (M1) | 325 | 107 | -0.046 | -0.004 (0.083) | 0.792 | 0.492 | 0.499 | 0.624 | -0.207 | 0.321 |
| W1 only | 187 | 85 | -0.123 | -0.005 (0.112) | 0.949 | 0.465 | 0.498 | 0.844 | -0.352 | 0.359 |
| MN only | 138 | 60 | 0.058 | -0.007 (0.123) | 0.230 | 0.529 | 0.498 | 0.238 | -0.010 | 0.253 |
| stars 3.5 | 62 | 53 | 0.145 | -0.004 (0.194) | 0.125 | 0.613 | 0.501 | 0.051 | 0.075 | 0.359 |
| stars 4.0 | 62 | 44 | -0.113 | -0.001 (0.210) | 0.823 | 0.516 | 0.496 | 0.418 | 0.275 | 0.356 |
| stars >=4.5 | 201 | 75 | -0.085 | -0.006 (0.100) | 0.863 | 0.448 | 0.498 | 0.939 | -0.443 | 0.301 |
| support (up) | 157 | 69 | 0.051 | -0.005 (0.127) | 0.239 | 0.516 | 0.501 | 0.390 | 0.276 | 0.298 |
| resistance (down) | 168 | 76 | -0.137 | -0.006 (0.119) | 0.961 | 0.470 | 0.500 | 0.801 | -0.659 | 0.345 |
| FX | 207 | 40 | 0.005 | -0.006 (0.106) | 0.464 | 0.517 | 0.501 | 0.351 | 0.230 | 0.323 |
| Gold | 16 | 13 | -0.250 | - (-) | - | 0.438 | - | - | -0.744 | 0.462 |
| ETF | 102 | 54 | -0.118 | -0.005 (0.157) | 0.886 | 0.451 | 0.497 | 0.832 | -1.010 | 0.283 |
| D1 first touches overlapping W1/MN>=3.5 | 365 | 100 | -0.055 | -0.001 (0.082) | 0.868 | 0.466 | 0.499 | 0.910 | -0.016 | 0.443 |
| D1 first touches NOT overlapping | 349 | 140 | -0.106 | -0.008 (0.072) | 0.980 | 0.470 | 0.499 | 0.872 | -0.264 | 0.458 |

## M2 (confluence increment): edge(overlap) - edge(no overlap)

diff = 0.051, 95% CI [-0.093, 0.183], p(diff<=0) = 0.242

## Holm (alpha 0.05) over M1-M4

M1: high-timeframe reaction > control; M2: confluence increment > 0; M3: edge BELOW control (continuation through zone); M4: confluence increment < 0.

- M1: p=0.7920 threshold=0.0500 reject=False
- M2: p=0.2425 threshold=0.0167 reject=False
- M3: p=0.2180 threshold=0.0125 reject=False
- M4: p=0.7575 threshold=0.0250 reject=False
