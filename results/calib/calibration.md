# Calibration of the certifiable-silence theory (Part B, docs/CALIBRATION_REPLAY_PROTOCOL.md)

Generated 2026-11-27 20:09 by src/calib/calibrate.py.

## 1-2. Selection ratio Gamma and hazard eta (K1, non-ice peaks)

| Stratum | P(dark, peak) | P(dark, control) | odds ratio (lower bound on Gamma) | 95% CI | eta_excess |
|---|---|---|---|---|---|
| All | 4.13% | 3.55% | 1.17 | 1.07-1.27 | 0.58% |
| Top-3 | 7.60% | 4.27% | 1.84 | 1.57-2.13 | 3.33% |

eta_total, eta_excess and eta_miss with intervals: results/k1/k1_decision.md.

## 3. Time above the alarm threshold (site median peak stage), complete peak windows that reach it

Windows: 6962; hours above threshold within the 48 h window: median 14.2, mean 20.4, IQR 3.5-39.8; share truncated at 48 h: 18.5%. An alarm window of 6 h is shorter than 66% of these exceedances.

## 4. Harvest on flood days (Paper 6 MIDC irradiance; gauges within 150 km)

Flood days: 176 (stations: ULL 45, UOSMRL 38, UNLV 37, BMS 31, UAT 17, NELHA 8).

- Insolation on the peak day relative to calm days of the same month: 0.85 (95% CI 0.79-0.90; n = 176).
- Insolation on the mean of the 3 days before the peak relative to calm days of the same month: 0.88 (95% CI 0.84-0.92; n = 175).
- Share of flood days with less than half the calm-day insolation: 22%.

## 5. Trace-driven node: alarm loss P(L) (hourly steps, 6 h alarm window, one attempt per hour until acknowledged)

Harvest scaled so the station-year mean is 24 units per day at scale 1 (energy-neutral at one report per hour). P(L) = mean over onsets of (1 - rho)^attempts, attempts limited by energy along the all-fail path.

### Onset time: 18 UTC (protocol)

| Policy | K | scale | P(L) flood, rho 0.5 / 0.7 / 0.9 | P(L) control, rho 0.7 | flood onsets with < 6 attempts |
|---|---|---|---|---|---|
| greedy routine | 6 | 0.5 | 0.5816 / 0.5365 / 0.5085 | 0.3590 | 95.4% |
| greedy routine | 6 | 1.0 | 0.3354 / 0.2941 / 0.2784 | 0.1513 | 81.1% |
| greedy routine | 6 | 2.0 | 0.1912 / 0.1557 / 0.1455 | 0.0671 | 66.3% |
| greedy routine | 24 | 0.5 | 0.5711 / 0.5282 / 0.4986 | 0.3557 | 80.6% |
| greedy routine | 24 | 1.0 | 0.2963 / 0.2722 / 0.2614 | 0.1385 | 39.4% |
| greedy routine | 24 | 2.0 | 0.1318 / 0.1105 / 0.1047 | 0.0593 | 18.9% |
| greedy routine | 72 | 0.5 | 0.5577 / 0.5152 / 0.4866 | 0.3516 | 79.4% |
| greedy routine | 72 | 1.0 | 0.2399 / 0.2196 / 0.2134 | 0.1362 | 30.9% |
| greedy routine | 72 | 2.0 | 0.0965 / 0.0789 / 0.0754 | 0.0562 | 11.4% |
| reserve r = 3 | 6 | 0.5 | 0.0922 / 0.0180 / 0.0006 | 0.0137 | 94.9% |
| reserve r = 3 | 6 | 1.0 | 0.0715 / 0.0129 / 0.0004 | 0.0089 | 81.1% |
| reserve r = 3 | 6 | 2.0 | 0.0533 / 0.0086 / 0.0003 | 0.0056 | 66.3% |
| reserve r = 3 | 24 | 0.5 | 0.0751 / 0.0145 / 0.0005 | 0.0099 | 64.0% |
| reserve r = 3 | 24 | 1.0 | 0.0463 / 0.0079 / 0.0003 | 0.0043 | 33.1% |
| reserve r = 3 | 24 | 2.0 | 0.0298 / 0.0040 / 0.0001 | 0.0023 | 15.4% |
| reserve r = 3 | 72 | 0.5 | 0.0738 / 0.0142 / 0.0005 | 0.0098 | 62.9% |
| reserve r = 3 | 72 | 1.0 | 0.0399 / 0.0064 / 0.0002 | 0.0043 | 25.1% |
| reserve r = 3 | 72 | 2.0 | 0.0249 / 0.0029 / 0.0001 | 0.0022 | 9.1% |
| pi_A (no routine) | 6 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 6 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 6 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |

### Onset time: all hours (sensitivity, change 1)

