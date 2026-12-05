"""Revision checks on the receiver (post hoc, added in response to the 2026-12-05 review; not part of the frozen confirmation).

Reuses the frozen functions without changing them (src/calib/replay.py, src/confirm/confirm_replay.py).
For one sample (k1 = measurement sample, c1 = held-out gauges) it reports:
  1. Selection ratio on the receiver's own scale: P(dark | E = 1) / P(dark | E = 0) over comparable non-ice peak windows
     (E from the published peak file, independent of the record), pooled and Mantel-Haenszel within gauges, with a
     site-cluster bootstrap interval. Under monotone selection bounded by Gamma, this averaged ratio cannot exceed Gamma.
  2. Calibration uncertainty: the frozen rule rerun with each calibration cell replaced by its exact one-sided 95% upper
     bound (Clopper-Pearson), Gamma = 1, 2, 3.
  3. Out-of-sample calibration of the frozen table (meaningful for c1 only): artificial random gaps in complete peak windows,
     generated as in src/calib/calibrated_replay.py, scored with the frozen table; observed against predicted, by cell and by
     subgroup (region, season, drainage tercile, top-3, gap length), overall and in the clearing region of the Gamma = 2 rule.
Writes results/revision/receiver_<mode>.md and receiver_<mode>_masks.csv.
Usage (from Paper7): python -I src/revision/receiver_checks.py k1|c1
"""
import bisect
import csv
import datetime as dt
import json
import math
import os
import random
import statistics
import sys

sys.path.insert(0, "src/calib")
sys.path.insert(0, "src/confirm")
from replay import hourly_sq, gaps, q_gap, decide, odds, TOL, ALPHA  # noqa: E402
from confirm_replay import window, qcal_fn, cp_upper, cp_lower, CTRL, parse  # noqa: E402

GULF_ATL = {"Texas", "Louisiana", "Mississippi", "Alabama", "Florida", "Georgia", "South Carolina", "North Carolina", "Virginia",
            "Maryland", "Delaware", "New Jersey", "New York", "Connecticut", "Rhode Island", "Massachusetts", "New Hampshire", "Maine"}
SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
TS = [2, 3, 4, 6, 8, 12, 16, 24, 32]          # as src/calib/calibrated_replay.py
QB = [0, 1e-6, 1e-4, 1e-3, 1e-2, 0.05, 0.2, 0.5, 1.0001]
MASKS_PER_WINDOW = 3
SEED = 20261205
Q_CLEAR = ALPHA / (ALPHA + 2 * (1 - ALPHA))   # largest q cleared at Gamma = 2: 2 odds(q) = odds(alpha)


def tclass(T):
    return 0 if T is None else (0 if T <= 4 else 1 if T <= 12 else 2)


