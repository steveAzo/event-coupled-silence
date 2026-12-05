# Frozen replay rule and its confirmation (frozen 2026-11-28, before any confirmation data were fetched)

The certified receiver of docs/CALIBRATION_REPLAY_RESULTS.md was developed on the K1 sample, and two of its parts (the calibrated forecast law and the choice to calibrate it on artificial random gaps) were added after seeing output. This note freezes the rule and tests it on data it has never seen. The files listed in Section 5 must not change; their SHA-256 checksums are in frozen/FREEZE.txt.

## 1. The rule

For a 48 h window around a peak (start at the peak date, 00:00 UTC), with alarm threshold c and the record's gaps of at least 2 h:
- Forecast: for each gap with last value a before it and first value b after it (from the 33-day record), duration T hours, raw q_gap = exp(-2 (c - a)(c - b) / (sigma^2 T)) if the record resumes, 2 (1 - Phi((c - a) / (sigma sqrt T))) if it does not, 1 if a or b >= c or no value precedes the gap. sigma per sqrt(hour) is the root mean square of 1-hour stage differences in the gauge's peak windows.
- Calibration: q_cal_gap = (e + 0.5) / (n + 1) from frozen/qcal_table.json, cell (bin of raw q_gap at 0, 1e-6, 1e-4, 1e-3, 1e-2, 0.05, 0.2, 0.5, 1; gap length <= 4 h, <= 12 h, > 12 h); a gap with no anchor gets 1. q = 1 - prod (1 - q_cal_gap).
- Decision (alpha = 0.05, beta = 0.5, Gamma = 2): alert if a value in the window reaches c - 0.10 ft or q >= beta; clear if Gamma odds(q) <= odds(alpha); abstain otherwise.
- Baselines reported with it: R0 MAR imputation (alert iff the record reaches c - 0.10 ft, otherwise clear); R1 the raw-forecast rule with Gamma = 1; the calibrated rule for Gamma = 1, 1.5, 3, 5, 10.

Code: src/confirm/confirm_replay.py (with the helpers it imports from src/calib/replay.py).

## 2. Confirmation C1: spatial holdout (primary)

- Sample: 1,200 gauges drawn at random (seed 20261128) from the 7,849 eligible gauges of the K1 frame (at least 5 annual peaks in water years 2008-2025 with a primary 15-minute stage series) that are not in the K1 sample; all their frame peaks (17,644). File: frozen/holdout_c1_sample.csv. No gauge overlaps K1.
- Data: fetched exactly as K1 (src/confirm/fetch_holdout.py reuses src/k1/fetch_windows.py), cache data/holdout/cont/. Runner: resume_holdout.ps1.
- Exclusions and measures exactly as K1 (empty record, logging interval above 60 min, no control data, peak day or month unknown; ice-season peaks out of the primary set; peaks qualified NOTMAXGH, DIFFDATUM or DATUMCHANGE out of the receiver comparison). Threshold c = the gauge's median comparable non-ice peak stage (gauges with at least 5); sigma leave-one-out over the gauge's other peak windows.
- Truth: published peak stage >= c.

Pre-registered decisions, on dark windows whose record never reaches c - 0.10 ft:
- H1 (primary): the frozen rule's realised P(flood given clear) is at most 5% and its exact one-sided 95% upper bound (Clopper-Pearson) is at most 10%. PASS or FAIL; INCONCLUSIVE if fewer than 20 windows are cleared.
- H2: MAR imputation fails: the exact one-sided 95% lower bound of its P(flood given clear) is above 5%.
- H3: K1 replicates in the top-3 stratum: kappa >= 1.5 with the lower bound of the site-cluster bootstrap 95% interval above 1. The overall kappa is reported.
- Reported, not tested: R1, the Gamma curve, abstention counts, floods among abstentions.

## 3. Confirmation C2: temporal holdout (secondary, when water year 2026 peaks are published)

- Sample: the water-year-2026 annual peak (1 October 2025 to 30 September 2026) of every gauge in frozen/c2_site_table.csv (1,103 K1 gauges), with the series identifier of data/k1/sample.csv; windows fetched as in K1.
- Threshold c and sigma from frozen/c2_site_table.csv (water years 2008-2025 only; no 2026 data enter them).
- H1 and H2 as in C1; H3 not tested (one peak per gauge).

## 4. What a result would mean

PASS on H1 and H2 in C1: the rule, frozen after its development, keeps its stated miss rate on 1,200 unseen gauges while MAR imputation does not; the paper reports the replay as confirmed. FAIL on H1: the paper reports the failure, keeps the replay as exploratory, and the certificate claim is limited to the theory and the national replay. Either way the result is reported.

## 5. Frozen files

frozen/holdout_c1_sample.csv, frozen/c2_site_table.csv, frozen/qcal_table.json, src/confirm/confirm_replay.py, src/confirm/fetch_holdout.py, src/calib/replay.py, src/k1/fetch_windows.py, docs/REPLAY_FREEZE.md (this file). Checksums: frozen/FREEZE.txt.
