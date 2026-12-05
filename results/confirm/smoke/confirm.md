# Frozen replay confirmation, mode smoke

Generated 2026-11-28 19:07 by src/confirm/confirm_replay.py from data\k1\sample.csv. Peaks in sample: 17724; analysed: 17598; exclusions: {'no file': 0, 'empty': 95, 'interval>60 min': 0, 'no control data': 22, 'peak date unknown': 9}; non-ice: 14949.

Dark windows without an observed exceedance: 242 (floods 49); complete windows without one: 6104 (floods 17).

| Receiver | cleared | floods cleared | P(flood given clear) | one-sided 95% bounds (lower, upper) | abstained |
|---|---|---|---|---|---|
| R0 MAR imputation | 242 | 49 | 20.25% | 16.08%, 24.97% | 0 |
| R1 raw, Gamma 1 | 149 | 20 | 13.42% | 9.08%, 18.90% | 50 |
| Calibrated, Gamma 1 | 90 | 3 | 3.33% | 0.91%, 8.39% | 108 |
| Calibrated, Gamma 1.5 | 59 | 0 | 0.00% | 0.00%, 4.95% | 139 |
| Calibrated, Gamma 2 | 59 | 0 | 0.00% | 0.00%, 4.95% | 139 |
| Calibrated, Gamma 3 | 57 | 0 | 0.00% | 0.00%, 5.12% | 141 |
| Calibrated, Gamma 5 | 57 | 0 | 0.00% | 0.00%, 5.12% | 141 |
| Calibrated, Gamma 10 | 37 | 0 | 0.00% | 0.00%, 7.78% | 161 |

## Pre-registered decisions (docs/REPLAY_FREEZE.md)

- H1 (primary): calibrated rule, Gamma = 2: P(flood given clear) <= 5% and one-sided 95% upper bound <= 10%: PASS.
- H2: MAR imputation fails, lower 95% bound of P(flood given clear) > 5%: PASS.
- H3: K1 replication in the top-3 stratum (kappa >= 1.5, lower bound > 1): kappa 1.78 (95% CI 1.54-2.03): PASS; all non-ice kappa 1.16 (1.07-1.27) reported.

