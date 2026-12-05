"""Frozen confirmation of the replay rule (docs/REPLAY_FREEZE.md). Do not edit after the freeze (checksums in frozen/FREEZE.txt).

Usage (from Paper7):
  python -I src/confirm/confirm_replay.py c1 frozen/holdout_c1_sample.csv data/holdout/cont results/confirm/c1
  python -I src/confirm/confirm_replay.py c2 <wy2026 sample csv> data/holdout2026/cont results/confirm/c2
  python -I src/confirm/confirm_replay.py smoke data/k1/sample.csv data/k1/cont results/confirm/smoke   (in-sample check only)
Mode c1 and smoke: threshold and sigma from the gauge's own other peaks (leave one out), as in the replay.
Mode c2: threshold and sigma from frozen/c2_site_table.csv (water years 2008-2025 only).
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
from replay import hourly_sq, gaps, q_gap, decide, TOL, ALPHA, BETA  # noqa: E402

GAP = dt.timedelta(hours=2)
H48 = dt.timedelta(hours=48)
CTRL = [-16, -14, -12, -10, -8, -6, 6, 8, 10, 12, 14]
GAMMA = 2
GAMMAS = [1, 1.5, 2, 3, 5, 10]
MIN_CLEARED = 20


def parse(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def window(ts, start):
    end = start + H48
    inside = ts[bisect.bisect_left(ts, start):bisect.bisect_left(ts, end)]
    edges = [start] + inside + [end]
    return inside, any(b - a >= GAP for a, b in zip(edges, edges[1:]))


def qcal_fn():
    tab = json.load(open("frozen/qcal_table.json", encoding="utf-8"))
    QB, cells = tab["QB"], tab["cells"]

    def f(q, T):
        if q >= 1:
            return 1.0
        i = next(k for k in range(len(QB) - 1) if QB[k] <= q < QB[k + 1])
        tc = 0 if T is None else (0 if T <= 4 else 1 if T <= 12 else 2)
        n, e = cells.get(f"{i},{tc}", [0, 0])
        return (e + 0.5) / (n + 1)
    return f


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp_upper(k, n, conf=0.95):
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(k, n, mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def cp_lower(k, n, conf=0.95):
    if k == 0:
        return 0.0
    lo, hi = 0.0, k / n
    for _ in range(60):
        mid = (lo + hi) / 2
        if 1 - binom_cdf(k - 1, n, mid) < 1 - conf:
            lo = mid
        else:
            hi = mid
    return lo


def kappa(rows):
    pk = sum(r["peak_dark"] for r in rows) / len(rows)
    cd = sum(r["ctrl_n"] for r in rows)
    pc = sum(r["ctrl_dark_n"] for r in rows) / cd if cd else float("nan")
    return pk / pc if pc else float("inf")


def boot_kappa(rows, n=2000, seed=1):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    rng = random.Random(seed)
    ks = sorted(k for k in (kappa([r for s in (rng.choice(sites) for _ in sites) for r in by[s]]) for _ in range(n)) if math.isfinite(k))
    return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode, sample_path, cache, outdir = sys.argv[1:5]
    qcal = qcal_fn()
    sample = list(csv.DictReader(open(sample_path, encoding="utf-8")))
    rows, excl = [], {"no file": 0, "empty": 0, "interval>60 min": 0, "no control data": 0, "peak date unknown": 0}
    for i_r, r in enumerate(sample):
        if i_r % 1000 == 0:
            print(f"loading {i_r}/{len(sample)} {dt.datetime.now():%H:%M:%S}", file=sys.stderr, flush=True)
        p = f"{cache}/{r['site']}_{r['peak_date']}.json"
        if not os.path.exists(p):
            excl["no file"] += 1
            continue
        pts = sorted((parse(t), float(v)) for t, v, _ in json.load(open(p, encoding="utf-8"))["rows"] if v not in (None, ""))
        if len(pts) < 10:
            excl["empty"] += 1
            continue
        ts = [t for t, _ in pts]
        step = statistics.median((b - a).total_seconds() / 60 for a, b in zip(ts, ts[1:]))
        if step > 60:
            excl["interval>60 min"] += 1
            continue
        qual = r["qualifier"] or ""
        if "DAYUNKNOWN" in qual or "MONTHUNKNOWN" in qual:
            excl["peak date unknown"] += 1
            continue
        d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
        inside, pdark = window(ts, d)
        ctrl = [window(ts, d + dt.timedelta(days=o)) for o in CTRL]
        if not any(c[0] for c in ctrl):
            excl["no control data"] += 1
            continue
        lat = float(r["lat"]) if r["lat"] else 0.0
        comparable = not any(c in qual for c in ("NOTMAXGH", "DIFFDATUM", "DATUMCHANGE"))
        s2, n2 = hourly_sq(pts, d, d + H48)
        ins = [v for t, v in pts[bisect.bisect_left(ts, d):bisect.bisect_left(ts, d + H48)]]
        rows.append({"site": r["site"], "peak_date": r["peak_date"], "stage": float(r["peak_stage"]),
                     "gl": gaps(pts, d, d + H48), "inmax": max(ins) if ins else None,
                     "peak_dark": int(pdark), "ctrl_n": len(ctrl), "ctrl_dark_n": sum(c[1] for c in ctrl),  # as src/k1/analyze.py
                     "ice": int(lat > 40 and d.month in (12, 1, 2, 3)), "comparable": comparable, "s2": s2, "n2": n2})
    # top-3 per site among analysed peaks (as in analyze.py)
    by = {}
    for o in rows:
        by.setdefault(o["site"], []).append(o)
    for rs in by.values():
        for i, o in enumerate(sorted(rs, key=lambda x: -x["stage"])):
            o["top3"] = int(i < 3)
    prim = [o for o in rows if not o["ice"]]
    table = {}
    if mode == "c2":
        table = {t["site"]: t for t in csv.DictReader(open("frozen/c2_site_table.csv", encoding="utf-8"))}
    # replay rule
    rep = []
    sites = {}
    for o in prim:
        if o["comparable"]:
            sites.setdefault(o["site"], []).append(o)
    for site, rs in sites.items():
        if mode == "c2":
            if site not in table:
                continue
            t = table[site]
            c = float(t["c_median"])
            S, N = float(t["sq_sum"]), float(t["sq_n"])
        else:
            if len(rs) < 5:
                continue
            c = statistics.median(o["stage"] for o in rs)
            S, N = sum(o["s2"] for o in rs), sum(o["n2"] for o in rs)
        for o in rs:
            if mode == "c2":
                sigma = math.sqrt(S / N) if N > 0 else 0.0
            else:
                sigma = math.sqrt((S - o["s2"]) / (N - o["n2"])) if N - o["n2"] > 0 else 0.0
            obs = o["inmax"] is not None and o["inmax"] >= c - TOL
            gl = o["gl"]
            qr = 1 - math.prod(1 - q_gap(a, b, T, res, c, sigma) for a, b, T, res in gl) if gl else 0.0
            qc = 1 - math.prod(1 - (1.0 if a is None else qcal(q_gap(a, b, T, res, c, sigma), T)) for a, b, T, res in gl) if gl else 0.0
            x = {"site": site, "dark": o["peak_dark"], "top3": o["top3"], "E": int(o["stage"] >= c), "obs": int(obs),
                 "R0": "alert" if obs else "clear", "R1": decide(obs, qr, 1)}
            for g in GAMMAS:
                x[f"C{g}"] = decide(obs, qc, g)
            rep.append(x)
    os.makedirs(outdir, exist_ok=True)
    dq = [x for x in rep if x["dark"] and not x["obs"]]
    cq = [x for x in rep if not x["dark"] and not x["obs"]]

    def rate(xs, key):
        cl = [x for x in xs if x[key] == "clear"]
        k = sum(x["E"] for x in cl)
        return k, len(cl)
    L = [f"# Frozen replay confirmation, mode {mode}", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/confirm/confirm_replay.py from {sample_path}. "
         f"Peaks in sample: {len(sample)}; analysed: {len(rows)}; exclusions: {excl}; non-ice: {len(prim)}.", "",
         f"Dark windows without an observed exceedance: {len(dq)} (floods {sum(x['E'] for x in dq)}); complete windows without one: "
         f"{len(cq)} (floods {sum(x['E'] for x in cq)}).", "",
         "| Receiver | cleared | floods cleared | P(flood given clear) | one-sided 95% bounds (lower, upper) | abstained |", "|---|---|---|---|---|---|"]
    res = {}
    for name, key in [("R0 MAR imputation", "R0"), ("R1 raw, Gamma 1", "R1")] + [(f"Calibrated, Gamma {g}", f"C{g}") for g in GAMMAS]:
        k, n = rate(dq, key)
        res[key] = (k, n)
        ab = sum(1 for x in dq if x[key] == "abstain")
        L.append(f"| {name} | {n} | {k} | {k / n:.2%} | {cp_lower(k, n):.2%}, {cp_upper(k, n):.2%} | {ab} |" if n else f"| {name} | 0 | 0 | n/a | n/a | {ab} |")
    # decisions
    k, n = res[f"C{GAMMA}"]
    if n < MIN_CLEARED:
        h1 = "INCONCLUSIVE (fewer than 20 cleared windows)"
    else:
        h1 = "PASS" if (k / n <= ALPHA and cp_upper(k, n) <= 0.10) else "FAIL"
    k0, n0 = res["R0"]
    h2 = ("PASS" if cp_lower(k0, n0) > ALPHA else "FAIL") if n0 else "INCONCLUSIVE"
    top = [o for o in prim if o["top3"]]
    if mode != "c2" and len({o['site'] for o in top}) >= 20:
        kt = kappa(top)
        lo, hi = boot_kappa(top)
        h3 = f"kappa {kt:.2f} (95% CI {lo:.2f}-{hi:.2f}): " + ("PASS" if kt >= 1.5 and lo > 1 else "FAIL")
        ka = kappa(prim)
        la, ha = boot_kappa(prim)
        h3 += f"; all non-ice kappa {ka:.2f} ({la:.2f}-{ha:.2f}) reported"
    else:
        h3 = "not tested in this mode"
    L += ["", "## Pre-registered decisions (docs/REPLAY_FREEZE.md)", "",
          f"- H1 (primary): calibrated rule, Gamma = {GAMMA}: P(flood given clear) <= {ALPHA:.0%} and one-sided 95% upper bound <= 10%: {h1}.",
          f"- H2: MAR imputation fails, lower 95% bound of P(flood given clear) > {ALPHA:.0%}: {h2}.",
          f"- H3: K1 replication in the top-3 stratum (kappa >= 1.5, lower bound > 1): {h3}.", ""]
    open(f"{outdir}/confirm.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
