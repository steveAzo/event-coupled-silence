"""K1 step 3: coupling ratio of data loss to annual flood peaks (docs/K1_PROTOCOL.md).

Reads data/k1/sample.csv and the cached windows in data/k1/cont/. Writes
  results/k1/peaks.csv    one row per analysed peak (window measures, strata)
  results/k1/summary.md   primary statistic with site-cluster bootstrap CI, secondary measures, strata
Usage (from Paper7): python -I src/k1/analyze.py
"""
import csv
import datetime as dt
import json
import os
import random
import statistics
import sys

GULF_ATL = {"Texas", "Louisiana", "Mississippi", "Alabama", "Florida", "Georgia", "South Carolina", "North Carolina", "Virginia",
            "Maryland", "Delaware", "New Jersey", "New York", "Connecticut", "Rhode Island", "Massachusetts", "New Hampshire", "Maine"}
CTRL = [-16, -14, -12, -10, -8, -6, 6, 8, 10, 12, 14]
GAP = dt.timedelta(hours=2)
H48 = dt.timedelta(hours=48)


def parse(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def window(ts, start):
    """Times inside [start, start+48h); dark if any gap >= 2 h (window edges count)."""
    end = start + H48
    inside = [t for t in ts if start <= t < end]
    edges = [start] + inside + [end]
    dark = any(b - a >= GAP for a, b in zip(edges, edges[1:]))
    return inside, dark


def kappa(rows):
    pk = sum(r["peak_dark"] for r in rows) / len(rows)
    cn = sum(r["ctrl_dark_n"] for r in rows)
    cd = sum(r["ctrl_n"] for r in rows)
    pc = cn / cd if cd else float("nan")
    if not pc:
        return pk, pc, (float("inf") if pk else float("nan"))
    return pk, pc, pk / pc


def boot(rows, n=2000, seed=1):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    rng = random.Random(seed)
    ks = []
    for _ in range(n):
        smp = [r for s in (rng.choice(sites) for _ in sites) for r in by[s]]
        k = kappa(smp)[2]
        if k == k and k != float("inf"):
            ks.append(k)
    ks.sort()
    return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def line(name, rows, ci=True):
    if not rows:
        return f"| {name} | 0 | 0 | - | - | - | - |"
    pk, pc, k = kappa(rows)
    lo, hi = boot(rows, 1000) if ci and len({r['site'] for r in rows}) >= 20 else (float("nan"), float("nan"))
    return f"| {name} | {len({r['site'] for r in rows})} | {len(rows)} | {pk:.2%} | {pc:.2%} | {k:.2f} | {lo:.2f}-{hi:.2f} |"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sample = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    meta = {m["site"]: m for m in csv.DictReader(open("data/k1/site_meta.csv", encoding="utf-8"))} \
        if os.path.exists("data/k1/site_meta.csv") else {}
    for r in sample:  # the peaks collection returns state and drainage area as null; take them from site metadata
        m = meta.get(r["site"], {})
        r["state"] = r["state"] or m.get("state", "")
        r["drainage_area"] = r["drainage_area"] or m.get("drainage_area", "")
    out, excl = [], {"no file": 0, "interval>60 min": 0, "no control data": 0, "empty": 0}
    for r in sample:
        path = f"data/k1/cont/{r['site']}_{r['peak_date']}.json"
        if not os.path.exists(path):
            excl["no file"] += 1
            continue
        rows = json.load(open(path, encoding="utf-8"))["rows"]
        pts = sorted((parse(t), float(v)) for t, v, _ in rows if v not in (None, ""))
        if len(pts) < 10:
            excl["empty"] += 1
            continue
        ts = [t for t, _ in pts]
        step = statistics.median((b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:]))
        if step > 60:
            excl["interval>60 min"] += 1
            continue
        d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
        inside, pdark = window(ts, d)
        ctrl = [window(ts, d + dt.timedelta(days=o)) for o in CTRL]
        if not any(c[0] for c in ctrl):
            excl["no control data"] += 1
            continue
        slots = 48 * 60 / step
        vals = {t: v for t, v in pts}
        pmax = max((vals[t] for t in inside), default=None)
        stage = float(r["peak_stage"])
        qual = r["qualifier"] or ""
        if "DAYUNKNOWN" in qual or "MONTHUNKNOWN" in qual:
            excl["peak date unknown"] = excl.get("peak date unknown", 0) + 1
            continue
        not_max = any(c in qual for c in ("NOTMAXGH", "DIFFDATUM", "DATUMCHANGE"))
        captured = "" if not_max else int(pmax is not None and pmax >= stage - 0.10)
        mech = ""
        if pdark:
            edges = [d] + inside + [d + H48]
            first = next(i for i, (a, b) in enumerate(zip(edges, edges[1:])) if b - a >= GAP)
            last = vals.get(edges[first]) if first > 0 else None
            om = float(r["op_max"]) if r["op_max"] else None
            if om is not None and ((last is not None and last >= om - 0.5) or stage > om):
                mech = "saturation"
            elif last is None:
                mech = "dark from window start"
            else:
                mech = "failure/other"
        lat = float(r["lat"]) if r["lat"] else 0.0
        out.append({"site": r["site"], "peak_date": r["peak_date"], "state": r["state"], "lat": lat,
                    "drainage_area": r["drainage_area"], "peak_stage": stage, "step_min": step,
                    "peak_dark": int(pdark), "peak_dark_frac": max(0.0, 1 - len(inside) / slots),
                    "ctrl_n": len(ctrl), "ctrl_dark_n": sum(c[1] for c in ctrl),
                    "ctrl_dark_frac": statistics.mean(max(0.0, 1 - len(c[0]) / slots) for c in ctrl),
                    "captured": captured, "mechanism": mech,
                    "ice": int(lat > 40 and d.month in (12, 1, 2, 3)), "month": d.month})
    # top-3 peaks per site
    by = {}
    for o in out:
        by.setdefault(o["site"], []).append(o)
    for rs in by.values():
        for i, o in enumerate(sorted(rs, key=lambda x: -x["peak_stage"])):
            o["top3"] = int(i < 3)
    os.makedirs("results/k1", exist_ok=True)
    with open("results/k1/peaks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    prim = [o for o in out if not o["ice"]]
    pk, pc, k = kappa(prim)
    lo, hi = boot(prim)
    das = sorted(float(o["drainage_area"]) for o in prim if o["drainage_area"])
    t1, t2 = (das[len(das) // 3], das[2 * len(das) // 3]) if len(das) >= 3 else (float("inf"), float("inf"))
    season = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
    L = ["# K1 result: coupling of data loss to annual flood peaks", "",
         f"Generated by src/k1/analyze.py on {dt.date.today()}. Protocol: docs/K1_PROTOCOL.md.", "",
         f"Exclusions: {excl}; ice-season peaks (own stratum): {sum(o['ice'] for o in out)}.", "",
         f"Primary (non-ice): {len({o['site'] for o in prim})} sites, {len(prim)} peaks. "
         f"P(dark | peak window) = {pk:.2%}; P(dark | control window) = {pc:.2%}; "
         f"kappa = {k:.2f} (site-cluster bootstrap 95% CI {lo:.2f}-{hi:.2f}).", "",
         f"Dark fraction: peak windows {statistics.mean(o['peak_dark_frac'] for o in prim):.2%}, "
         f"control windows {statistics.mean(o['ctrl_dark_frac'] for o in prim):.2%}.", ""]
    cap = [o for o in prim if o["captured"] != ""]
    L.append(f"Peak not captured by the continuous record (max in peak window more than 0.10 ft below the published peak): "
             f"{sum(1 - o['captured'] for o in cap)}/{len(cap)} = {sum(1 - o['captured'] for o in cap) / len(cap):.2%}.")
    L += ["", "| Stratum | Sites | Peaks | P(dark, peak) | P(dark, control) | kappa | 95% CI |", "|---|---|---|---|---|---|---|",
          line("All non-ice (primary)", prim, ci=False) + "  (CI above)",
          line("Top-3 peaks of each site", [o for o in prim if o["top3"]]),
          line("Other peaks", [o for o in prim if not o["top3"]]),
          line("Gulf and Atlantic states", [o for o in prim if o["state"] in GULF_ATL]),
          line("Other states", [o for o in prim if o["state"] not in GULF_ATL]),
          line("Drainage area, lower third", [o for o in prim if o["drainage_area"] and float(o["drainage_area"]) < t1]),
          line("Drainage area, middle third", [o for o in prim if o["drainage_area"] and t1 <= float(o["drainage_area"]) < t2]),
          line("Drainage area, upper third", [o for o in prim if o["drainage_area"] and float(o["drainage_area"]) >= t2])]
    for s in ("DJF", "MAM", "JJA", "SON"):
        L.append(line(f"Season {s}", [o for o in prim if season[o["month"]] == s]))
    L.append(line("Ice season (excluded from primary)", [o for o in out if o["ice"]]))
    L += ["", "Mechanism of dark peak windows (non-ice):", ""]
    from collections import Counter
    for m, n in Counter(o["mechanism"] for o in prim if o["peak_dark"]).most_common():
        L.append(f"- {m}: {n}")
    ks = []
    for s, rs in by.items():
        rs = [o for o in rs if not o["ice"]]
        if rs and sum(o["ctrl_dark_n"] for o in rs):
            ks.append(kappa(rs)[2])
    ks.sort()
    if ks:
        L += ["", f"Per-site kappa (sites with any dark control window, n = {len(ks)}): median {statistics.median(ks):.2f}, "
                  f"IQR {ks[len(ks) // 4]:.2f}-{ks[3 * len(ks) // 4]:.2f}, share above 1: {sum(x > 1 for x in ks) / len(ks):.2%}."]
    open("results/k1/summary.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
