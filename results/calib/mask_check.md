# Forecast-law check with artificial gaps (change 2)

Generated 2026-11-27 20:13 by src/calib/mask_check.py; threshold = site median peak stage; gap length drawn from [2, 4, 8, 16, 32] h.

## Gap placed random (missing at random)

Windows without a visible exceedance after masking: 6837; reached c while hidden: 736 (10.76%); mean q: 3.73%.

| Gamma | cleared | P(E given clear) | abstained | P(E given abstain) |
|---|---|---|---|---|
| 1 | 5981 | 6.50% | 698 | 38.25% |
| 1.5 | 5882 | 6.14% | 797 | 37.01% |
| 2 | 5812 | 5.90% | 867 | 36.10% |
| 3 | 5713 | 5.53% | 966 | 35.20% |
| 5 | 5595 | 5.04% | 1084 | 34.50% |
| 10 | 5428 | 4.53% | 1251 | 32.77% |

| q bin | windows | mean q | observed share reaching c |
|---|---|---|---|
| 0-0.001 | 5090 | 0.003% | 3.38% |
| 0.001-0.01 | 492 | 0.408% | 22.15% |
| 0.01-0.05 | 399 | 2.514% | 27.07% |
| 0.05-0.2 | 427 | 10.703% | 36.53% |
| 0.2-0.5 | 271 | 33.479% | 40.96% |
| 0.5-1 | 158 | 67.397% | 50.63% |

## Gap placed at max (adverse: hides the maximum)

Windows without a visible exceedance after masking: 8589; reached c while hidden: 2488 (28.97%); mean q: 9.05%.

| Gamma | cleared | P(E given clear) | abstained | P(E given abstain) |
|---|---|---|---|---|
| 1 | 6818 | 20.09% | 1124 | 52.49% |
| 1.5 | 6639 | 19.40% | 1303 | 51.57% |
| 2 | 6520 | 19.02% | 1422 | 50.63% |
| 3 | 6346 | 18.48% | 1596 | 49.31% |
| 5 | 6141 | 17.96% | 1801 | 47.58% |
| 10 | 5888 | 17.14% | 2054 | 46.30% |

| q bin | windows | mean q | observed share reaching c |
|---|---|---|---|
| 0-0.001 | 5310 | 0.006% | 15.08% |
| 0.001-0.01 | 822 | 0.400% | 36.37% |
| 0.01-0.05 | 686 | 2.568% | 39.36% |
| 0.05-0.2 | 630 | 10.960% | 50.00% |
| 0.2-0.5 | 494 | 33.339% | 55.67% |
| 0.5-1 | 647 | 80.731% | 81.61% |

