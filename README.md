# Event-coupled data loss and certifiable silence: code, protocols, and derived data

Archive for the article "Event-Coupled Data Loss and Certifiable Silence in Energy-Harvesting Environmental Monitoring" (K. S. Adu-Manu, S. K. Azongo, F. R. Yu).

Archived on Zenodo: https://doi.org/10.5281/zenodo.24877170

## Contents

- `docs/`: the dated pre-registration of the measurement (K1_PROTOCOL.md, with its clarifications and changes), the calibration and replay protocol with its post hoc changes, the case-study protocol, the frozen confirmation (REPLAY_FREEZE.md) and its one deviation (REPLAY_FREEZE_DEVIATION.md).
- `frozen/`: the files frozen on 28 November 2026 before any held-out data were fetched, and FREEZE.txt with their SHA-256 checksums (the checksummed code files are in `src/`).
- `src/`: every script. `src/k1/` measurement; `src/calib/` replay and calibration; `src/confirm/` frozen confirmation; `src/cases/` case studies; `src/k2/` numerical checks of the node theory; `src/revision/` robustness analyses added after the confirmation; `src/figs/` and `src/paper/` figures.
- `results/`: every result file the paper's numbers come from (markdown summaries and derived per-window tables).
- `data/`: the gauge frame, the measurement and held-out samples, and site metadata. The 15-minute stage windows are public USGS data and are not redistributed; `src/k1/fetch_windows.py` (frozen route) and `src/confirm/fetch_holdout_stac.py` (STAC route) download them into `data/k1/cont/` and `data/holdout/cont/`.

## Reproducing the results

Python 3.13 with numpy, pandas, scipy, matplotlib, pymupdf. From the archive root:

1. `python -I src/k1/fetch_windows.py` then `python -I src/k1/analyze.py` and `python -I src/k1/secondary.py` (measurement; Table I).
2. `python -I src/calib/replay.py`, `python -I src/calib/mask_check.py`, `python -I src/calib/calibrated_replay.py`, `python -I src/calib/calibrate.py` (replay, calibration, trace-driven node). The node step needs the public NREL MIDC irradiance files: download them first with `python -I src/calib/fetch_midc.py <STATION> <YEAR>` for stations BMS, UNLV, UAT, ULL, NELHA, and UOSMRL and years 2015-2023 (into `data/midc/`).
3. `python -I src/confirm/fetch_holdout_stac.py` then `python -I src/confirm/confirm_replay.py c1 frozen/holdout_c1_sample.csv data/holdout/cont results/confirm/c1` (frozen confirmation). Check `frozen/FREEZE.txt` with `sha256sum -c`.
4. `sh src/revision/run_rest.sh` (robustness analyses of the Supplementary Material).
5. `python -I src/figs/make_figs.py` and `python -I src/paper/make_flow.py` (figures).

## Licence

Code: MIT. Documents and derived data: CC BY 4.0.
