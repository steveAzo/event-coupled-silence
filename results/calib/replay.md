# Receiver replay on real USGS blackouts (Part A, docs/CALIBRATION_REPLAY_PROTOCOL.md)

Generated 2026-11-27 20:09 by src/calib/replay.py. alpha = 0.05, beta = 0.5; primary Gamma = 2. Sites with >= 5 comparable non-ice peaks: 1103.

## Threshold median, all peaks

Windows: 14164; flood (E = 1): 7363; dark: 595; dark without an observed exceedance: 242 (of which E = 1: 49).

Reference, complete windows without an observed exceedance: 6104 windows, P(E | no alert) = 0.28% (95% CI 0.10%-0.51%); this is record-versus-peak-file disagreement, not blackouts.

| Receiver | Dark windows cleared | P(E given clear) (95% CI) | Abstained | P(E given abstain) | Floods missed (E = 1 cleared) |
|---|---|---|---|---|---|
| R0 MAR imputation | 242 | 20.25% (14.96%-25.85%) | 0 | n/a | 49 |
| Three-way, Gamma = 1 (R1) | 149 | 13.42% (7.59%-19.74%) | 50 | 36.00% | 20 |
| Three-way, Gamma = 1.5 | 140 | 13.57% (7.46%-20.00%) | 59 | 32.20% | 19 |
| Three-way, Gamma = 2 (R2) | 137 | 13.87% (7.58%-20.44%) | 62 | 30.65% | 19 |
| Three-way, Gamma = 3 | 131 | 12.98% (6.72%-19.57%) | 68 | 30.88% | 17 |
| Three-way, Gamma = 5 | 127 | 12.60% (6.36%-18.94%) | 72 | 30.56% | 16 |
| Three-way, Gamma = 10 | 121 | 10.74% (4.81%-17.50%) | 78 | 32.05% | 13 |

## Threshold median, top-3 peaks

Windows: 2910; flood (E = 1): 2910; dark: 225; dark without an observed exceedance: 20 (of which E = 1: 20).

Reference, complete windows without an observed exceedance: 10 windows, P(E | no alert) = 100.00% (95% CI 100.00%-100.00%); this is record-versus-peak-file disagreement, not blackouts.

| Receiver | Dark windows cleared | P(E given clear) (95% CI) | Abstained | P(E given abstain) | Floods missed (E = 1 cleared) |
|---|---|---|---|---|---|
| R0 MAR imputation | 20 | 100.00% (100.00%-100.00%) | 0 | n/a | 20 |
| Three-way, Gamma = 1 (R1) | 7 | 100.00% (100.00%-100.00%) | 9 | 100.00% | 7 |
| Three-way, Gamma = 1.5 | 6 | 100.00% (100.00%-100.00%) | 10 | 100.00% | 6 |
| Three-way, Gamma = 2 (R2) | 6 | 100.00% (100.00%-100.00%) | 10 | 100.00% | 6 |
| Three-way, Gamma = 3 | 6 | 100.00% (100.00%-100.00%) | 10 | 100.00% | 6 |
| Three-way, Gamma = 5 | 5 | 100.00% (100.00%-100.00%) | 11 | 100.00% | 5 |
| Three-way, Gamma = 10 | 3 | 100.00% (100.00%-100.00%) | 13 | 100.00% | 3 |

## Threshold p67, all peaks

Windows: 14164; flood (E = 1): 5522; dark: 595; dark without an observed exceedance: 311 (of which E = 1: 47).

Reference, complete windows without an observed exceedance: 8002 windows, P(E | no alert) = 0.24% (95% CI 0.11%-0.39%); this is record-versus-peak-file disagreement, not blackouts.

| Receiver | Dark windows cleared | P(E given clear) (95% CI) | Abstained | P(E given abstain) | Floods missed (E = 1 cleared) |
|---|---|---|---|---|---|
| R0 MAR imputation | 311 | 15.11% (11.01%-19.38%) | 0 | n/a | 47 |
| Three-way, Gamma = 1 (R1) | 217 | 9.68% (5.56%-13.97%) | 54 | 33.33% | 21 |
| Three-way, Gamma = 1.5 | 215 | 9.77% (5.58%-14.14%) | 56 | 32.14% | 21 |
| Three-way, Gamma = 2 (R2) | 210 | 9.52% (5.39%-13.89%) | 61 | 31.15% | 20 |
| Three-way, Gamma = 3 | 204 | 9.80% (5.53%-14.21%) | 67 | 28.36% | 20 |
| Three-way, Gamma = 5 | 197 | 9.64% (5.37%-14.15%) | 74 | 27.03% | 19 |
| Three-way, Gamma = 10 | 187 | 8.56% (4.49%-12.95%) | 84 | 27.38% | 16 |

## Threshold p67, top-3 peaks

Windows: 2910; flood (E = 1): 2851; dark: 225; dark without an observed exceedance: 28 (of which E = 1: 23).

Reference, complete windows without an observed exceedance: 59 windows, P(E | no alert) = 22.03% (95% CI 10.53%-34.92%); this is record-versus-peak-file disagreement, not blackouts.

| Receiver | Dark windows cleared | P(E given clear) (95% CI) | Abstained | P(E given abstain) | Floods missed (E = 1 cleared) |
|---|---|---|---|---|---|
| R0 MAR imputation | 28 | 82.14% (67.86%-96.43%) | 0 | n/a | 23 |
| Three-way, Gamma = 1 (R1) | 11 | 81.82% (55.56%-100.00%) | 12 | 83.33% | 9 |
| Three-way, Gamma = 1.5 | 11 | 81.82% (55.56%-100.00%) | 12 | 83.33% | 9 |
| Three-way, Gamma = 2 (R2) | 10 | 80.00% (53.33%-100.00%) | 13 | 84.62% | 8 |
| Three-way, Gamma = 3 | 9 | 88.89% (63.64%-100.00%) | 14 | 78.57% | 8 |
| Three-way, Gamma = 5 | 9 | 88.89% (63.64%-100.00%) | 14 | 78.57% | 8 |
| Three-way, Gamma = 10 | 8 | 87.50% (60.00%-100.00%) | 15 | 80.00% | 7 |

sigma per sqrt(hour), median over windows: 0.242 ft (IQR 0.091-0.480).

