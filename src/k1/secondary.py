"""K1 secondary analyses, decision and theory calibration (docs/K1_PROTOCOL.md; additions logged there as change 3).

Reads results/k1/peaks.csv (written by src/k1/analyze.py, the pre-registered primary analysis) and the cached windows in
data/k1/cont/. Writes results/k1/k1_decision.md. The primary statistic is not recomputed differently here.

  1. Decision. The protocol rule applied mechanically: PASS if kappa >= 1.5 with the lower 95% bound above 1, overall or in a
     pre-named stratum (top-3 peaks of each site; Gulf and Atlantic states); FAIL if kappa < 1.5 overall and in every
     stratum; otherwise INCONCLUSIVE. Flagged as INTERIM while fewer than all sampled peaks are cached.
  2. Sensitivity A (added after an interim look): values qualified ESTIMATED, EQUIP or FORCEINTERPOLATION are not
     measurements; treat them as missing and recompute kappa.
  3. Sensitivity B (added after an interim look): dark time = share of the 48 h window covered by gaps of >= 2 h (immune to
     changes in the logging rate, which affect the count-based dark fraction).
  4. eta for the theory (Theorem 2): eta_total = P(dark | peak window); eta_excess = P(dark | peak) - P(dark | control);
     eta_miss = share of peaks whose published stage the continuous record missed by more than 0.10 ft; overall and for
     the top-3 peaks of each site, with site-cluster bootstrap 95% intervals; eta_total split by mechanism.
  5. Calibration: worst-case alarm loss beta = eta + P(L) and the understatement factor (P(L) + eta) / P(L) of a receiver
     that ignores eta, for P(L) = 1% and 5%.
Usage (from Paper7): python -I src/k1/secondary.py
"""
import csv
import datetime as dt
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import CTRL, GAP, GULF_ATL, H48, boot, kappa, parse  # noqa: E402

FLAGGED = ("ESTIMATED", "EQUIP", "FORCEINTERPOLATION")
B = 2000


def gap_time(ts, start):
    end = start + H48
    edges = [start] + [t for t in ts if start <= t < end] + [end]
    return sum(((b - a) for a, b in zip(edges, edges[1:]) if b - a >= GAP), dt.timedelta()) / H48


def dark(ts, start):
    end = start + H48
    edges = [start] + [t for t in ts if start <= t < end] + [end]
    return any(b - a >= GAP for a, b in zip(edges, edges[1:]))


