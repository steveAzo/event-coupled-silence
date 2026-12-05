# Calibration and replay: protocol (fixed 2026-11-27, after K1 and before any replay or calibration output was computed)

Purpose: calibrate the certifiable-silence theory (docs/K2_THEORY_SKETCH.md Sec 9-10) with field quantities, and test the certified receiver (Sec 2, P2-P3; Sec 9.2(d)) against missing-at-random (MAR) receivers on real USGS blackouts. Everything here is secondary to the K1 decision and is reported as specified below, whatever it shows.

## Part A. Receiver replay on the K1 windows (src/calib/replay.py)

Sample. K1 non-ice peaks (results/k1/peaks.csv, cached windows in data/k1/cont/) at sites with at least 5 analysed peaks, excluding peaks qualified NOTMAXGH, DIFFDATUM or DATUMCHANGE (stage not comparable).

Alarm threshold and truth. c = the median of the site's published annual peak stages in the sample (about the 2-year flood). Sensitivity: the 67th percentile. Truth E = 1 if the published peak stage >= c (the peak file is an indirect measurement independent of the continuous record).

Observed exceedance. Any value in the 48 h peak window >= c - 0.10 ft (the K1 comparability tolerance).

Forecast law for a gap. Driftless Gaussian random walk in hourly time, with sd sigma per sqrt(hour) estimated for each site from 1-hour stage differences in the observed records of the site's other non-ice peak windows (leave one out; both endpoints observed). For each gap of at least 2 h that overlaps the window, with last value a before it and first value b after it (from the 33-day cached span, so a gap that starts before the window or ends after it uses the real neighbours), and duration T hours:
- if the record resumes: q_gap = exp(-2 (c - a)(c - b) / (sigma^2 T)) (maximum of a Brownian bridge), for a, b < c;
- if it does not resume within the cached span: q_gap = 2 (1 - Phi((c - a) / (sigma sqrt T))) with T the time from the gap start to the window end (reflection principle).
q = 1 - prod (1 - q_gap): the MAR probability that the stage reached c unseen.

Receivers (alpha = 0.05, beta = 0.5):
- R0, MAR imputation: linear interpolation across gaps, alert iff the imputed record reaches c (equivalently, an observed exceedance); otherwise no alert. Never abstains.
- R1, known mechanism (Gamma = 1): alert if observed exceedance or q >= beta; no alert if q <= alpha; abstain otherwise.
- R2, certified: as R1 but no alert only if Gamma odds(q) <= odds(alpha) (Sec 2, P2 upper bound; under monotone selection the lower bound is q, so the alert rule is unchanged). Primary Gamma = 2 (the K1 top-3 odds ratio of darkness, rounded up; computed in Part B); curve for Gamma = 1, 1.5, 2, 3, 5, 10.

Measures. On dark windows (peak_dark = 1) without an observed exceedance: count; realised P(E | no alert) for R0, R1, R2 against the nominal alpha; abstention share and P(E | abstain). Reference: complete windows without an observed exceedance, P(E | no alert), which measures disagreement between the continuous record and the peak file that has nothing to do with blackouts. Site-cluster bootstrap 95% intervals (2,000 resamples). Same measures in the top-3 stratum.

## Part B. Calibration of the theory (src/calib/calibrate.py)

1. Gamma: the odds ratio of darkness, peak against control windows, from the K1 counts (overall and top-3), with site-cluster bootstrap intervals. By Sec 2 (link to K1) this is a data-based lower bound on the selection ratio a deployment must assume.
2. eta: as in results/k1/k1_decision.md (eta_total, eta_excess, eta_miss; overall and top-3).
3. Event duration: hours at or above c within complete peak windows that reach c (lower bound, truncated by the 48 h window); median and mean.
4. Harvest during floods (Paper 6 irradiance, ../Paper6/data/midc/*.parquet, 1-min global horizontal irradiance): stations BMS (Golden CO), UNLV (Las Vegas NV), UAT (Tucson AZ), ULL (Lafayette LA), NELHA (Kailua-Kona HI), UOSMRL (Eugene OR), approximate coordinates. Flood days: published peak dates of sample peaks within 150 km of a station in a year with a trace, one per station and date. Daily insolation (Wh/m^2, negative values set to 0, days with more than 10% missing minutes dropped) on the peak day and on the 3 days before, against calm days: same station, year and calendar month, more than 5 days from any nearby peak. Ratio of means with a bootstrap over flood days.
5. Trace-driven node. Hourly steps over each station-year. Harvest in transmission units per hour = hourly insolation x scale, with scale set so that the station-year mean is 24 units per day (energy-neutral at one report per hour); sensitivity 0.5x and 2x. Battery K = 6, 24, 72 units (continuous energy, capped). Onset of each flood = 18:00 UTC on the day before the peak date; alarm window d = 6 h; one alarm attempt per hour until acknowledged, delivery probability rho = 0.7 during events (sensitivity 0.5, 0.9). Policies: (i) greedy routine (report every hour whenever B >= 1, alarm attempts take priority); (ii) reserve r = 3 units (routine reports only when B >= 4); (iii) pi_A (no routine reports). P(L) = mean over flood onsets of (1 - rho)^(attempts possible in the window), attempts limited by energy. Same computation at control onsets (random calm days, same months, 20 per flood day, seed 20261127) to isolate the effect of storm weather on energy.
6. Certificate: beta = eta + P(L) for each eta source and policy; paradox factor (P(L) + eta) / P(L) (Theorem 2(a), (d)).

## Reporting

results/calib/replay.md and results/calib/calibration.md; summary in docs/K2_THEORY_SKETCH.md Sec 12 and PAPER7_SCOPING.md. Choices made after seeing any output are listed as changes with reasons.

## Changes after seeing output (2026-11-27)

1. Onset-time sensitivity (Part B.5): besides the fixed onset at 18:00 UTC, P(L) is also reported averaged over all 24 onset hours, because flood onsets occur at any hour and a solar node's battery depends on the time of day. Added after the first calibration run; the protocol result is reported unchanged.
2. Artificial-gap diagnostic (src/calib/mask_check.py, results/calib/mask_check.md), added after the Part A replay showed realised P(E | clear) well above alpha: hide one segment of a complete peak window at random (missing at random) or over its maximum (adverse), and check the forecast law. Result: the raw random-walk q is miscalibrated even for random gaps.
3. Calibrated forecast law (src/calib/calibrated_replay.py, results/calib/calibrated_replay.md), added because of change 2: q is recalibrated on artificial random gaps by a table of observed rates (raw-q bin x gap-length class), cross-fitted over two folds of sites, and the three-way rule of Part A is applied to the real dark windows. This is the analysis the theory calls for (K2 sketch Sec 1: the forecast law must be calibrated outside the blackouts); it was not specified in advance and is reported as such.
