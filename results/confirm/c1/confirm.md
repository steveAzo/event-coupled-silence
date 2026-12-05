# Frozen replay confirmation, mode c1

Generated 2026-11-30 22:10 by src/confirm/confirm_replay.py from frozen\holdout_c1_sample.csv. Peaks in sample: 17644; analysed: 17510; exclusions: {'no file': 0, 'empty': 119, 'interval>60 min': 0, 'no control data': 10, 'peak date unknown': 5}; non-ice: 14935.

Dark windows without an observed exceedance: 233 (floods 62); complete windows without one: 6154 (floods 25).

| Receiver | cleared | floods cleared | P(flood given clear) | one-sided 95% bounds (lower, upper) | abstained |
|---|---|---|---|---|---|
| R0 MAR imputation | 233 | 62 | 26.61% | 21.88%, 31.79% | 0 |
| R1 raw, Gamma 1 | 143 | 23 | 16.08% | 11.25%, 22.01% | 51 |
| Calibrated, Gamma 1 | 83 | 3 | 3.61% | 0.99%, 9.08% | 112 |
| Calibrated, Gamma 1.5 | 50 | 0 | 0.00% | 0.00%, 5.82% | 145 |
| Calibrated, Gamma 2 | 50 | 0 | 0.00% | 0.00%, 5.82% | 145 |
| Calibrated, Gamma 3 | 50 | 0 | 0.00% | 0.00%, 5.82% | 145 |
| Calibrated, Gamma 5 | 48 | 0 | 0.00% | 0.00%, 6.05% | 147 |
| Calibrated, Gamma 10 | 36 | 0 | 0.00% | 0.00%, 7.98% | 159 |

## Pre-registered decisions (docs/REPLAY_FREEZE.md)

- H1 (primary): calibrated rule, Gamma = 2: P(flood given clear) <= 5% and one-sided 95% upper bound <= 10%: PASS.
- H2: MAR imputation fails, lower 95% bound of P(flood given clear) > 5%: PASS.
- H3: K1 replication in the top-3 stratum (kappa >= 1.5, lower bound > 1): kappa 1.90 (95% CI 1.65-2.22): PASS; all non-ice kappa 1.22 (1.10-1.35) reported.

