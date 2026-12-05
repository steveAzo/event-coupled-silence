# Case studies: Hurricane Harvey (2017) and Hurricane Ian (2022)

Generated 2026-11-28 19:24 by src/cases/analyze_cases.py. Protocol: docs/CASE_STUDIES_PROTOCOL.md.

## Harvey (2017-08-25 to 2017-09-04)

- Gauges with a fetched record: 161; with data in the baseline span: 161.
- Dark (gap of at least 2 h) during the event: 40 of 161 (25%); in the baseline span: 8 (5%); dark only in the event 34, only in the baseline 2, McNemar exact p = 1.9e-08.
- Annual peak during the event: 135 gauges; peak window (48 h) dark: 19 (14%); published peak not captured by the record: 2 (1%).
- Qualifiers of the published peaks the record missed: {'(none)': 2}.
- Of the gauges whose event peak exceeded their median annual peak, dark at the peak: 18 of 132.
- Change 2: gauges dark at the peak (19): the record's maximum, which is the MAR-imputed peak, falls short of the published peak by a median of 0.00 ft (IQR 0.00-0.00 ft, max 0.73 ft); shortfall above 1 ft: 0; no data at all in the event span: 0.
- Largest shortfalls: USGS-08068275 published 166.38 ft, record max 165.65 ft; USGS-08072730 published 114.71 ft, record max 114.71 ft; USGS-08074000 published 41.90 ft, record max 41.9 ft; USGS-08074500 published 44.31 ft, record max 44.31 ft; USGS-08174600 published 34.75 ft, record max 34.75 ft.

Receivers on dark gauges without an observed exceedance and with known truth: 1 (floods: 0).

| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |
|---|---|---|---|---|---|
| R0 MAR imputation | 1 | 0 | 0 | 0 | 0 (0 floods) |
| R1 raw three-way, Gamma 1 | 1 | 0 | 0 | 0 | 0 (0 floods) |
| R2 calibrated, Gamma 2 | 1 | 0 | 0 | 0 | 0 (0 floods) |
| R2 then neighbour evidence | 1 | 0 | 0 | 0 | 0 (0 floods) |

Change 3, threshold = 90th-percentile annual peak: dark gauges without an observed exceedance and with known truth: 4 (floods: 0).

| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |
|---|---|---|---|---|---|
| R0 MAR imputation | 4 | 0 | 0 | 0 | 0 (0 floods) |
| R1 raw three-way, Gamma 1 | 4 | 0 | 0 | 0 | 0 (0 floods) |
| R2 calibrated, Gamma 2 | 2 | 0 | 2 | 0 | 0 (0 floods) |
| R2 then neighbour evidence | 2 | 0 | 2 | 0 | 0 (0 floods) |

Tide gauges (NOAA CO-OPS, 6-minute water level above MLLW):

| Station | values in event span | gaps >= 2 h in event span | first gap starts (UTC) | last value before it (m) | rising over the 3 h before | event max observed (m) |
|---|---|---|---|---|---|---|
| 8770570 | 2400 | 0 | | | | 1.46 |
| 8770613 | 2400 | 0 | | | | 1.50 |
| 8771013 | 2400 | 0 | | | | 1.43 |
| 8771341 | 2400 | 0 | | | | 1.30 |
| 8771450 | 2400 | 0 | | | | 1.25 |
| 8772447 | 2400 | 0 | | | | 1.32 |
| 8773259 | 2400 | 0 | | | | 2.34 |
| 8774770 | 322 | 1 | 2017-08-26 08:06 | 0.22 | no | 0.68 |
| 8775237 | 2400 | 0 | | | | 1.94 |
| 8775870 | 2400 | 0 | | | | 1.58 |

## Ian (2022-09-27 to 2022-10-04)

- Gauges with a fetched record: 223; with data in the baseline span: 223.
- Dark (gap of at least 2 h) during the event: 34 of 223 (15%); in the baseline span: 9 (4%); dark only in the event 32, only in the baseline 7, McNemar exact p = 7e-05.
- Annual peak during the event: 131 gauges; peak window (48 h) dark: 23 (18%); published peak not captured by the record: 2 (2%).
- Qualifiers of the published peaks the record missed: {'DAYUNKNOWN': 2, 'GHNOTASSCPKQ': 1}.
- Of the gauges whose event peak exceeded their median annual peak, dark at the peak: 22 of 122.
- Change 2: gauges dark at the peak (23): the record's maximum, which is the MAR-imputed peak, falls short of the published peak by a median of 0.00 ft (IQR 0.00-0.00 ft, max 0.21 ft); shortfall above 1 ft: 0; no data at all in the event span: 0.
- Largest shortfalls: USGS-02257000 published 17.37 ft, record max 17.16 ft; USGS-02234000 published 12.73 ft, record max 12.67 ft; USGS-02232500 published 11.66 ft, record max 11.61 ft; USGS-02298488 published 52.43 ft, record max 52.43 ft; USGS-02295013 published 15.56 ft, record max 15.56 ft.

Receivers on dark gauges without an observed exceedance and with known truth: 1 (floods: 0).

| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |
|---|---|---|---|---|---|
| R0 MAR imputation | 1 | 0 | 0 | 0 | 0 (0 floods) |
| R1 raw three-way, Gamma 1 | 1 | 0 | 0 | 0 | 0 (0 floods) |
| R2 calibrated, Gamma 2 | 0 | 0 | 1 | 0 | 0 (0 floods) |
| R2 then neighbour evidence | 0 | 0 | 1 | 0 | 0 (0 floods) |

Change 3, threshold = 90th-percentile annual peak: dark gauges without an observed exceedance and with known truth: 3 (floods: 0).

| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |
|---|---|---|---|---|---|
| R0 MAR imputation | 3 | 0 | 0 | 0 | 0 (0 floods) |
| R1 raw three-way, Gamma 1 | 3 | 0 | 0 | 0 | 0 (0 floods) |
| R2 calibrated, Gamma 2 | 1 | 0 | 2 | 0 | 0 (0 floods) |
| R2 then neighbour evidence | 2 | 0 | 1 | 0 | 0 (0 floods) |

Tide gauges (NOAA CO-OPS, 6-minute water level above MLLW):

| Station | values in event span | gaps >= 2 h in event span | first gap starts (UTC) | last value before it (m) | rising over the 3 h before | event max observed (m) |
|---|---|---|---|---|---|---|
| 8723970 | 1680 | 0 | | | | 1.00 |
| 8724580 | 1680 | 0 | | | | 1.30 |
| 8725110 | 412 | 1 | 2022-09-28 17:06 | 2.76 | yes | 2.76 |
| 8725520 | 1680 | 0 | | | | 2.61 |
| 8726384 | 1680 | 0 | | | | 1.00 |
| 8726520 | 1680 | 0 | | | | 1.01 |
| 8726724 | 1680 | 0 | | | | 1.22 |
| 8727520 | 1680 | 0 | | | | 1.59 |

