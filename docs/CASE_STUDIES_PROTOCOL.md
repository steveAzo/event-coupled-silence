# Case studies: Hurricane Harvey (2017) and Hurricane Ian (2022). Protocol fixed 2026-11-27, before any case data were fetched

Purpose: show event-coupled blackouts and the receivers of docs/CALIBRATION_REPLAY_PROTOCOL.md at the scale of single disasters, with independent evidence for the truth (kill criterion K4). Descriptive and secondary to K1.

## Gauges and spans

- Harvey: USGS stream gauges in the box 97.6-93.3 W, 28.3-31.2 N (Texas and Louisiana) with a primary stage series (00065, points) active from 2017-08-25 to 2017-09-04 and at least one annual peak in the K1 raw peak cache (water years 2008-2025). Event span 2017-08-25T00:00Z to 2017-09-04T00:00Z; baseline span the 10 days ending 2017-08-11T00:00Z.
- Ian: the same for the box 82.9-80.6 W, 25.8-29.0 N (Florida); event span 2022-09-27T00:00Z to 2022-10-04T00:00Z; baseline the 7 days ending 2022-09-13T00:00Z.
- Record: approved values of the primary series, fetched once per gauge from 21 days before the event span to 1 day after it (src/cases/fetch_cases.py; cache data/cases/cont/).

## Measures per gauge

- Dark in a span: a gap of at least 2 h inside it (span edges count), as in K1. Event darkness against baseline darkness across gauges (paired counts; McNemar test).
- For gauges whose annual peak falls in the event span: the K1 peak-window measure (48 h from the peak date), peak captured (record within 0.10 ft of the published peak), and the K1 mechanism labels.
- Threshold c = the gauge's median published annual peak stage (water years 2008-2025, at least 5 peaks). Truth E: if the gauge's annual peak of the event's water year falls in the event span, E = 1{peak >= c}; if it falls outside and is below c, E = 0 (the event peak was lower still); otherwise E is unknown and the gauge is left out of the receiver comparison.
- Independent evidence: (i) the published peak, which for damaged gauges is usually reconstructed from high-water marks (qualifiers reported); (ii) mainstem neighbours within 40 km upstream or downstream from the USGS NLDI service whose own records stay complete through the event and reach their own c; (iii) NOAA CO-OPS tide gauges for the coast (Harvey: 8770570, 8770613, 8771013, 8771341, 8771450, 8772447, 8773259, 8774770, 8775237, 8775870; Ian: 8723970, 8724580, 8725110, 8725520, 8726384, 8726520, 8726724, 8727520), 6-minute water level, gaps of at least 2 h during the event span, last value before the gap and whether it was rising. USGS STN high-water marks were planned but the STN services now redirect to a web application that refuses scripted access (HTTP 403); they are a manual download if needed.

## Receivers (frozen from the replay)

Over the event span, for dark gauges without an observed exceedance: R0 MAR imputation; R1 raw three-way rule (Gamma = 1); R2 three-way rule with the forecast calibrated on artificial random gaps (results/calib/qcal_table.json, pooled table from src/calib/calibrated_replay.py) and Gamma = 2. Abstentions are then resolved with neighbour evidence (ii): alert if a mainstem neighbour reached its own c during the event span, clear otherwise; this is the "ask for other evidence" step of the three-way rule. Measures: floods cleared, abstentions, abstentions resolved correctly by neighbours.

## Reporting

results/cases/cases.md, docs/CASE_STUDIES_RESULTS.md. Changes after seeing data are listed with reasons.

## Changes after seeing data (2026-11-27)

1. Baseline span. The protocol's Harvey baseline (the 10 days ending 2017-08-11) began before the fetched record (which starts 21 days before the event), so every gauge looked dark there. Corrected for both events to the span-long window starting 20 days before the event span (Harvey 2017-08-05 to 08-15; Ian 2022-09-07 to 09-14).
2. Peak shortfall (added because almost every dark gauge still showed its median annual peak, leaving the receivers almost nothing to decide): for gauges dark at the peak, the record's maximum, which is the MAR-imputed peak, against the published peak.
3. Receivers at a higher threshold, the gauge's 90th-percentile annual peak (about the 10-year flood), for the same reason. Descriptive.
4. Three gauges had no approved values in the primary series anywhere in the 32-day fetch (USGS-08160400 and 08161000 for Harvey, 02298110 for Ian); this is a series or approval artefact, not a blackout, so all measures are restricted to gauges with data in the baseline span. Separately, the NLDI step was limited to gauges dark in the event span to save time; this changes nothing in the measures.
