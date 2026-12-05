"""Change 3 of docs/CALIBRATION_REPLAY_PROTOCOL.md: replay with a calibrated forecast law.

The raw random-walk q is miscalibrated even for gaps that are missing at random (results/calib/mask_check.md). Here q is
recalibrated on artificial MAR gaps in complete peak windows: a table of observed exceedance rates by (bin of raw q,
gap-length class), cross-fitted over two folds of sites (a site is never calibrated on its own windows). The table is
applied to every gap of the real dark windows, q_cal = 1 - prod(1 - q_cal_gap), and the three-way rule is applied with
Gamma in GAMMAS. Then: realised P(E | clear) on real blackouts against alpha, by Gamma. If the K1-calibrated Gamma (about 2)
brings the realised rate to alpha, the chain "calibrated forecast + Gamma from K1" holds on real blackouts.
Usage (from Paper7): python -I src/calib/calibrated_replay.py
"""
import csv
import datetime as dt
import hashlib
import math
import random
import statistics
import sys

sys.path.insert(0, "src/calib")
from replay import load, hourly_sq, gaps, q_gap, decide, boot_rate, H48, TOL, ALPHA, GAMMAS  # noqa: E402

TS = [2, 3, 4, 6, 8, 12, 16, 24, 32]
QB = [0, 1e-6, 1e-4, 1e-3, 1e-2, 0.05, 0.2, 0.5, 1.0001]
SEED = 20261129
MASKS_PER_WINDOW = 3


def tclass(T):
    return 0 if T is None else (0 if T <= 4 else 1 if T <= 12 else 2)


def qbin(q):
    return next(i for i in range(len(QB) - 1) if QB[i] <= q < QB[i + 1])


