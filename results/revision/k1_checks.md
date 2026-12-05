# Revision checks on the measurement (K1)

Generated 2026-12-05 21:39 by src/revision/k1_checks.py (post hoc).

## 1. Sample flow

- Frame gauges (at least five frame peaks): 9049.
- Sample: 1200 gauges, 17724 peak rows (17722 unique gauge-dates).
- Analysed after exclusions: 17598 peaks at 1198 gauges; lost gauges: ['USGS-06416000', 'USGS-15269500'].
- Ice-season peaks: 2649; primary non-ice set: 14949 peaks at 1198 gauges; gauges with only ice-season analysed peaks: [].
- Top-3 stratum: the three largest analysed peaks of each gauge by published stage (all seasons), ice-season ones then excluded: 3077 peaks at 1145 gauges. Gauges by number of non-ice top-3 peaks: 0: 53, 1: 104, 2: 150, 3: 891.
  - USGS-06416000: 6 sample peaks, 0 analysed, 0 non-ice.
  - USGS-15269500: 8 sample peaks, 0 analysed, 0 non-ice.
- Replay set: comparable non-ice peaks (qualifier not NOTMAXGH, DIFFDATUM or DATUMCHANGE) at gauges with at least five: 14164 windows at 1103 gauges (non-comparable peaks: 496).

## 2. Peak-weighted and gauge-weighted coupling

| Stratum | peak-weighted kappa (95% CI) | gauge-weighted kappa (95% CI) |
|---|---|---|
| All non-ice | 1.16 (1.07-1.27) | 1.13 (1.05-1.21) |
| Top-3 peaks | 1.78 (1.54-2.03) | 1.80 (1.61-2.01) |
| Other peaks | 0.96 (0.86-1.07) | 0.89 (0.81-0.97) |

## 3. Wet control windows (observed record reaches the alarm threshold c)

Replay set: 14164 peaks, 155804 control windows. Wet: 7440 (4.78%); dry: 146754; no record in the window: 1610.
Dark rate: wet controls 2.86%, dry controls 2.55% (windows with no record are dark by definition and are kept with the dry ones below).

| Stratum | kappa, all controls (95% CI) | kappa, wet controls removed (95% CI) |
|---|---|---|
| All (replay set) | 1.18 (1.07-1.29) | 1.17 (1.06-1.28) |
| Top-3 peaks | 1.79 (1.57-2.06) | 1.74 (1.51-2.01) |