def qbin(q):
    return next(i for i in range(len(QB) - 1) if QB[i] <= q < QB[i + 1])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1]
    sample_path, cache = {"k1": ("data/k1/sample.csv", "data/k1/cont"),
                          "c1": ("frozen/holdout_c1_sample.csv", "data/holdout/cont")}[mode]
    meta = {m["site"]: m for m in csv.DictReader(open("data/k1/site_meta.csv", encoding="utf-8"))}
    tab = json.load(open("frozen/qcal_table.json", encoding="utf-8"))
    cells = tab["cells"]
    qcal = qcal_fn()

    def qcal_up(q, T):
        if q >= 1:
            return 1.0
        n, e = cells.get(f"{qbin(q)},{tclass(T)}", [0, 0])
        return cp_upper(e, n) if n else 1.0

    sample = list(csv.DictReader(open(sample_path, encoding="utf-8")))
    by_site = {}
    for r in sample:
        by_site.setdefault(r["site"], []).append(r)
    rng = random.Random(SEED)
    rep, masks = [], []
    wpath, mpath = f"results/revision/receiver_{mode}_windows.csv", f"results/revision/receiver_{mode}_masks.csv"
    if len(sys.argv) > 2 and sys.argv[2] == "report":  # reuse the tables of an earlier run
        conv = lambda d: {k: (v if k in ("site", "state", "season") or v in ("clear", "alert", "abstain")
                              else (None if v == "" else float(v) if "." in v or "e" in v else int(v))) for k, v in d.items()}
        rep = [conv(r) for r in csv.DictReader(open(wpath, encoding="utf-8"))]
        masks = [conv(r) for r in csv.DictReader(open(mpath, encoding="utf-8"))]
        by_site = {}
    for i_s, (site, srows) in enumerate(by_site.items()):
        if i_s % 200 == 0:
            print(f"{mode}: site {i_s}/{len(by_site)} {dt.datetime.now():%H:%M:%S}", file=sys.stderr, flush=True)
        m = meta.get(site, {})
        state = srows[0]["state"] or m.get("state", "")
        da = srows[0]["drainage_area"] or m.get("drainage_area", "")
        wins = []
        for r in srows:  # exclusions exactly as the frozen confirmation
            p = f"{cache}/{r['site']}_{r['peak_date']}.json"
            if not os.path.exists(p):
                continue
            pts = sorted((parse(t), float(v)) for t, v, _ in json.load(open(p, encoding="utf-8"))["rows"] if v not in (None, ""))
            if len(pts) < 10:
                continue
            ts = [t for t, _ in pts]
            step = statistics.median((b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:]))
            qual = r["qualifier"] or ""
            if step > 60 or "DAYUNKNOWN" in qual or "MONTHUNKNOWN" in qual:
                continue
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            inside, pdark = window(ts, d)
            if not any(window(ts, d + dt.timedelta(days=o))[0] for o in CTRL):
                continue
            lat = float(r["lat"]) if r["lat"] else 0.0
            wins.append({"r": r, "pts": pts, "ts": ts, "d": d, "dark": int(pdark), "stage": float(r["peak_stage"]),
                         "ice": int(lat > 40 and d.month in (12, 1, 2, 3)),
                         "comparable": not any(c in qual for c in ("NOTMAXGH", "DIFFDATUM", "DATUMCHANGE"))})
        for i, w in enumerate(sorted(wins, key=lambda x: -x["stage"])):
            w["top3"] = int(i < 3)
        rs = [w for w in wins if not w["ice"] and w["comparable"]]
        if len(rs) < 5:
            continue
        c = statistics.median(w["stage"] for w in rs)
        for w in rs:
            w["s2"], w["n2"] = hourly_sq(w["pts"], w["d"], w["d"] + dt.timedelta(hours=48))
        S, N = sum(w["s2"] for w in rs), sum(w["n2"] for w in rs)
        for w in rs:
            pts, ts, d = w["pts"], w["ts"], w["d"]
            sigma = math.sqrt((S - w["s2"]) / (N - w["n2"])) if N - w["n2"] > 0 else 0.0
            ins = pts[bisect.bisect_left(ts, d):bisect.bisect_left(ts, d + dt.timedelta(hours=48))]
            obs = bool(ins) and max(v for _, v in ins) >= c - TOL
            gl = gaps(pts, d, d + dt.timedelta(hours=48))
            qraw = [q_gap(a, b, T, res, c, sigma) for a, b, T, res in gl]
            qc = 1 - math.prod(1 - (1.0 if g[0] is None else qcal(q, g[2])) for g, q in zip(gl, qraw)) if gl else 0.0
            qu = 1 - math.prod(1 - (1.0 if g[0] is None else qcal_up(q, g[2])) for g, q in zip(gl, qraw)) if gl else 0.0
            qs = min(1.0, sum((1.0 if g[0] is None else qcal_up(q, g[2])) for g, q in zip(gl, qraw))) if gl else 0.0
            sub = {"site": site, "state": state, "gulf": int(state in GULF_ATL), "season": SEASON[d.month],
                   "da": float(da) if da else None, "top3": w["top3"]}
            x = dict(sub, dark=w["dark"], E=int(w["stage"] >= c), obs=int(obs), qc=qc, qu=qu, ngap=len(gl))
            for g in (1, 2, 3):
                x[f"C{g}"] = decide(obs, qc, g)
                x[f"U{g}"] = decide(obs, qu, g)
                x[f"S{g}"] = decide(obs, qs, g)
            rep.append(x)
            if w["dark"] or len(ins) < 20 or sigma <= 0:
                continue
            for _ in range(MASKS_PER_WINDOW):  # artificial random gaps, as src/calib/calibrated_replay.py
                T = rng.choice(TS)
                g0 = d + dt.timedelta(hours=rng.uniform(0, 48 - T))
                g1 = g0 + dt.timedelta(hours=T)
                hidden = [v for t, v in ins if g0 <= t < g1]
                seen = [v for t, v in ins if not (g0 <= t < g1)]
                j0, j1 = bisect.bisect_left(ts, g0), bisect.bisect_left(ts, g1)
                if not hidden or j0 == 0 or j1 >= len(pts) or (seen and max(seen) >= c - TOL):
                    continue
                q = q_gap(pts[j0 - 1][1], pts[j1][1], T, True, c, sigma)
                masks.append(dict(sub, T=T, tc=tclass(T), qb=qbin(q), qraw=q, qcal=qcal(q, T),
                                  hit=int(max(hidden) >= c - TOL)))
    os.makedirs("results/revision", exist_ok=True)
    if by_site:
        for path, tab_ in ((mpath, masks), (wpath, rep)):
            with open(path, "w", newline="", encoding="utf-8") as fh:
                wr = csv.DictWriter(fh, fieldnames=list(tab_[0]))
                wr.writeheader()
                wr.writerows(tab_)

    def boot(rows, f, n=2000, seed=1):
        by = {}
        for r in rows:
            by.setdefault(r["site"], []).append(r)
        sites = list(by)
        g = random.Random(seed)
        v = sorted(x for x in (f([r for s in (g.choice(sites) for _ in sites) for r in by[s]]) for _ in range(n)) if math.isfinite(x))
        if len(v) < 0.9 * n:  # undefined in too many resamples (e.g. no non-flood windows within gauges)
            return float("nan"), float("nan")
        return v[int(0.025 * len(v))], v[int(0.975 * len(v)) - 1]

    def rr(rows):
        e1 = [r for r in rows if r["E"]]
        e0 = [r for r in rows if not r["E"]]
        p1 = sum(r["dark"] for r in e1) / len(e1) if e1 else float("nan")
        p0 = sum(r["dark"] for r in e0) / len(e0) if e0 else float("nan")
        return p1 / p0 if p0 else float("inf")

    def mh(rows):  # Mantel-Haenszel risk ratio of darkness, flood vs no flood, within gauges
        by = {}
        for r in rows:
            by.setdefault(r["site"], []).append(r)
        num = den = 0.0
        for rs in by.values():
            n1 = sum(r["E"] for r in rs)
            n0 = len(rs) - n1
            a = sum(r["dark"] for r in rs if r["E"])
            b = sum(r["dark"] for r in rs if not r["E"])
            num += a * n0 / len(rs)
            den += b * n1 / len(rs)
        return num / den if den else float("inf")

    L = [f"# Revision checks on the receiver, sample {mode}", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/revision/receiver_checks.py (post hoc; the frozen files are unchanged).", "",
         f"Comparable non-ice peak windows at gauges with >= 5 of them: {len(rep)} at {len({r['site'] for r in rep})} gauges; "
         f"floods (E = 1): {sum(r['E'] for r in rep)}; dark: {sum(r['dark'] for r in rep)}.", "",
         "## 1. Selection ratio on the receiver's scale, P(dark | E = 1) / P(dark | E = 0)", "",
         "| Windows | n | P(dark, E = 1) | P(dark, E = 0) | ratio (95% CI) | Mantel-Haenszel within gauges (95% CI) |", "|---|---|---|---|---|---|"]
    for name, rows in (("All", rep), ("Top-3 peaks", [r for r in rep if r["top3"]]), ("Other peaks", [r for r in rep if not r["top3"]])):
        e1 = [r for r in rows if r["E"]]
        e0 = [r for r in rows if not r["E"]]
        if not e1 or not e0:
            L.append(f"| {name} | {len(rows)} | flood windows {len(e1)}, non-flood {len(e0)}: ratio undefined | - | - | - |")
            continue
        a, b = boot(rows, rr)
        ma, mb = boot(rows, mh)
        L.append(f"| {name} | {len(rows)} | {sum(r['dark'] for r in e1) / len(e1):.2%} | {sum(r['dark'] for r in e0) / len(e0):.2%} | "
                 f"{rr(rows):.2f} ({a:.2f}-{b:.2f}) | {mh(rows):.2f} ({ma:.2f}-{mb:.2f}) |")

    dq = [r for r in rep if r["dark"] and not r["obs"]]
    L += ["", f"## 2. Calibration uncertainty: cells at their one-sided 95% upper bound", "",
          f"Dark windows without an observed exceedance: {len(dq)} (floods {sum(r['E'] for r in dq)}).", "",
          "| Rule | Gamma | cleared | floods cleared | upper 95% bound | abstained |", "|---|---|---|---|---|---|"]
    for lab, key in (("Frozen table (smoothed rates)", "C"), ("Cell upper bounds", "U"), ("Cell upper bounds, gaps combined by Boole's bound", "S")):
        for g in (1, 2, 3):
            cl = [r for r in dq if r[f"{key}{g}"] == "clear"]
            k = sum(r["E"] for r in cl)
            ab = sum(1 for r in dq if r[f"{key}{g}"] == "abstain")
            L.append(f"| {lab} | {g} | {len(cl)} | {k} | {cp_upper(k, len(cl)):.2%} | {ab} |" if cl else f"| {lab} | {g} | 0 | 0 | - | {ab} |")
    same = sum(1 for r in dq if (r["C2"] == "clear") == (r["U2"] == "clear"))
    same_s = sum(1 for r in dq if (r["C2"] == "clear") == (r["S2"] == "clear"))
    L.append(f"\nWindows with the same clear/not-clear decision at Gamma = 2: frozen vs upper bounds {same}/{len(dq)}; "
             f"frozen vs upper bounds with Boole's bound {same_s}/{len(dq)}. Cleared windows with more than one gap "
             f"(frozen, Gamma 2): {sum(1 for r in dq if r['C2'] == 'clear' and r['ngap'] > 1)}.")
    clr_cells = sorted(k for k, (n, e) in cells.items() if (e + 0.5) / (n + 1) <= Q_CLEAR)
    L += ["", f"Cells whose smoothed rate admits clearing at Gamma = 2 (q <= {Q_CLEAR:.4f}): "
          + "; ".join(f"{k}: {cells[k][1]}/{cells[k][0]}, rate {(cells[k][1] + 0.5) / (cells[k][0] + 1):.3%}, upper {cp_upper(cells[k][1], cells[k][0]):.3%}" for k in clr_cells), ""]

    # 3. calibration of the frozen table on artificial gaps of this sample
    das = sorted(x["da"] for x in masks if x["da"] is not None)
    t1, t2 = das[len(das) // 3], das[2 * len(das) // 3]
    for x in masks:
        x["dat"] = "" if x["da"] is None else ("lower" if x["da"] < t1 else "middle" if x["da"] < t2 else "upper")
    L += [f"## 3. Frozen calibration table scored on artificial random gaps of sample {mode}"
          + (" (out of sample)" if mode == "c1" else " (in sample: the table was fitted on this sample)"), "",
          f"Gaps: {len(masks)}; observed crossings {sum(x['hit'] for x in masks)} ({sum(x['hit'] for x in masks) / len(masks):.2%}); "
          f"predicted {sum(x['qcal'] for x in masks) / len(masks):.2%}.", "",
          "### By cell (raw-forecast bin x gap length)", "", "| Cell | n | predicted (frozen) | observed | 95% interval (exact) |", "|---|---|---|---|---|"]
    keys = sorted({(x["qb"], x["tc"]) for x in masks})
    for qb, tc in keys:
        xs = [x for x in masks if x["qb"] == qb and x["tc"] == tc]
        k = sum(x["hit"] for x in xs)
        L.append(f"| {QB[qb]:g}-{min(QB[qb + 1], 1):g}, {['<=4 h', '4-12 h', '>12 h'][tc]} | {len(xs)} | {statistics.mean(x['qcal'] for x in xs):.2%} | "
                 f"{k / len(xs):.2%} | {cp_lower(k, len(xs), 0.975):.2%}-{cp_upper(k, len(xs), 0.975):.2%} |")
    groups = [("All", lambda x: True), ("Gulf and Atlantic states", lambda x: x["gulf"] == 1), ("Other states", lambda x: x["gulf"] == 0 and x["state"]),
              ("Winter (DJF)", lambda x: x["season"] == "DJF"), ("Spring (MAM)", lambda x: x["season"] == "MAM"),
              ("Summer (JJA)", lambda x: x["season"] == "JJA"), ("Autumn (SON)", lambda x: x["season"] == "SON"),
              ("Drainage, lower third", lambda x: x["dat"] == "lower"), ("Drainage, middle third", lambda x: x["dat"] == "middle"),
              ("Drainage, upper third", lambda x: x["dat"] == "upper"), ("Top-3 peaks", lambda x: x["top3"] == 1),
              ("Other peaks", lambda x: x["top3"] == 0), ("Gap <= 4 h", lambda x: x["tc"] == 0), ("Gap 4-12 h", lambda x: x["tc"] == 1),
              ("Gap > 12 h", lambda x: x["tc"] == 2)]
    L += ["", "### By subgroup", "",
          "| Subgroup | gaps | predicted | observed | observed/predicted | clearing region (q <= threshold): gaps, observed, exact upper 95% |",
          "|---|---|---|---|---|---|"]
    for name, f in groups:
        xs = [x for x in masks if f(x)]
        if not xs:
            continue
        k = sum(x["hit"] for x in xs)
        pr = statistics.mean(x["qcal"] for x in xs)
        cr = [x for x in xs if x["qcal"] <= Q_CLEAR]
        kc = sum(x["hit"] for x in cr)
        crs = f"{len(cr)}, {kc / len(cr):.2%}, {cp_upper(kc, len(cr)):.2%}" if cr else "0"
        L.append(f"| {name} | {len(xs)} | {pr:.2%} | {k / len(xs):.2%} | {k / len(xs) / pr:.2f} | {crs} |")
    L.append("")
    open(f"results/revision/receiver_{mode}.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