def fold(site):
    return int(hashlib.md5(site.encode()).hexdigest(), 16) % 2


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = random.Random(SEED)
    peaks = [r for r in csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")) if r["ice"] == "0" and r["captured"] != ""]
    by = {}
    for r in peaks:
        by.setdefault(r["site"], []).append(r)
    by = {s: v for s, v in by.items() if len(v) >= 5}
    cells = [{}, {}]  # per fold: (qbin, tclass) -> [n, events]
    real = []
    for site, rs in by.items():
        f = fold(site)
        c = statistics.median(float(r["peak_stage"]) for r in rs)
        wins = []
        for r in rs:
            pts = load(site, r["peak_date"])
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            s2, n2 = hourly_sq(pts, d, d + H48)
            wins.append((r, pts, d, s2, n2))
        S, N = sum(w[3] for w in wins), sum(w[4] for w in wins)
        for r, pts, d, s2, n2 in wins:
            sigma = math.sqrt((S - s2) / (N - n2)) if N - n2 > 0 else 0.0
            ins = [(t, v) for t, v in pts if d <= t < d + H48]
            if r["peak_dark"] == "1":
                obs = bool(ins) and max(v for _, v in ins) >= c - TOL
                if obs:
                    continue
                gl = [(a, b, T, res, q_gap(a, b, T, res, c, sigma)) for a, b, T, res in gaps(pts, d, d + H48)]
                real.append({"site": site, "fold": f, "E": int(float(r["peak_stage"]) >= c), "top3": r["top3"], "gaps": gl})
                continue
            if len(ins) < 20 or sigma <= 0:
                continue
            for _ in range(MASKS_PER_WINDOW):
                T = rng.choice(TS)
                g0 = d + dt.timedelta(hours=rng.uniform(0, 48 - T))
                g1 = g0 + dt.timedelta(hours=T)
                hidden = [v for t, v in ins if g0 <= t < g1]
                seen = [v for t, v in ins if not (g0 <= t < g1)]
                before = [v for t, v in pts if t < g0]
                after = [v for t, v in pts if t >= g1]
                if not hidden or not before or not after or (seen and max(seen) >= c - TOL):
                    continue
                q = q_gap(before[-1], after[0], T, True, c, sigma)
                key = (qbin(q), tclass(T))
                cell = cells[f].setdefault(key, [0, 0])
                cell[0] += 1
                cell[1] += int(max(hidden) >= c - TOL)

    def qcal(f_other, q, T, resumed):
        if q >= 1 or not resumed:
            return 1.0 if q >= 1 else None
        n, e = cells[f_other].get((qbin(q), tclass(T)), [0, 0])
        return (e + 0.5) / (n + 1)  # Jeffreys-type smoothing

    # Gaps that never resume: keep the raw reflection-principle q, recalibrated by the same table with its own length
    out = []
    for w in real:
        other = 1 - w["fold"]
        prod = 1.0
        for a, b, T, res, q in w["gaps"]:
            if a is None:
                qc = 1.0
            elif q >= 1:
                qc = 1.0
            else:
                n, e = cells[other].get((qbin(q), tclass(T)), [0, 0])
                qc = (e + 0.5) / (n + 1)
            prod *= 1 - qc
        w["qcal"] = 1 - prod
        for g in GAMMAS:
            w[f"G{g}"] = decide(False, w["qcal"], g)
        out.append(w)

    L = ["# Replay with a calibrated forecast law (change 3)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/calib/calibrated_replay.py. Calibration: artificial MAR gaps "
         f"({MASKS_PER_WINDOW} per complete peak window, lengths {TS} h), observed rates by raw-q bin x gap class (<= 4 h, "
         f"<= 12 h, > 12 h), cross-fitted over two folds of sites. alpha = {ALPHA}.", "",
         "## Calibration table (both folds pooled, for reading only)", "", "| raw q bin | gap <= 4 h | 4-12 h | > 12 h |", "|---|---|---|---|"]
    for i in range(len(QB) - 1):
        row = []
        for tc in range(3):
            n = sum(cells[f].get((i, tc), [0, 0])[0] for f in (0, 1))
            e = sum(cells[f].get((i, tc), [0, 0])[1] for f in (0, 1))
            row.append(f"{e / n:.2%} (n = {n})" if n else "-")
        L.append(f"| {QB[i]:g}-{min(QB[i + 1], 1):g} | " + " | ".join(row) + " |")
    for strat, sel in (("all", lambda w: True), ("other than top-3", lambda w: w["top3"] == "0")):
        ww = [w for w in out if sel(w)]
        L += ["", f"## Real dark windows without an observed exceedance, {strat} peaks: {len(ww)} (floods: {sum(w['E'] for w in ww)})", "",
              "| Gamma | cleared | P(E given clear) (95% CI) | abstained | P(E given abstain) | floods cleared |", "|---|---|---|---|---|---|"]
        for g in GAMMAS:
            cl = [w for w in ww if w[f"G{g}"] == "clear"]
            ab = [w for w in ww if w[f"G{g}"] == "abstain"]
            if cl:
                lo, hi = boot_rate(ww, lambda w: w["E"], lambda w, k=f"G{g}": w[k] == "clear")
                pc = f"{sum(w['E'] for w in cl) / len(cl):.2%} ({lo:.2%}-{hi:.2%})"
            else:
                pc = "n/a"
            L.append(f"| {g} | {len(cl)} | {pc} | {len(ab)} | {sum(w['E'] for w in ab) / max(1, len(ab)):.2%} | {sum(w['E'] for w in cl)} |")
    L.append("")
    open("results/calib/calibrated_replay.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    # pooled calibration table for later use (case studies): key "qbin,tclass" -> [n, events]
    pooled = {}
    for f in (0, 1):
        for (i, tc), (n, e) in cells[f].items():
            c = pooled.setdefault(f"{i},{tc}", [0, 0])
            c[0] += n
            c[1] += e
    import json
    json.dump({"QB": QB, "tclass_hours": [4, 12], "cells": pooled}, open("results/calib/qcal_table.json", "w", encoding="utf-8"))
    print("\n".join(L))


if __name__ == "__main__":
    main()
