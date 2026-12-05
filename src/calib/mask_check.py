"""Diagnostic added after the replay (change 2 in docs/CALIBRATION_REPLAY_PROTOCOL.md): is the forecast law calibrated
when gaps are missing at random? On complete non-ice peak windows, hide one segment of T hours (T in 2, 4, 8, 16, 32),
placed uniformly at random inside the 48 h window (MAR), or centred on the record's maximum (the most adverse monotone
selection), and apply the replay's q and three-way rule. Truth: the hidden record reaches c - 0.10 ft.
Usage (from Paper7): python -I src/calib/mask_check.py
"""
import csv
import datetime as dt
import math
import random
import statistics
import sys

sys.path.insert(0, "src/calib")
from replay import load, hourly_sq, q_gap, decide, H48, TOL, ALPHA, GAMMAS  # noqa: E402

TS = [2, 4, 8, 16, 32]
SEED = 20261128


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = random.Random(SEED)
    peaks = [r for r in csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")) if r["ice"] == "0" and r["captured"] != ""]
    by = {}
    for r in peaks:
        by.setdefault(r["site"], []).append(r)
    by = {s: v for s, v in by.items() if len(v) >= 5}
    res = {"random": [], "at max": []}
    for site, rs in by.items():
        c = statistics.median(float(r["peak_stage"]) for r in rs)
        wins = []
        for r in rs:
            pts = load(site, r["peak_date"])
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            s2, n2 = hourly_sq(pts, d, d + H48)
            wins.append((r, pts, d, s2, n2))
        S, N = sum(w[3] for w in wins), sum(w[4] for w in wins)
        for r, pts, d, s2, n2 in wins:
            if r["peak_dark"] != "0" or N - n2 <= 0:
                continue
            sigma = math.sqrt((S - s2) / (N - n2))
            ins = [(t, v) for t, v in pts if d <= t < d + H48]
            if len(ins) < 20:
                continue
            tmax = max(ins, key=lambda p: p[1])[0]
            for mode in res:
                T = rng.choice(TS)
                if mode == "random":
                    g0 = d + dt.timedelta(hours=rng.uniform(0, 48 - T))
                else:
                    g0 = max(d, min(tmax - dt.timedelta(hours=T / 2), d + H48 - dt.timedelta(hours=T)))
                g1 = g0 + dt.timedelta(hours=T)
                hidden = [v for t, v in ins if g0 <= t < g1]
                seen = [v for t, v in ins if not (g0 <= t < g1)]
                before = [v for t, v in pts if t < g0]
                after = [v for t, v in pts if t >= g1]
                if not hidden or not before or not after or (seen and max(seen) >= c - TOL):
                    continue
                q = q_gap(before[-1], after[0], T, True, c, sigma)
                truth = int(max(hidden) >= c - TOL)
                res[mode].append({"site": site, "q": q, "E": truth, **{f"G{g}": decide(False, q, g) for g in GAMMAS}})
    L = ["# Forecast-law check with artificial gaps (change 2)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/calib/mask_check.py; threshold = site median peak stage; "
         f"gap length drawn from {TS} h.", ""]
    for mode, rr in res.items():
        L += [f"## Gap placed {mode}{' (missing at random)' if mode == 'random' else ' (adverse: hides the maximum)'}", "",
              f"Windows without a visible exceedance after masking: {len(rr)}; reached c while hidden: {sum(r['E'] for r in rr)} "
              f"({sum(r['E'] for r in rr) / max(1, len(rr)):.2%}); mean q: {statistics.mean(r['q'] for r in rr):.2%}.", "",
              "| Gamma | cleared | P(E given clear) | abstained | P(E given abstain) |", "|---|---|---|---|---|"]
        for g in GAMMAS:
            cl = [r for r in rr if r[f"G{g}"] == "clear"]
            ab = [r for r in rr if r[f"G{g}"] == "abstain"]
            L.append(f"| {g} | {len(cl)} | {sum(r['E'] for r in cl) / max(1, len(cl)):.2%} | {len(ab)} | "
                     f"{sum(r['E'] for r in ab) / max(1, len(ab)):.2%} |")
        # calibration by q bin
        L += ["", "| q bin | windows | mean q | observed share reaching c |", "|---|---|---|---|"]
        for lo, hi in ((0, 0.001), (0.001, 0.01), (0.01, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 1.01)):
            b = [r for r in rr if lo <= r["q"] < hi]
            if b:
                L.append(f"| {lo}-{min(hi, 1)} | {len(b)} | {statistics.mean(r['q'] for r in b):.3%} | {sum(r['E'] for r in b) / len(b):.2%} |")
        L.append("")
    open("results/calib/mask_check.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