def cluster_ci(rows, stat, n=B, seed=7):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    rng = random.Random(seed)
    vals = sorted(stat([r for s in (rng.choice(sites) for _ in sites) for r in by[s]]) for _ in range(n))
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    peaks = list(csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")))
    for r in peaks:
        for k in ("peak_dark", "ctrl_n", "ctrl_dark_n", "ice", "top3", "month"):
            r[k] = int(float(r[k]))
    # Completeness is checked per unique (site, peak date): a peak on 1 October can appear under two water years in the
    # USGS peak file and then shares one cached window file (two such pairs in the sample).
    keys = {(r["site"], r["peak_date"]) for r in csv.DictReader(open("data/k1/sample.csv", encoding="utf-8"))}
    n_sample = len(keys)
    n_cached = sum(os.path.exists(f"data/k1/cont/{s}_{d}.json") for s, d in keys)
    interim = n_cached < n_sample
    prim = [r for r in peaks if not r["ice"]]
    L = [f"# K1 decision, sensitivity analyses and theory calibration{' (INTERIM)' if interim else ''}", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/k1/secondary.py from results/k1/peaks.csv. "
         f"Peaks cached: {n_cached} of {n_sample}. Primary analysis: results/k1/summary.md.", ""]
    if interim:
        L += ["INTERIM: the protocol allows interim looks for monitoring only. The decision below is not the K1 decision.", ""]

    # 1. decision
    strata = {"All non-ice (primary)": prim,
              "Top-3 peaks of each site (pre-named)": [r for r in prim if r["top3"]],
              "Gulf and Atlantic states (pre-named)": [r for r in prim if r["state"] in GULF_ATL]}
    L += ["## 1. Decision rule", "", "| Stratum | Peaks | kappa | 95% CI | meets kappa >= 1.5 and lower bound > 1 |", "|---|---|---|---|---|"]
    met, any_ge15 = [], False
    for name, rows in strata.items():
        _, _, k = kappa(rows)
        lo, hi = boot(rows, B)
        ok = k >= 1.5 and lo > 1
        met.append(ok)
        any_ge15 |= k >= 1.5
        L.append(f"| {name} | {len(rows)} | {k:.2f} | {lo:.2f}-{hi:.2f} | {'yes' if ok else 'no'} |")
    verdict = "PASS" if any(met) else ("FAIL" if not any_ge15 else "INCONCLUSIVE")
    L += ["", f"Verdict by the protocol rule: {verdict}{' (interim, not binding)' if interim else ''}.", ""]

    # 2-3. sensitivity analyses from the raw windows
    sens = []
    for r in peaks:
        f = f"data/k1/cont/{r['site']}_{r['peak_date']}.json"
        if not os.path.exists(f):
            continue
        rows = json.load(open(f, encoding="utf-8"))["rows"]
        ts_all = sorted(parse(t) for t, v, q in rows if v not in (None, ""))
        ts_meas = sorted(parse(t) for t, v, q in rows if v not in (None, "") and not (q and any(x in q for x in FLAGGED)))
        d0 = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
        ctrl = [d0 + dt.timedelta(days=o) for o in CTRL]
        sens.append({"site": r["site"], "ice": r["ice"], "top3": r["top3"],
                     "peak_dark": int(dark(ts_meas, d0)), "ctrl_n": len(ctrl), "ctrl_dark_n": sum(dark(ts_meas, c) for c in ctrl),
                     "gt_peak": gap_time(ts_all, d0), "gt_ctrl": sum(gap_time(ts_all, c) for c in ctrl) / len(ctrl)})
    sp = [x for x in sens if not x["ice"]]
    _, _, kA = kappa(sp)
    loA, hiA = boot(sp, B)
    gp = sum(x["gt_peak"] for x in sp) / len(sp)
    gc = sum(x["gt_ctrl"] for x in sp) / len(sp)
    lo_g, hi_g = cluster_ci(sp, lambda rs: (sum(x["gt_peak"] for x in rs) / len(rs)) / max(1e-12, sum(x["gt_ctrl"] for x in rs) / len(rs)))
    L += ["## 2. Sensitivity analyses (added after an interim look; secondary)", "",
          f"- A, flagged values (ESTIMATED, EQUIP, FORCEINTERPOLATION) treated as missing: kappa = {kA:.2f} (95% CI {loA:.2f}-{hiA:.2f}), "
          f"{len(sp)} non-ice peaks.",
          f"- B, dark time (share of the 48 h covered by gaps >= 2 h): peak windows {gp:.2%}, control windows {gc:.2%}, "
          f"ratio {gp / gc if gc else float('nan'):.2f} (95% CI {lo_g:.2f}-{hi_g:.2f}).", ""]

    # 4. eta
    def eta_total(rs):
        return sum(r["peak_dark"] for r in rs) / len(rs)

    def eta_excess(rs):
        return eta_total(rs) - sum(r["ctrl_dark_n"] for r in rs) / max(1, sum(r["ctrl_n"] for r in rs))

    def eta_miss(rs):
        rs = [r for r in rs if r["captured"] != ""]
        return sum(1 - int(r["captured"]) for r in rs) / max(1, len(rs))

    L += ["## 3. eta for the theory (Theorem 2: worst-case alarm loss = eta + P(L))", "",
          "| Quantity | All non-ice peaks | 95% CI | Top-3 peaks | 95% CI |", "|---|---|---|---|---|"]
    top = [r for r in prim if r["top3"]]
    etas = {}
    for name, f in (("eta_total, P(dark at peak)", eta_total), ("eta_excess, P(dark at peak) - P(dark in control)", eta_excess),
                    ("eta_miss, peak stage missed by > 0.10 ft", eta_miss)):
        a, (alo, ahi) = f(prim), cluster_ci(prim, f)
        t, (tlo, thi) = f(top), cluster_ci(top, f)
        etas[name] = (a, t)
        L.append(f"| {name} | {a:.2%} | {alo:.2%}-{ahi:.2%} | {t:.2%} | {tlo:.2%}-{thi:.2%} |")
    mech = {}
    for r in prim:
        if r["peak_dark"]:
            mech[r["mechanism"] or "unclassified"] = mech.get(r["mechanism"] or "unclassified", 0) + 1
    L += ["", "eta_total by mechanism (non-ice peaks): " + "; ".join(f"{k} {v / len(prim):.2%} ({v} peaks)" for k, v in
                                                               sorted(mech.items(), key=lambda kv: -kv[1])), ""]

    # 5. calibration
    L += ["## 4. Calibration of the certificate", "",
          "| eta source | eta | P(L) = 1%: beta, factor | P(L) = 5%: beta, factor |", "|---|---|---|---|"]
    for name, (a, t) in etas.items():
        for lab, e in (("all", a), ("top-3", t)):
            e = max(e, 0.0)
            L.append(f"| {name.split(',')[0]} ({lab}) | {e:.2%} | {0.01 + e:.2%}, {(0.01 + e) / 0.01:.1f}x | {0.05 + e:.2%}, {(0.05 + e) / 0.05:.1f}x |")
    L += ["", "Reading: beta is the worst-case share of onsets whose alarm is lost; the factor is how much a receiver that "
              "assumes a known loss mechanism (eta = 0) understates the odds of a missed event (Theorem 2(d)).", ""]
    os.makedirs("results/k1", exist_ok=True)
    open("results/k1/k1_decision.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
