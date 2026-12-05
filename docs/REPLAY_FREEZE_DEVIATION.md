# Deviation D1 from the frozen confirmation: data source of the holdout windows (2026-11-30)

The frozen files listed in docs/REPLAY_FREEZE.md are unchanged (checksums in frozen/FREEZE.txt). This note records one change in how the holdout C1 stage windows are downloaded, made before any confirmation output existed.

## What changed and why

- Frozen route: src/confirm/fetch_holdout.py reuses src/k1/fetch_windows.py, which requests each 33-day window from the USGS OGC "continuous" endpoint at 1,000 requests per hour (17,644 requests, about 18 hours). The download was paused at 1,762 windows on 2026-11-28 (no network access).
- On 2026-11-30 the USGS Water Data for the Nation team advised, by e-mail, using the STAC service instead: one parquet file per station with the full period of record, at 10,000 files per hour with an API key.
- New route: src/confirm/fetch_holdout_stac.py downloads each station's parquet file and writes the same cache files the frozen fetcher writes: rows of the peak's primary series (time_series_id from frozen/holdout_c1_sample.csv) with approval_status "Approved", times from the peak date minus 16 days to plus 17 days inclusive (UTC), in time order, in the same JSON format. Windows already cached by the frozen route are never overwritten. Any window still missing afterwards is fetched by the frozen OGC route (resume_holdout_stac.ps1). The confirmation (src/confirm/confirm_replay.py) is the frozen code and reads the cache unchanged.

## Equivalence check (before the full download)

20 holdout stations whose windows had all been fetched by the frozen route (seeded random choice, seed 20261130; 309 windows) were rebuilt from their STAC files and compared with the OGC cache files after JSON normalisation of key order: 309 of 309 identical (same rows, values, qualifiers and times; 0 mismatches). Command: python -I src/confirm/fetch_holdout_stac.py test 20.

## Effect on the confirmation

None expected: the inputs are byte-identical where they could be compared, the sample, thresholds, exclusions, decision rule and code are frozen, and no confirmation result had been computed when this change was made. The paper reports the deviation in one sentence.
