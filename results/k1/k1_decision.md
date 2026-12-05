# K1 decision, sensitivity analyses and theory calibration

Generated 2026-11-27 19:43 by src/k1/secondary.py from results/k1/peaks.csv. Peaks cached: 17722 of 17722. Primary analysis: results/k1/summary.md.

## 1. Decision rule

| Stratum | Peaks | kappa | 95% CI | meets kappa >= 1.5 and lower bound > 1 |
|---|---|---|---|---|
| All non-ice (primary) | 14949 | 1.16 | 1.07-1.27 | no |
| Top-3 peaks of each site (pre-named) | 3077 | 1.78 | 1.54-2.03 | yes |
| Gulf and Atlantic states (pre-named) | 5268 | 1.25 | 1.09-1.44 | no |

Verdict by the protocol rule: PASS.

## 2. Sensitivity analyses (added after an interim look; secondary)

- A, flagged values (ESTIMATED, EQUIP, FORCEINTERPOLATION) treated as missing: kappa = 1.21 (95% CI 1.11-1.32), 14949 non-ice peaks.
- B, dark time (share of the 48 h covered by gaps >= 2 h): peak windows 1.62%, control windows 1.81%, ratio 0.89 (95% CI 0.78-1.02).

## 3. eta for the theory (Theorem 2: worst-case alarm loss = eta + P(L))

| Quantity | All non-ice peaks | 95% CI | Top-3 peaks | 95% CI |
|---|---|---|---|---|
| eta_total, P(dark at peak) | 4.13% | 3.71%-4.59% | 7.60% | 6.59%-8.60% |
| eta_excess, P(dark at peak) - P(dark in control) | 0.58% | 0.24%-0.93% | 3.33% | 2.47%-4.26% |
| eta_miss, peak stage missed by > 0.10 ft | 1.22% | 0.98%-1.50% | 2.08% | 1.56%-2.68% |

eta_total by mechanism (non-ice peaks): failure/other 2.80% (418 peaks); dark from window start 1.14% (171 peaks); saturation 0.19% (29 peaks)

## 4. Calibration of the certificate

| eta source | eta | P(L) = 1%: beta, factor | P(L) = 5%: beta, factor |
|---|---|---|---|
| eta_total (all) | 4.13% | 5.13%, 5.1x | 9.13%, 1.8x |
| eta_total (top-3) | 7.60% | 8.60%, 8.6x | 12.60%, 2.5x |
| eta_excess (all) | 0.58% | 1.58%, 1.6x | 5.58%, 1.1x |
| eta_excess (top-3) | 3.33% | 4.33%, 4.3x | 8.33%, 1.7x |
| eta_miss (all) | 1.22% | 2.22%, 2.2x | 6.22%, 1.2x |
| eta_miss (top-3) | 2.08% | 3.08%, 3.1x | 7.08%, 1.4x |

Reading: beta is the worst-case share of onsets whose alarm is lost; the factor is how much a receiver that assumes a known loss mechanism (eta = 0) understates the odds of a missed event (Theorem 2(d)).

