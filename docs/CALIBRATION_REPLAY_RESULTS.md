# Calibration and replay: results (2026-11-27)

Protocol: docs/CALIBRATION_REPLAY_PROTOCOL.md (fixed before any output; changes 1-3 made after seeing output are marked). Full tables: results/calib/replay.md, mask_check.md, calibrated_replay.md, calibration.md.

## 1. Receiver side: real USGS blackouts

Sample: 14,164 comparable non-ice peak windows at 1,103 gauges; alarm threshold c = the gauge's median annual peak stage; truth = the published peak stage reaches c.

- Blackouts hide floods. Among 242 dark windows whose record never shows the threshold, 49 (20.2%, 95% CI 15.0-25.9%) were floods. Among 6,104 complete windows that never show it, 0.28% (0.10-0.51%) were, which is disagreement between the record and the peak file. A dark record that looks quiet is about 70 times more likely to hide a flood than a complete one.
- MAR imputation (interpolate, then threshold) clears all 242 and misses all 49 floods.
- The three-way rule with a raw random-walk forecast (Part A as fixed in advance) cuts the misses to 20 (Gamma = 1) and 13 (Gamma = 10), but its realised P(flood | clear), 10.7-13.9%, stays well above the nominal 5% at every Gamma.
- Why (change 2, artificial gaps in complete records): the raw forecast is miscalibrated even when gaps are missing at random (windows with raw q below 0.1%, mean 0.003%, reached c in 3.4% of cases). Under the same rule, the realised P(flood | clear) was 6.5% for random gaps, 13.4% for real blackouts and 20.1% for gaps that hide the maximum. Real blackouts sit between random and adverse gaps; the odds ratio of real against random, odds(13.4%)/odds(6.5%) = 2.2, is close to the K1 top-3 odds ratio of darkness, 1.84 (1.57-2.13). The selection is about the size K1 measured; the forecast law was the failure, and multiplying a near-zero forecast by Gamma cannot repair it.
- Calibrated forecast plus K1-calibrated Gamma (change 3; forecast recalibrated on artificial random gaps, cross-fitted over two folds of sites):

| Gamma | dark windows cleared | floods among them | abstained | P(flood given abstain) |
|---|---|---|---|---|
| 1 (known mechanism) | 90 | 3 (3.3%) | 108 | 31.5% |
| 2 (K1 value, rounded up) | 64 | 0 (95% upper bound 4.7%, rule of three) | 134 | 27.6% |
| 10 | 36 | 0 | 162 | 22.8% |

  With Gamma = 2 the receiver clears 64 of the 242 quiet-looking blackouts with no flood among them, sends 134 to other evidence (neighbouring gauges, radar, a field check; 28% of these were floods) and alerts on the other 44. The known-mechanism receiver (Gamma = 1) clears more windows but lets 3 floods through. The certificate holds on real blackouts only when both pieces are calibrated: the forecast law outside the blackouts and the selection strength from K1.

## 2. Node side: calibration of the theory

- Gamma: the odds ratio of darkness, peak against control, is 1.17 (1.07-1.27) overall and 1.84 (1.57-2.13) for the three largest peaks per gauge; this is the data-based lower bound on the selection ratio.
- eta: total 4.1% (largest floods 7.6%), excess 0.6% (3.3%), peak missed 1.2% (2.1%).
- Event duration: complete windows that reach the threshold stay above it for a median of 14 h (IQR 3.5-40 h, 18.5% for the whole 48 h); a 6 h alarm window is shorter than 66% of exceedances.
- Harvest on flood days (Paper 6 irradiance, six NREL stations, 176 flood days at gauges within 150 km): insolation is 0.85 (0.79-0.90) of calm days of the same month on the peak day and 0.88 (0.84-0.92) over the three days before; 22% of flood days get less than half the calm-day insolation.
- Trace-driven node (hourly steps, energy-neutral at one report per hour, 6 h alarm window, rho = 0.7 in events, onset 18:00 UTC):

| Policy | P(L), flood onsets (K = 6 / 24 / 72) | P(L), calm control onsets (K = 24) |
|---|---|---|
| Greedy routine reporting | 29.4% / 27.2% / 22.0% | 13.9% |
| Routine only above a 3-unit reserve | 1.3% / 0.8% / 0.6% | 0.4% |
| pi_A (alarms only) | 0.07% | 0.07% |

  Storm weather doubles the alarm loss of a greedy node (27.2% against 13.9% on calm days, K = 24), although insolation falls by only 15%: the battery is low at onset because cloudy days cluster before floods. A 3-unit reserve removes almost all of it (Theorem 1 and the reserve structure of Theorem 3 predict a small price). Averaged over all onset hours (change 1) the pattern is the same (greedy 21.6%, reserve 0.6%, K = 24).
- Certificate (Theorem 2(a), (d)): with a reserve node (P(L) = 0.8%, K = 24), beta = eta + P(L) is 1.4% to 8.4% depending on the eta source, and a receiver that assumes a known mechanism understates its miss risk by 1.7 to 10.7 times; for pi_A the factor is 9 to 105. On a greedy node the hazard is a small addition (factor 1.0-1.3): eta matters exactly when the node is well designed, which is the paradox of good design measured on real traces.

## 3. Reading for the paper

1. The measurement and the theory meet in the replay: K1's odds ratio (about 1.8-2) is the selection strength real blackouts show against random gaps (2.2), and with that Gamma the certified rule holds on real blackouts (0 of 64 cleared windows were floods), where MAR imputation misses all 49 hidden floods.
2. The certificate needs a forecast law calibrated outside the blackouts; with a naive forecast no Gamma rescues it. This turns the caveat of sketch Sec 1 into a measured requirement.
3. Node side: storm weather doubles a greedy node's alarm loss on real irradiance traces; a small reserve removes it; once the node is good, the field hazard eta dominates and a known-mechanism receiver overstates its own safety by up to two orders of magnitude.

Limits: change 3 and the artificial-gap diagnostic were added after seeing output; 64 cleared windows is a small sample (upper 95% bound 4.7%); the truth is the peak file, which itself disagrees with complete records in 0.28% of windows; rho during events is assumed (0.5-0.9), not measured; harvest is irradiance scaled to an energy-neutral node, not measured node energy.
