# Case studies: Hurricanes Harvey (2017) and Ian (2022). Results (2026-11-27)

Protocol: docs/CASE_STUDIES_PROTOCOL.md (fixed before fetching; changes 1-4 after seeing data are listed there). Tables: results/cases/cases.md; per gauge: results/cases/gauges_out.csv. Scripts: src/cases/.

## 1. Blackouts rise sharply during both disasters

| | Harvey (161 gauges, SE Texas and SW Louisiana) | Ian (223 gauges, SW and central Florida) |
|---|---|---|
| Dark (gap >= 2 h) during the event | 40 (25%) | 34 (15%) |
| Dark in the pre-event baseline of the same length | 8 (5%) | 9 (4%) |
| Dark only in the event / only in the baseline | 34 / 2 (McNemar p = 2e-8) | 32 / 7 (p = 7e-5) |
| Annual peak during the event | 135 gauges | 131 gauges |
| Peak window (48 h) dark | 19 (14%) | 23 (18%) |
| Published peak not reached by the record | 2 (1%) | 2 (2%) |

For comparison, the national K1 rate of darkness in control windows is 3.6% and at peaks 4.1%. During these two disasters, peak windows went dark 4 to 5 times as often, and gauges went dark 4 to 5 times as often as in the weeks before.

## 2. But the stream gauges mostly caught their peaks

At the gauges dark at their peak, the record's own maximum (what MAR imputation reports as the peak) equalled the published peak at the median; the largest shortfalls were 0.73 ft (USGS-08068275, Harvey) and 0.21 ft (USGS-02257000, Ian). The gaps fell before or after the crest, or were short enough that the crest was logged. Consequently the receivers had almost nothing to decide: one to four dark gauges per event did not show the threshold, and none of them was a flood at either the median or the 90th-percentile threshold. The case studies therefore do not add receiver evidence; the receiver evidence remains the national replay (docs/CALIBRATION_REPLAY_RESULTS.md: 49 hidden floods among 242 quiet-looking blackouts).

## 3. The coast shows the failure the theory is about

- Ian, Naples (NOAA 8725110): the record stops at 17:06 UTC on 28 September 2022 at 2.76 m above MLLW, still rising over the previous 3 h, and does not resume within the event span. Fort Myers (8725520), about 50 km north, kept reporting and logged 2.61 m. The Naples record therefore says nothing about the crest it was rising towards.
- Harvey, Rockport (NOAA 8774770): the record stops at 08:06 UTC on 26 August 2017, about 5 h after landfall nearby, and does not resume through 4 September; its highest logged value is 0.68 m, against 2.34 m at Port Lavaca (8773259). The other nine Harvey tide gauges and seven Ian tide gauges had no gap of 2 h or more.

## 4. What this means for the paper and for K4

1. Event coupling of darkness is strong at disaster scale (4-5 times baseline), consistent with the K1 result that the effect sits in the largest floods.
2. The USGS stream network is hardened: in these storms its blackouts rarely hid the crest. Hidden floods at scale come from the national sample (smaller gauges, more events), and the paper should say so rather than present Harvey and Ian as receiver evidence.
3. Coastal stations fail during the surge itself, while rising (Naples) or right after landfall (Rockport); these are the cleanest single cases of a silence that a known-mechanism receiver would misread.
4. K4: where the record survives, the published peak equals the record's maximum, so the peak file is not independent of the record there. Independent truth for dark gauges and coastal stations needs USGS STN high-water marks and storm-tide sensors, which no longer accept scripted access (HTTP 403). Manual download (browser): the STN Flood Event Data portal, events "2017 Harvey" and "2022 Ian", high-water marks (CSV) and sensor data for Texas, Louisiana and Florida.
