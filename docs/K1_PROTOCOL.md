# K1 protocol: is data loss coupled to flood peaks? (15-minute test)

Written 2026-11-26 before any K1 data were fetched. Changes after that date are logged at the end with reasons.

## Question

At USGS stream gauges, is the instantaneous (5-15 minute) stage record more often dark around the annual flood peak than at other times of the same season? Kill criterion K1 (PAPER7_SCOPING.md Sec 6.2): if the coupling ratio is below 1.5 overall and in every stratum, the measurement leg is not strong enough.

## Data

- Annual peaks: USGS OGC API collection `peaks`, parameter 00065 (peak gauge height), water years 2008-2025. Peak stage comes from the station's own record, crest-stage gauges, high-water marks or indirect methods, so it can exist when the continuous record does not.
- Continuous record: collection `continuous`, parameter 00065, the primary instantaneous series (`time-series-metadata`, computation_period_identifier = Points, primary = Primary), approved values.
- Sensor range: the series' "Operational limit (maximum)" threshold with SuppressData = True, where present.

## Sampling frame and sample

Frame: every (site, water year) with a peak-stage value and a primary 00065 series whose record covers the peak date with 16 days to spare on each side. Sites with at least 5 such peaks enter the site frame. Sample: 1,200 sites drawn at random (seed 20261126) from the site frame, all their frame peaks used. Target: at least 1,000 sites with usable data.

## Measures, per peak

Windows are in UTC. The peak date is local, so the peak window is the 48 hours from 00:00 UTC on the peak date (covers the local day in all US time zones plus the following night). Control windows: the non-overlapping 48-hour blocks starting 16, 14, ..., 6 days before and 6, 8, ..., 14 days after the peak date (12 blocks; same season, which makes the control wet and the test conservative).

- Nominal interval: the median spacing of the site's values in the 32-day pull.
- Dark fraction of a window: share of nominal slots without an approved value.
- Dark window: a gap of at least 2 hours inside the window.
- Peak captured: highest value in the peak window is within 0.10 ft of the published peak stage (only when the peak stage is not qualified as "not the maximum").
- Mechanism of a dark peak window: saturation if the last value before the first gap of 2 hours or more is within 0.5 ft of the operational maximum, or the published peak is above it; otherwise failure or other loss.

## Primary statistic (decided now)

Coupling ratio kappa = P(dark window | peak window) / P(dark window | control window), pooled over all peaks, with a site-cluster bootstrap 95% interval (2,000 resamples). Secondary: the same with dark fraction; share of peaks not captured; per-site distribution; strata by peak size (site rank of the peak: top-3 peaks of the site versus others), region (USGS district state), drainage area tercile, season, and mechanism.

## Exclusions (decided now)

Peaks with no 00065 series covering the window; windows wholly before the series begin; sites whose nominal interval exceeds 60 minutes; ice-affected months (December-March) at sites north of 40 degrees latitude, reported separately rather than dropped.

## Decision

K1 passes if kappa >= 1.5 with the lower 95% bound above 1, overall or in a pre-named stratum (top-3 peaks; Gulf and Atlantic states). K1 fails if kappa < 1.5 overall and in every stratum.

## Clarifications made before any continuous data were fetched (2026-11-26)

1. Control blocks: the fetched span (peak date -16 d to +17 d) holds 11 blocks, not 12: starts at -16, -14, -12, -10, -8, -6 and +6, +8, +10, +12, +14 days.
2. Ice season (December-March at latitude above 40 degrees N) peaks are excluded from the primary statistic and reported as their own stratum.
3. Peaks whose 11 control blocks contain no values at all are excluded (the series was not running; no baseline exists). Reported as a count.
4. Gulf and Atlantic stratum: TX, LA, MS, AL, FL, GA, SC, NC, VA, MD, DE, NJ, NY, CT, RI, MA, NH, ME.
5. Top-3 stratum: the three highest peak stages of each site within its sampled peaks.
6. Peak qualifiers are text codes in the OGC API. "Not the maximum" means NOTMAXGH; peaks with DIFFDATUM or DATUMCHANGE are also left out of the peak-captured measure (stage not comparable). Peaks with DAYUNKNOWN or MONTHUNKNOWN are excluded from all measures (window cannot be placed).

## Changes after fetching

1. 2026-11-26, after a code smoke test on the first 27 cached peaks (3 sites; numbers not used for any decision): the `peaks` collection returns state, drainage area and time zone as null, so these now come from the `monitoring-locations` collection (src/k1/site_meta.py, data/k1/site_meta.csv). No measure, window, threshold or exclusion changed. A stratum with no dark windows at all is reported as undefined instead of infinite.
2. Fetch rate: the API allows 1,000 requests per hour without a key; the fetcher is paced to that and processes sites in a seeded random order (seed 20261127), so any interim analysis is a random subset of complete sites. Interim looks are for monitoring only; the K1 decision uses the full sample.
3. 2026-11-26, after one interim look at 3,436 non-ice peaks (281 sites; about 20% of the sample): secondary analyses added in a separate script (src/k1/secondary.py; output results/k1/k1_decision.md). The primary statistic, its windows, thresholds, exclusions and the decision rule are unchanged, and src/k1/analyze.py is not modified. Added, all labelled secondary: (A) values qualified ESTIMATED, EQUIP or FORCEINTERPOLATION treated as missing, because they are not measurements (found in 30, 9 and 4 of 4,149 cached windows); (B) dark time, the share of each 48 h window covered by gaps of at least 2 h, because about 3% of peaks show faster logging in the peak window, which biases the count-based dark fraction; (C) eta estimates for the theory (eta_total, eta_excess, eta_miss) with site-cluster bootstrap intervals; (D) a mechanical application of the decision rule, which reports PASS, FAIL or INCONCLUSIVE (INCONCLUSIVE: kappa >= 1.5 somewhere but without a lower bound above 1). These were specified after seeing interim results and are reported as such.
4. 2026-11-27, at the final run: the sample file holds 17,724 rows but 17,722 unique (site, peak date) pairs, because two peaks on 1 October are listed under two water years each (USGS-02316000 2024-10-01, water years 2024 and 2025; USGS-07324400 2009-10-01, water years 2009 and 2010); each pair shares one cached window. The completeness check in src/k1/secondary.py now counts unique pairs (17,722 of 17,722 cached), which removed a false INTERIM label. No measure, statistic or decision changed; both rows of each pair stay in the primary analysis as in src/k1/analyze.py.

## Result (2026-11-27, full sample)

PASS by the protocol rule, through the pre-named top-3 stratum only: kappa = 1.78 (95% CI 1.54-2.03; 3,077 peaks). Overall kappa = 1.16 (1.07-1.27; 14,949 non-ice peaks, 1,198 sites); Gulf and Atlantic kappa = 1.25 (1.09-1.44). Dark time is not elevated at peaks (ratio 0.89, 0.78-1.02). Full numbers: results/k1/summary.md and results/k1/k1_decision.md.
