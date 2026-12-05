# Replay with a calibrated forecast law (change 3)

Generated 2026-11-27 20:35 by src/calib/calibrated_replay.py. Calibration: artificial MAR gaps (3 per complete peak window, lengths [2, 3, 4, 6, 8, 12, 16, 24, 32] h), observed rates by raw-q bin x gap class (<= 4 h, <= 12 h, > 12 h), cross-fitted over two folds of sites. alpha = 0.05.

## Calibration table (both folds pooled, for reading only)

| raw q bin | gap <= 4 h | 4-12 h | > 12 h |
|---|---|---|---|
| 0-1e-06 | 0.09% (n = 5408) | 0.87% (n = 4276) | 3.52% (n = 2729) |
| 1e-06-0.0001 | 3.64% (n = 220) | 6.47% (n = 680) | 17.13% (n = 823) |
| 0.0001-0.001 | 3.23% (n = 124) | 10.00% (n = 380) | 23.64% (n = 664) |
| 0.001-0.01 | 4.63% (n = 108) | 11.58% (n = 380) | 26.67% (n = 986) |
| 0.01-0.05 | 4.94% (n = 81) | 16.23% (n = 265) | 33.99% (n = 915) |
| 0.05-0.2 | 7.89% (n = 76) | 17.14% (n = 245) | 35.71% (n = 773) |
| 0.2-0.5 | 12.50% (n = 56) | 25.47% (n = 161) | 44.08% (n = 515) |
| 0.5-1 | 37.50% (n = 32) | 41.59% (n = 113) | 55.59% (n = 340) |

## Real dark windows without an observed exceedance, all peaks: 242 (floods: 49)

| Gamma | cleared | P(E given clear) (95% CI) | abstained | P(E given abstain) | floods cleared |
|---|---|---|---|---|---|
| 1 | 90 | 3.33% (0.00%-7.41%) | 108 | 31.48% | 3 |
| 1.5 | 76 | 2.63% (0.00%-6.49%) | 122 | 28.69% | 2 |
| 2 | 64 | 0.00% (0.00%-0.00%) | 134 | 27.61% | 0 |
| 3 | 58 | 0.00% (0.00%-0.00%) | 140 | 26.43% | 0 |
| 5 | 57 | 0.00% (0.00%-0.00%) | 141 | 26.24% | 0 |
| 10 | 36 | 0.00% (0.00%-0.00%) | 162 | 22.84% | 0 |

## Real dark windows without an observed exceedance, other than top-3 peaks: 222 (floods: 29)

| Gamma | cleared | P(E given clear) (95% CI) | abstained | P(E given abstain) | floods cleared |
|---|---|---|---|---|---|
| 1 | 88 | 1.14% (0.00%-3.80%) | 95 | 22.11% | 1 |
| 1.5 | 75 | 1.33% (0.00%-4.41%) | 108 | 19.44% | 1 |
| 2 | 64 | 0.00% (0.00%-0.00%) | 119 | 18.49% | 0 |
| 3 | 58 | 0.00% (0.00%-0.00%) | 125 | 17.60% | 0 |
| 5 | 57 | 0.00% (0.00%-0.00%) | 126 | 17.46% | 0 |
| 10 | 36 | 0.00% (0.00%-0.00%) | 147 | 14.97% | 0 |

