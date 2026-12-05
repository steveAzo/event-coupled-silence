"""Revision checks on the measurement (post hoc, added in response to the 2026-12-05 review).

1. Sample flow: frame -> sample -> exclusions -> primary set -> top-3 stratum -> replay set, with the gauges lost at each step.
2. Estimand: the primary kappa pools peak windows (peak-weighted). Gauge-weighted kappa = mean over gauges of the peak-window
   dark share / mean over gauges of the control dark share, site-cluster bootstrap.
3. Wet controls: control windows whose observed record reaches the gauge's alarm threshold c (median comparable non-ice peak
   stage, as in the replay). Dark rate in wet and dry controls; kappa with wet controls removed.
Reads data/k1/frame.csv, data/k1/sample.csv, results/k1/peaks.csv, data/k1/cont/. Writes results/revision/k1_checks.md.
Usage (from Paper7): python -I src/revision/k1_checks.py
"""
import bisect
from collections import Counter
import csv
import datetime as dt
import json
import math
import random
import statistics
import sys

CTRL = [-16, -14, -12, -10, -8, -6, 6, 8, 10, 12, 14]
GAP = dt.timedelta(hours=2)
H48 = dt.timedelta(hours=48)
TOL = 0.10


def parse(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def window(ts, start):
    end = start + H48
    i0, i1 = bisect.bisect_left(ts, start), bisect.bisect_left(ts, end)
    edges = [start] + ts[i0:i1] + [end]
    return i0, i1, any(b - a >= GAP for a, b in zip(edges, edges[1:]))


def boot(rows, f, n=2000, seed=1):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    g = random.Random(seed)
    v = sorted(x for x in (f([r for s in (g.choice(sites) for _ in sites) for r in by[s]]) for _ in range(n)) if math.isfinite(x))
    return v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]


def kappa(rows):
    pk = sum(r["peak_dark"] for r in rows) / len(rows)
    cd = sum(r["ctrl_n"] for r in rows)
    pc = sum(r["ctrl_dark_n"] for r in rows) / cd if cd else float("nan")
    return pk / pc if pc else float("inf")


