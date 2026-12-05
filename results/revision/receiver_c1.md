# Revision checks on the receiver, sample c1

Generated 2026-12-05 21:21 by src/revision/receiver_checks.py (post hoc; the frozen files are unchanged).

Comparable non-ice peak windows at gauges with >= 5 of them: 14115 at 1095 gauges; floods (E = 1): 7324; dark: 523.

## 1. Selection ratio on the receiver's scale, P(dark | E = 1) / P(dark | E = 0)

| Windows | n | P(dark, E = 1) | P(dark, E = 0) | ratio (95% CI) | Mantel-Haenszel within gauges (95% CI) |
|---|---|---|---|---|---|
| All | 14115 | 4.66% | 2.68% | 1.74 (1.46-2.09) | 1.74 (1.46-2.09) |
| Top-3 peaks | 2879 | flood windows 2879, non-flood 0: ratio undefined | - | - | - |
| Other peaks | 11236 | 3.10% | 2.68% | 1.16 (0.93-1.41) | 1.17 (0.94-1.43) |

## 2. Calibration uncertainty: cells at their one-sided 95% upper bound

Dark windows without an observed exceedance: 233 (floods 62).

| Rule | Gamma | cleared | floods cleared | upper 95% bound | abstained |
|---|---|---|---|---|---|
| Frozen table (smoothed rates) | 1 | 83 | 3 | 9.08% | 112 |
| Frozen table (smoothed rates) | 2 | 50 | 0 | 5.82% | 145 |
| Frozen table (smoothed rates) | 3 | 50 | 0 | 5.82% | 145 |
| Cell upper bounds | 1 | 76 | 3 | 9.89% | 118 |
| Cell upper bounds | 2 | 50 | 0 | 5.82% | 144 |
| Cell upper bounds | 3 | 50 | 0 | 5.82% | 144 |
| Cell upper bounds, gaps combined by Boole's bound | 1 | 76 | 3 | 9.89% | 117 |
| Cell upper bounds, gaps combined by Boole's bound | 2 | 50 | 0 | 5.82% | 143 |
| Cell upper bounds, gaps combined by Boole's bound | 3 | 50 | 0 | 5.82% | 143 |

Windows with the same clear/not-clear decision at Gamma = 2: frozen vs upper bounds 233/233; frozen vs upper bounds with Boole's bound 233/233. Cleared windows with more than one gap (frozen, Gamma 2): 9.

Cells whose smoothed rate admits clearing at Gamma = 2 (q <= 0.0256): 0,0: 5/5408, rate 0.102%, upper 0.194%; 0,1: 37/4276, rate 0.877%, upper 1.137%

## 3. Frozen calibration table scored on artificial random gaps of sample c1 (out of sample)

Gaps: 20423; observed crossings 1961 (9.60%); predicted 10.30%.

### By cell (raw-forecast bin x gap length)

| Cell | n | predicted (frozen) | observed | 95% interval (exact) |
|---|---|---|---|---|
| 0-1e-06, <=4 h | 5387 | 0.10% | 0.22% | 0.12%-0.39% |
| 0-1e-06, 4-12 h | 4255 | 0.88% | 0.42% | 0.25%-0.67% |
| 0-1e-06, >12 h | 2694 | 3.53% | 2.93% | 2.33%-3.64% |
| 1e-06-0.0001, <=4 h | 189 | 3.85% | 1.59% | 0.33%-4.57% |
| 1e-06-0.0001, 4-12 h | 701 | 6.53% | 6.70% | 4.97%-8.82% |
| 1e-06-0.0001, >12 h | 858 | 17.17% | 16.55% | 14.12%-19.21% |
| 0.0001-0.001, <=4 h | 105 | 3.60% | 1.90% | 0.23%-6.71% |
| 0.0001-0.001, 4-12 h | 387 | 10.10% | 10.08% | 7.26%-13.52% |
| 0.0001-0.001, >12 h | 720 | 23.68% | 22.78% | 19.76%-26.02% |
| 0.001-0.01, <=4 h | 131 | 5.05% | 4.58% | 1.70%-9.70% |
| 0.001-0.01, 4-12 h | 365 | 11.68% | 10.41% | 7.47%-14.01% |
| 0.001-0.01, >12 h | 956 | 26.70% | 27.82% | 25.00%-30.78% |
| 0.01-0.05, <=4 h | 79 | 5.49% | 2.53% | 0.31%-8.85% |
| 0.01-0.05, 4-12 h | 247 | 16.35% | 15.38% | 11.12%-20.50% |
| 0.01-0.05, >12 h | 896 | 34.01% | 31.36% | 28.33%-34.51% |
| 0.05-0.2, <=4 h | 91 | 8.44% | 8.79% | 3.87%-16.59% |
| 0.05-0.2, 4-12 h | 247 | 17.28% | 19.43% | 14.69%-24.93% |
| 0.05-0.2, >12 h | 793 | 35.72% | 34.55% | 31.24%-37.98% |
| 0.2-0.5, <=4 h | 70 | 13.16% | 4.29% | 0.89%-12.02% |
| 0.2-0.5, 4-12 h | 183 | 25.62% | 21.86% | 16.10%-28.55% |
| 0.2-0.5, >12 h | 477 | 44.09% | 42.98% | 38.49%-47.56% |
| 0.5-1, <=4 h | 55 | 37.88% | 18.18% | 9.08%-30.90% |
| 0.5-1, 4-12 h | 155 | 41.67% | 38.71% | 31.00%-46.86% |
| 0.5-1, >12 h | 382 | 55.69% | 46.07% | 40.99%-51.22% |

### By subgroup

| Subgroup | gaps | predicted | observed | observed/predicted | clearing region (q <= threshold): gaps, observed, exact upper 95% |
|---|---|---|---|---|---|
| All | 20423 | 10.30% | 9.60% | 0.93 | 9642, 0.31%, 0.42% |
| Gulf and Atlantic states | 8798 | 10.76% | 9.43% | 0.88 | 4060, 0.17%, 0.32% |
| Other states | 11045 | 9.86% | 9.69% | 0.98 | 5307, 0.41%, 0.59% |
| Winter (DJF) | 3896 | 10.75% | 8.60% | 0.80 | 1791, 0.11%, 0.35% |
| Spring (MAM) | 7773 | 9.63% | 7.72% | 0.80 | 3800, 0.11%, 0.24% |
| Summer (JJA) | 5473 | 10.29% | 10.87% | 1.06 | 2574, 0.58%, 0.90% |
| Autumn (SON) | 3281 | 11.39% | 13.14% | 1.15 | 1477, 0.61%, 1.06% |
| Drainage, lower third | 6392 | 12.83% | 14.63% | 1.14 | 2591, 0.46%, 0.75% |
| Drainage, middle third | 6419 | 10.18% | 9.24% | 0.91 | 3049, 0.16%, 0.34% |
| Drainage, upper third | 6411 | 7.98% | 5.19% | 0.65 | 3413, 0.35%, 0.57% |
| Top-3 peaks | 448 | 28.44% | 95.31% | 3.35 | 14, 28.57%, 54.00% |
| Other peaks | 19975 | 9.89% | 7.68% | 0.78 | 9628, 0.27%, 0.37% |
| Gap <= 4 h | 6107 | 1.07% | 0.75% | 0.71 | 5387, 0.22%, 0.36% |
| Gap 4-12 h | 6540 | 5.50% | 5.02% | 0.91 | 4255, 0.42%, 0.63% |
| Gap > 12 h | 7776 | 21.60% | 20.41% | 0.95 | 0 |