| Policy | K | scale | P(L) flood, rho 0.5 / 0.7 / 0.9 | P(L) control, rho 0.7 | flood onsets with < 6 attempts |
|---|---|---|---|---|---|
| greedy routine | 6 | 0.5 | 0.5039 / 0.4493 / 0.4146 | 0.3675 | 82.1% |
| greedy routine | 6 | 1.0 | 0.3860 / 0.3330 / 0.3021 | 0.2685 | 71.0% |
| greedy routine | 6 | 2.0 | 0.3118 / 0.2600 / 0.2319 | 0.2154 | 63.5% |
| greedy routine | 24 | 0.5 | 0.4772 / 0.4233 / 0.3891 | 0.3333 | 78.5% |
| greedy routine | 24 | 1.0 | 0.2494 / 0.2163 / 0.2005 | 0.1316 | 40.1% |
| greedy routine | 24 | 2.0 | 0.1320 / 0.1089 / 0.1015 | 0.0643 | 19.4% |
| greedy routine | 72 | 0.5 | 0.4678 / 0.4143 / 0.3806 | 0.3292 | 77.3% |
| greedy routine | 72 | 1.0 | 0.2054 / 0.1777 / 0.1659 | 0.1245 | 30.2% |
| greedy routine | 72 | 2.0 | 0.0952 / 0.0768 / 0.0729 | 0.0599 | 11.6% |
| reserve r = 3 | 6 | 0.5 | 0.0717 / 0.0135 / 0.0005 | 0.0119 | 66.3% |
| reserve r = 3 | 6 | 1.0 | 0.0632 / 0.0116 / 0.0004 | 0.0103 | 56.8% |
| reserve r = 3 | 6 | 2.0 | 0.0571 / 0.0102 / 0.0003 | 0.0093 | 50.4% |
| reserve r = 3 | 24 | 0.5 | 0.0639 / 0.0117 / 0.0004 | 0.0093 | 58.2% |
| reserve r = 3 | 24 | 1.0 | 0.0407 / 0.0064 / 0.0002 | 0.0042 | 29.8% |
| reserve r = 3 | 24 | 2.0 | 0.0286 / 0.0037 / 0.0001 | 0.0024 | 15.1% |
| reserve r = 3 | 72 | 0.5 | 0.0629 / 0.0114 / 0.0004 | 0.0092 | 57.2% |
| reserve r = 3 | 72 | 1.0 | 0.0358 / 0.0054 / 0.0002 | 0.0039 | 23.5% |
| reserve r = 3 | 72 | 2.0 | 0.0243 / 0.0027 / 0.0001 | 0.0023 | 9.4% |
| pi_A (no routine) | 6 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 6 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 6 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 24 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 0.5 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 1.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |
| pi_A (no routine) | 72 | 2.0 | 0.0156 / 0.0007 / 0.0000 | 0.0007 | 0.0% |

## 6. Certificate: beta = eta + P(L) and the understatement factor (P(L) + eta) / P(L), rho = 0.7, onset 18 UTC, scale 1

| Policy, K | P(L) | eta_total all | eta_total top-3 | eta_excess all | eta_excess top-3 | eta_miss all | eta_miss top-3 |
|---|---|---|---|---|---|---|---|
| greedy routine, K = 6 | 0.2941 | 33.54%, 1.1x | 37.01%, 1.3x | 29.99%, 1.0x | 32.74%, 1.1x | 30.63%, 1.0x | 31.49%, 1.1x |
| greedy routine, K = 24 | 0.2722 | 31.35%, 1.2x | 34.82%, 1.3x | 27.80%, 1.0x | 30.55%, 1.1x | 28.44%, 1.0x | 29.30%, 1.1x |
| greedy routine, K = 72 | 0.2196 | 26.09%, 1.2x | 29.56%, 1.3x | 22.54%, 1.0x | 25.29%, 1.2x | 23.18%, 1.1x | 24.04%, 1.1x |
| reserve r = 3, K = 6 | 0.0129 | 5.42%, 4.2x | 8.89%, 6.9x | 1.87%, 1.4x | 4.62%, 3.6x | 2.51%, 1.9x | 3.37%, 2.6x |
| reserve r = 3, K = 24 | 0.0079 | 4.92%, 6.2x | 8.39%, 10.7x | 1.37%, 1.7x | 4.12%, 5.2x | 2.01%, 2.6x | 2.87%, 3.6x |
| reserve r = 3, K = 72 | 0.0064 | 4.77%, 7.4x | 8.24%, 12.8x | 1.22%, 1.9x | 3.97%, 6.2x | 1.86%, 2.9x | 2.72%, 4.2x |
| pi_A (no routine), K = 6 | 0.0007 | 4.20%, 57.7x | 7.67%, 105.3x | 0.65%, 9.0x | 3.40%, 46.7x | 1.29%, 17.7x | 2.15%, 29.5x |
| pi_A (no routine), K = 24 | 0.0007 | 4.20%, 57.7x | 7.67%, 105.3x | 0.65%, 9.0x | 3.40%, 46.7x | 1.29%, 17.7x | 2.15%, 29.5x |
| pi_A (no routine), K = 72 | 0.0007 | 4.20%, 57.7x | 7.67%, 105.3x | 0.65%, 9.0x | 3.40%, 46.7x | 1.29%, 17.7x | 2.15%, 29.5x |

eta values from results/k1/k1_decision.md (point estimates).

