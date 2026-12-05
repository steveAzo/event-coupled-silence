"""Revision checks on the trace-driven node (post hoc, 2026-12-05 review). Extends src/calib/calibrate.py (Section 5)
with the sensitivities it does not cover; battery, harvest scale and event-time delivery are already in
results/calib/calibration.md.

  A. Alarm-window length d = 3, 6, 12 h (event duration and window placement).
  B. Storm-correlated link: rho = 0.5 at onsets whose peak day has less than half the calm-day insolation, 0.75 otherwise,
     against a constant rho with the same mean over the onsets.
  C. Retries that drain the node (outside Assumption 2): g hours before the onset, a first event window meets a dead gateway;
     the node retries every hour of that window while charged (all fail), then resumes its routine policy; alarm loss at the
     second onset, against the same onset without the dead window.
Same stations, flood days, onset time (18:00 UTC on the day before the peak date), hourly steps, harvest scaled to
energy neutrality at one report per hour, battery K = 24, retry once per hour until acknowledged.
Writes results/revision/node_checks.md. Usage (from Paper7): python -I src/revision/node_checks.py
"""
import csv
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "src/calib")
from calibrate import STATIONS, RADIUS, km, station_hourly, routine_battery  # noqa: E402

K = 24
POL = {"Greedy routine": 1, "Reserve of 3 units": 4, "pi_A (alarms only)": None}
DS = [3, 6, 12]
GS = [6, 12, 24]


def attempts(units, i, B, d):
    n = 0
    for t in range(i, min(i + d, len(units))):
        if B >= 1:
            B -= 1
            n += 1
        B = min(B + units[t], K)
    return n


def drained_battery(units, i1, B, d, th, i2):
    """Dead-gateway window of d hours from i1 (attempt every hour while charged), then routine policy up to i2."""
    for t in range(i1, i2):
        if t < i1 + d:
            if B >= 1:
                B -= 1
        elif th is not None and B >= th:
            B -= 1
        B = min(B + units[t], K)
    return B


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sample = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    res = {}
    n_on = 0
    for st, (la, lo, tz) in STATIONS.items():
        near = [r for r in sample if r["lat"] and km(la, lo, float(r["lat"]), float(r["lon"])) <= RADIUS]
        allpk = [pd.Timestamp(r["peak_date"]) for r in near]
        for year in range(2015, 2024):
            daily, hourly = station_hourly(st, year)
            if daily is None:
                continue
            dates = sorted({r["peak_date"] for r in near if r["peak_date"].startswith(str(year))})
            if not dates:
                continue
            mean_daily = float(hourly.sum() / (len(hourly) / 24))
            units = hourly.values * 24 / mean_daily
            idx = {t: i for i, t in enumerate(hourly.index)}
            onsets = []
            for x in dates:  # flood-day selection as src/calib/calibrate.py
                pdy = pd.Timestamp(x)
                calm = [day for day in daily.index if day.month == pdy.month and all(abs((day - p).days) > 5 for p in allpk)
                        and not np.isnan(daily[day])]
                if pdy not in daily.index or np.isnan(daily[pdy]) or len(calm) < 5:
                    continue
                t0 = pdy - pd.Timedelta(days=1) + pd.Timedelta(hours=18 + tz)
                if t0 in idx:
                    dark = daily[pdy] < 0.5 * float(np.mean([daily[c] for c in calm]))
                    onsets.append((idx[t0], dark))
            n_on += len(onsets)
            for pol, th in POL.items():
                bat = routine_battery(units, K, th)
                for i, dark in onsets:
                    for d in DS:
                        res.setdefault(("A", pol, d), []).append(attempts(units, i, bat[i], d))
                    a6 = attempts(units, i, bat[i], 6)
                    res.setdefault(("B", pol), []).append((a6, dark))
                    for g in GS:
                        i1 = i - g
                        if i1 < 0:
                            continue
                        B2 = drained_battery(units, i1, bat[i1], 6, th, i)
                        res.setdefault(("C", pol, g), []).append((attempts(units, i, B2, 6), a6))
    L = ["# Revision checks on the trace-driven node", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/revision/node_checks.py (post hoc). Flood onsets: {n_on // 1}; K = {K}; "
         "harvest scale 1; onset 18:00 UTC on the day before the peak date.", "",
         "## A. Alarm-window length (rho = 0.7)", "", "| Policy | " + " | ".join(f"d = {d} h" for d in DS) + " |", "|---|" + "---|" * len(DS)]
    for pol in POL:
        L.append(f"| {pol} | " + " | ".join(f"{np.mean(0.3 ** np.array(res[('A', pol, d)])):.2%}" for d in DS) + " |")
    L += ["", "## B. Storm-correlated link (rho 0.5 on dark peak days, 0.75 otherwise)", ""]
    xs = res[("B", next(iter(POL)))]
    share = np.mean([dk for _, dk in xs])
    rbar = 0.5 * share + 0.75 * (1 - share)
    L += [f"Share of onsets with a dark peak day: {share:.1%}; mean rho {rbar:.3f}.", "",
          "| Policy | correlated rho | constant rho (same mean) |", "|---|---|---|"]
    for pol in POL:
        xs = res[("B", pol)]
        corr = np.mean([(1 - (0.5 if dk else 0.75)) ** a for a, dk in xs])
        const = np.mean([(1 - rbar) ** a for a, _ in xs])
        L.append(f"| {pol} | {corr:.2%} | {const:.2%} |")
    L += ["", "## C. Dead-gateway window g hours before the onset (rho = 0.7 at the second onset)", "",
          "| Policy | no dead window | " + " | ".join(f"g = {g} h" for g in GS) + " |", "|---|---|" + "---|" * len(GS)]
    for pol in POL:
        base = np.mean([0.3 ** b for _, b in res[("C", pol, GS[-1])]])
        L.append(f"| {pol} | {base:.2%} | " + " | ".join(f"{np.mean([0.3 ** a for a, _ in res[('C', pol, g)]]):.2%}" for g in GS) + " |")
    L.append("")
    os.makedirs("results/revision", exist_ok=True)
    open("results/revision/node_checks.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