def kappa_gw(rows):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    p = [sum(r["peak_dark"] for r in rs) / len(rs) for rs in by.values()]
    c = [sum(r["ctrl_dark_n"] for r in rs) / max(1, sum(r["ctrl_n"] for r in rs)) for rs in by.values()]
    return statistics.mean(p) / statistics.mean(c) if statistics.mean(c) else float("inf")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    frame = list(csv.DictReader(open("data/k1/frame.csv", encoding="utf-8")))
    sample = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    peaks = list(csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")))
    for r in peaks:
        for k in ("peak_dark", "ctrl_n", "ctrl_dark_n", "top3", "ice"):
            r[k] = int(float(r[k]))
    s_sites = {r["site"] for r in sample}
    a_sites = {r["site"] for r in peaks}
    prim = [r for r in peaks if not r["ice"]]
    p_sites = {r["site"] for r in prim}
    top = [r for r in prim if r["top3"]]
    uniq = {(r["site"], r["peak_date"]) for r in sample}
    L = ["# Revision checks on the measurement (K1)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/revision/k1_checks.py (post hoc).", "",
         "## 1. Sample flow", "",
         f"- Frame gauges (at least five frame peaks): {sum(1 for n in Counter(r['site'] for r in frame).values() if n >= 5)}.",
         f"- Sample: {len(s_sites)} gauges, {len(sample)} peak rows ({len(uniq)} unique gauge-dates).",
         f"- Analysed after exclusions: {len(peaks)} peaks at {len(a_sites)} gauges; lost gauges: {sorted(s_sites - a_sites)}.",
         f"- Ice-season peaks: {sum(r['ice'] for r in peaks)}; primary non-ice set: {len(prim)} peaks at {len(p_sites)} gauges; "
         f"gauges with only ice-season analysed peaks: {sorted(a_sites - p_sites)}.",
         f"- Top-3 stratum: the three largest analysed peaks of each gauge by published stage (all seasons), ice-season ones then "
         f"excluded: {len(top)} peaks at {len({r['site'] for r in top})} gauges. Gauges by number of non-ice top-3 peaks: "
         + ", ".join(f"{k}: {v}" for k, v in sorted(
             __import__('collections').Counter(sum(1 for r in top if r['site'] == s) for s in p_sites).items())) + "."]
    by = {}
    for r in sample:
        by.setdefault(r["site"], 0)
        by[r["site"]] += 1
    lost = sorted(s_sites - p_sites)
    for s in lost:
        L.append(f"  - {s}: {by[s]} sample peaks, {sum(1 for r in peaks if r['site'] == s)} analysed, "
                 f"{sum(1 for r in prim if r['site'] == s)} non-ice.")
    comp = [r for r in prim if r["captured"] != ""]
    cs = {}
    for r in comp:
        cs.setdefault(r["site"], []).append(r)
    cs = {s: v for s, v in cs.items() if len(v) >= 5}
    L += [f"- Replay set: comparable non-ice peaks (qualifier not NOTMAXGH, DIFFDATUM or DATUMCHANGE) at gauges with at least five: "
          f"{sum(len(v) for v in cs.values())} windows at {len(cs)} gauges (non-comparable peaks: {len(prim) - len(comp)}).", ""]

    L += ["## 2. Peak-weighted and gauge-weighted coupling", "",
          "| Stratum | peak-weighted kappa (95% CI) | gauge-weighted kappa (95% CI) |", "|---|---|---|"]
    for name, rows in (("All non-ice", prim), ("Top-3 peaks", top), ("Other peaks", [r for r in prim if not r["top3"]])):
        a, b = boot(rows, kappa)
        ga, gb = boot(rows, kappa_gw)
        L.append(f"| {name} | {kappa(rows):.2f} ({a:.2f}-{b:.2f}) | {kappa_gw(rows):.2f} ({ga:.2f}-{gb:.2f}) |")
    L.append("")

    # 3. wet controls
    out = []
    for i_s, (site, rs) in enumerate(cs.items()):
        if i_s % 200 == 0:
            print(f"site {i_s}/{len(cs)} {dt.datetime.now():%H:%M:%S}", file=sys.stderr, flush=True)
        c = statistics.median(float(r["peak_stage"]) for r in rs)
        for r in rs:
            rows = json.load(open(f"data/k1/cont/{site}_{r['peak_date']}.json", encoding="utf-8"))["rows"]
            pts = sorted((parse(t), float(v)) for t, v, _ in rows if v not in (None, ""))
            ts = [t for t, _ in pts]
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            cw = []
            for o in CTRL:
                i0, i1, dark = window(ts, d + dt.timedelta(days=o))
                if i1 > i0:
                    mx = max(v for _, v in pts[i0:i1])
                    cw.append((dark, mx >= c - TOL))
                else:
                    cw.append((dark, None))
            out.append({"site": site, "peak_dark": r["peak_dark"], "top3": r["top3"], "cw": cw})
    allc = [x for o in out for x in o["cw"]]
    wet = [x for x in allc if x[1] is True]
    dry = [x for x in allc if x[1] is False]
    emp = [x for x in allc if x[1] is None]
    L += ["## 3. Wet control windows (observed record reaches the alarm threshold c)", "",
          f"Replay set: {len(out)} peaks, {len(allc)} control windows. Wet: {len(wet)} ({len(wet) / len(allc):.2%}); dry: {len(dry)}; "
          f"no record in the window: {len(emp)}.",
          f"Dark rate: wet controls {sum(x[0] for x in wet) / len(wet):.2%}, dry controls {sum(x[0] for x in dry) / len(dry):.2%} "
          f"(windows with no record are dark by definition and are kept with the dry ones below).", "",
          "| Stratum | kappa, all controls (95% CI) | kappa, wet controls removed (95% CI) |", "|---|---|---|"]

    def rows_for(sel, drop_wet):
        res = []
        for o in out:
            if not sel(o):
                continue
            cw = [x for x in o["cw"] if not (drop_wet and x[1] is True)]
            res.append({"site": o["site"], "peak_dark": o["peak_dark"], "ctrl_n": len(cw), "ctrl_dark_n": sum(x[0] for x in cw)})
        return res
    for name, sel in (("All (replay set)", lambda o: True), ("Top-3 peaks", lambda o: o["top3"] == 1)):
        r0, r1 = rows_for(sel, False), rows_for(sel, True)
        a0, b0 = boot(r0, kappa)
        a1, b1 = boot(r1, kappa)
        L.append(f"| {name} | {kappa(r0):.2f} ({a0:.2f}-{b0:.2f}) | {kappa(r1):.2f} ({a1:.2f}-{b1:.2f}) |")
    L.append("")
    open("results/revision/k1_checks.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
