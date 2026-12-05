# Revision checks on the receiver, sample k1

Generated 2026-12-05 21:39 by src/revision/receiver_checks.py (post hoc; the frozen files are unchanged).

Comparable non-ice peak windows at gauges with >= 5 of them: 14164 at 1103 gauges; floods (E = 1): 7363; dark: 595.

## 1. Selection ratio on the receiver's scale, P(dark | E = 1) / P(dark | E = 0)

| Windows | n | P(dark, E = 1) | P(dark, E = 0) | ratio (95% CI) | Mantel-Haenszel within gauges (95% CI) |
|---|---|---|---|---|---|
| All | 14164 | 5.23% | 3.09% | 1.69 (1.46-2.01) | 1.69 (1.45-2.00) |
| Top-3 peaks | 2910 | flood windows 2910, non-flood 0: ratio undefined | - | - | - |
| Other peaks | 11254 | 3.59% | 3.09% | 1.16 (0.95-1.42) | 1.22 (1.00-1.49) |

## 2. Calibration uncertainty: cells at their one-sided 95% upper bound

Dark windows without an observed exceedance: 242 (floods 49).

| Rule | Gamma | cleared | floods cleared | upper 95% bound | abstained |
|---|---|---|---|---|---|
| Frozen table (smoothed rates) | 1 | 90 | 3 | 8.39% | 108 |
| Frozen table (smoothed rates) | 2 | 59 | 0 | 4.95% | 139 |
| Frozen table (smoothed rates) | 3 | 57 | 0 | 5.12% | 141 |
| Cell upper bounds | 1 | 82 | 3 | 9.18% | 113 |
| Cell upper bounds | 2 | 58 | 0 | 5.03% | 137 |
| Cell upper bounds | 3 | 57 | 0 | 5.12% | 138 |
| Cell upper bounds, gaps combined by Boole's bound | 1 | 82 | 3 | 9.18% | 112 |
| Cell upper bounds, gaps combined by Boole's bound | 2 | 58 | 0 | 5.03% | 136 |
| Cell upper bounds, gaps combined by Boole's bound | 3 | 57 | 0 | 5.12% | 137 |

Windows with the same clear/not-clear decision at Gamma = 2: frozen vs upper bounds 241/242; frozen vs upper bounds with Boole's bound 241/242. Cleared windows with more than one gap (frozen, Gamma 2): 14.

Cells whose smoothed rate admits clearing at Gamma = 2 (q <= 0.0256): 0,0: 5/5408, rate 0.102%, upper 0.194%; 0,1: 37/4276, rate 0.877%, upper 1.137%

## 3. Frozen calibration table scored on artificial random gaps of sample k1 (in sample: the table was fitted on this sample)

Gaps: 20328; observed crossings 2025 (9.96%); predicted 10.16%.

### By cell (raw-forecast bin x gap length)

| Cell | n | predicted (frozen) | observed | 95% interval (exact) |
|---|---|---|---|---|
| 0-1e-06, <=4 h | 5353 | 0.10% | 0.22% | 0.12%-0.39% |
| 0-1e-06, 4-12 h | 4311 | 0.88% | 0.77% | 0.53%-1.07% |
| 0-1e-06, >12 h | 2717 | 3.53% | 3.53% | 2.87%-4.30% |
| 1e-06-0.0001, <=4 h | 212 | 3.85% | 3.77% | 1.64%-7.30% |
| 1e-06-0.0001, 4-12 h | 694 | 6.53% | 5.76% | 4.15%-7.77% |
| 1e-06-0.0001, >12 h | 857 | 17.17% | 14.59% | 12.29%-17.13% |
| 0.0001-0.001, <=4 h | 99 | 3.60% | 6.06% | 2.26%-12.73% |
| 0.0001-0.001, 4-12 h | 368 | 10.10% | 8.42% | 5.80%-11.74% |
| 0.0001-0.001, >12 h | 676 | 23.68% | 20.12% | 17.16%-23.34% |
| 0.001-0.01, <=4 h | 118 | 5.05% | 5.93% | 2.42%-11.84% |
| 0.001-0.01, 4-12 h | 361 | 11.68% | 12.19% | 9.00%-16.02% |
| 0.001-0.01, >12 h | 996 | 26.70% | 29.32% | 26.50%-32.25% |
| 0.01-0.05, <=4 h | 83 | 5.49% | 6.02% | 1.98%-13.50% |
| 0.01-0.05, 4-12 h | 238 | 16.35% | 10.08% | 6.57%-14.63% |
| 0.01-0.05, >12 h | 891 | 34.01% | 32.55% | 29.48%-35.73% |
| 0.05-0.2, <=4 h | 84 | 8.44% | 3.57% | 0.74%-10.08% |
| 0.05-0.2, 4-12 h | 253 | 17.28% | 16.21% | 11.89%-21.34% |
| 0.05-0.2, >12 h | 776 | 35.72% | 37.89% | 34.46%-41.40% |
| 0.2-0.5, <=4 h | 62 | 13.16% | 16.13% | 8.02%-27.67% |
| 0.2-0.5, 4-12 h | 164 | 25.62% | 25.00% | 18.58%-32.35% |
| 0.2-0.5, >12 h | 535 | 44.09% | 40.56% | 36.37%-44.86% |
| 0.5-1, <=4 h | 28 | 37.88% | 32.14% | 15.88%-52.35% |
| 0.5-1, 4-12 h | 93 | 41.67% | 53.76% | 43.12%-64.16% |
| 0.5-1, >12 h | 359 | 55.82% | 58.77% | 53.49%-63.91% |

### By subgroup

| Subgroup | gaps | predicted | observed | observed/predicted | clearing region (q <= threshold): gaps, observed, exact upper 95% |
|---|---|---|---|---|---|
| All | 20328 | 10.16% | 9.96% | 0.98 | 9664, 0.47%, 0.60% |
| Gulf and Atlantic states | 7419 | 10.55% | 10.72% | 1.02 | 3448, 0.26%, 0.46% |
| Other states | 12382 | 9.87% | 9.51% | 0.96 | 5982, 0.57%, 0.76% |
| Winter (DJF) | 3816 | 10.73% | 10.46% | 0.97 | 1736, 0.06%, 0.27% |
| Spring (MAM) | 7878 | 9.35% | 6.93% | 0.74 | 3937, 0.15%, 0.30% |
| Summer (JJA) | 5308 | 10.36% | 12.34% | 1.19 | 2475, 0.93%, 1.31% |
| Autumn (SON) | 3326 | 11.11% | 12.78% | 1.15 | 1516, 0.99%, 1.52% |
| Drainage, lower third | 6357 | 13.14% | 15.53% | 1.18 | 2614, 0.92%, 1.29% |
| Drainage, middle third | 6354 | 10.19% | 9.11% | 0.89 | 3002, 0.30%, 0.52% |
| Drainage, upper third | 6368 | 7.09% | 5.26% | 0.74 | 3442, 0.23%, 0.42% |
| Top-3 peaks | 462 | 27.94% | 93.51% | 3.35 | 28, 35.71%, 53.00% |
| Other peaks | 19866 | 9.75% | 8.02% | 0.82 | 9636, 0.36%, 0.48% |
| Gap <= 4 h | 6039 | 0.89% | 0.99% | 1.12 | 5353, 0.22%, 0.36% |
| Gap 4-12 h | 6482 | 5.03% | 4.69% | 0.93 | 4311, 0.77%, 1.02% |
| Gap > 12 h | 7807 | 21.59% | 21.28% | 0.99 | 0 |

