"""Part A of docs/CALIBRATION_REPLAY_PROTOCOL.md: replay of three receivers on the K1 peak windows.

R0 MAR imputation (alert iff the record reaches the threshold), R1 known-mechanism three-way rule (Gamma = 1),
R2 certified three-way rule (Gamma = 2; curve over Gamma). Truth: published annual peak stage >= site threshold c.
Reads results/k1/peaks.csv, data/k1/sample.csv, data/k1/cont/*.json. Writes results/calib/replay.md and
results/calib/replay_windows.csv.
Usage (from Paper7): python -I src/calib/replay.py
"""
import csv
import datetime as dt
import json
import math
import os
import random
import statistics
import sys

H = dt.timedelta(hours=1)
GAP = dt.timedelta(hours=2)
H48 = dt.timedelta(hours=48)
TOL = 0.10
ALPHA, BETA = 0.05, 0.5
GAMMAS = [1, 1.5, 2, 3, 5, 10]
G_PRIMARY = 2


def parse(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def odds(p):
    return p / (1 - p) if p < 1 else float("inf")


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def load(site, date):
    rows = json.load(open(f"data/k1/cont/{site}_{date}.json", encoding="utf-8"))["rows"]
    return sorted((parse(t), float(v)) for t, v, _ in rows if v not in (None, ""))


def hourly_sq(pts, start, end):
    vals = dict(pts)
    s = n = 0
    for t, v in pts:
        if start <= t < end and t.minute == 0 and (t + H) in vals:
            s += (vals[t + H] - v) ** 2
            n += 1
    return s, n


def gaps(pts, start, end):
    """Gaps >= 2 h overlapping [start, end): (a, b, T_hours, resumed); a or b None when missing."""
    out = []
    if pts[0][0] >= start + GAP:  # nothing before the window and a late first value: no anchor
        out.append((None, pts[0][1], None, True))
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 >= end:
            break
        if t1 - t0 >= GAP and t1 > start:
            out.append((v0, v1, (t1 - t0).total_seconds() / 3600, True))
    t_last, v_last = pts[-1]
    if end - t_last >= GAP:  # the record never resumes within the cached span
        out.append((v_last, None, (end - t_last).total_seconds() / 3600, False))
    return out


def q_gap(a, b, T, resumed, c, sigma):
    if a is None or sigma <= 0:
        return 1.0
    if a >= c or (resumed and b is not None and b >= c):
        return 1.0
    if resumed:
        return math.exp(-2 * (c - a) * (c - b) / (sigma ** 2 * T))
    return min(1.0, 2 * (1 - phi((c - a) / (sigma * math.sqrt(T)))))


def decide(obs_exc, q, gamma):
    if obs_exc or q >= BETA:
        return "alert"
    if q < 1 and gamma * odds(q) <= odds(ALPHA):
        return "clear"
    return "abstain"


def boot_rate(rows, num, den, n=2000, seed=1):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        smp = [r for s in (rng.choice(sites) for _ in sites) for r in by[s]]
        d = sum(1 for r in smp if den(r))
        if d:
            vals.append(sum(1 for r in smp if den(r) and num(r)) / d)
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    peaks = [r for r in csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8"))
             if r["ice"] == "0" and r["captured"] != ""]
    by_site = {}
    for r in peaks:
        by_site.setdefault(r["site"], []).append(r)
    by_site = {s: v for s, v in by_site.items() if len(v) >= 5}
    out = []
    for site, rs in by_site.items():
        stages = sorted(float(r["peak_stage"]) for r in rs)
        c_med = statistics.median(stages)
        c_67 = stages[min(len(stages) - 1, int(round(0.67 * (len(stages) - 1))))]
        wins = []
        for r in rs:
            pts = load(site, r["peak_date"])
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            s2, n2 = hourly_sq(pts, d, d + H48)
            wins.append((r, pts, d, s2, n2))
        S = sum(w[3] for w in wins)
        N = sum(w[4] for w in wins)
        for r, pts, d, s2, n2 in wins:
            sigma = math.sqrt((S - s2) / (N - n2)) if N - n2 > 0 else 0.0
            inside = [v for t, v in pts if d <= t < d + H48]
            gl = gaps(pts, d, d + H48)
            for lab, c in (("median", c_med), ("p67", c_67)):
                obs_exc = bool(inside) and max(inside) >= c - TOL
                q = 1 - math.prod(1 - q_gap(a, b, T, res, c, sigma) for a, b, T, res in gl) if gl else 0.0
                row = {"site": site, "peak_date": r["peak_date"], "threshold": lab, "c": c, "sigma": round(sigma, 4),
                       "dark": int(r["peak_dark"]), "top3": int(r["top3"]), "E": int(float(r["peak_stage"]) >= c),
                       "obs_exc": int(obs_exc), "q": q, "n_gaps": len(gl)}
                row["R0"] = "alert" if obs_exc else "clear"
                for g in GAMMAS:
                    row[f"G{g}"] = decide(obs_exc, q, g)
                out.append(row)
    os.makedirs("results/calib", exist_ok=True)
    with open("results/calib/replay_windows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    L = ["# Receiver replay on real USGS blackouts (Part A, docs/CALIBRATION_REPLAY_PROTOCOL.md)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/calib/replay.py. alpha = {ALPHA}, beta = {BETA}; "
         f"primary Gamma = {G_PRIMARY}. Sites with >= 5 comparable non-ice peaks: {len(by_site)}.", ""]
    for lab in ("median", "p67"):
        rows = [r for r in out if r["threshold"] == lab]
        for strat, sel in (("all", lambda r: True), ("top-3", lambda r: r["top3"] == 1)):
            rr = [r for r in rows if sel(r)]
            dark_ne = [r for r in rr if r["dark"] and not r["obs_exc"]]
            comp_ne = [r for r in rr if not r["dark"] and not r["obs_exc"]]
            L += [f"## Threshold {lab}, {strat} peaks", "",
                  f"Windows: {len(rr)}; flood (E = 1): {sum(r['E'] for r in rr)}; dark: {sum(r['dark'] for r in rr)}; "
                  f"dark without an observed exceedance: {len(dark_ne)} (of which E = 1: {sum(r['E'] for r in dark_ne)}).", ""]
            lo, hi = boot_rate(comp_ne, lambda r: r["E"], lambda r: True)
            pe = sum(r["E"] for r in comp_ne) / len(comp_ne) if comp_ne else float("nan")
            L.append(f"Reference, complete windows without an observed exceedance: {len(comp_ne)} windows, "
                     f"P(E | no alert) = {pe:.2%} (95% CI {lo:.2%}-{hi:.2%}); this is record-versus-peak-file disagreement, "
                     f"not blackouts.")
            L += ["", "| Receiver | Dark windows cleared | P(E given clear) (95% CI) | Abstained | P(E given abstain) | Floods missed (E = 1 cleared) |",
                  "|---|---|---|---|---|---|"]
            for name, key in [("R0 MAR imputation", "R0")] + [(f"Three-way, Gamma = {g}" + (" (R1)" if g == 1 else " (R2)" if g == G_PRIMARY else ""), f"G{g}") for g in GAMMAS]:
                cl = [r for r in dark_ne if r[key] == "clear"]
                ab = [r for r in dark_ne if r[key] == "abstain"]
                if cl:
                    lo, hi = boot_rate(dark_ne, lambda r, k=key: r["E"], lambda r, k=key: r[k] == "clear")
                    pc = f"{sum(r['E'] for r in cl) / len(cl):.2%} ({lo:.2%}-{hi:.2%})"
                else:
                    pc = "n/a"
                pa = f"{sum(r['E'] for r in ab) / len(ab):.2%}" if ab else "n/a"
                L.append(f"| {name} | {len(cl)} | {pc} | {len(ab)} | {pa} | {sum(r['E'] for r in cl)} |")
            L.append("")
    sig = [r["sigma"] for r in out if r["threshold"] == "median"]
    L += [f"sigma per sqrt(hour), median over windows: {statistics.median(sig):.3f} ft (IQR "
          f"{statistics.quantiles(sig, n=4)[0]:.3f}-{statistics.quantiles(sig, n=4)[2]:.3f}).", ""]
    open("results/calib/replay.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
