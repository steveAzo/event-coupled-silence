"""Part B of docs/CALIBRATION_REPLAY_PROTOCOL.md: calibration of the certifiable-silence theory with field data.

1 Gamma (odds ratio of darkness, K1), 2 eta (K1), 3 event duration above the threshold, 4 harvest on flood days
(Paper 6 MIDC irradiance), 5 trace-driven node: alarm loss P(L) per policy, 6 beta = eta + P(L) and the paradox factor.
Writes results/calib/calibration.md.
Usage (from Paper7): python -I src/calib/calibrate.py
"""
import csv
import datetime as dt
import json
import math
import os
import random
import statistics
import sys

import numpy as np
import pandas as pd

MIDC = os.environ.get("MIDC_DIR", "data/midc" if os.path.isdir("data/midc") else "../Paper6/data/midc")
STATIONS = {  # approximate coordinates; local standard time offset (h)
    "BMS": (39.742, -105.180, -7), "UNLV": (36.107, -115.142, -8), "UAT": (32.229, -110.955, -7),
    "ULL": (30.206, -92.016, -6), "NELHA": (19.728, -156.059, -10), "UOSMRL": (44.047, -123.074, -8)}
RADIUS = 150.0
WINDOW_D = 6
KS = [6, 24, 72]
SCALES = [0.5, 1.0, 2.0]
RHOS = [0.5, 0.7, 0.9]
POLICIES = {"greedy routine": 1, "reserve r = 3": 4, "pi_A (no routine)": None}
SEED = 20261127


def km(a, b, c, d):
    p = math.pi / 180
    return 6371 * 2 * math.asin(math.sqrt(math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2))


def odds(p):
    return p / (1 - p)


def k1_rows():
    rows = [r for r in csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")) if r["ice"] == "0"]
    for r in rows:
        for k in ("peak_dark", "ctrl_n", "ctrl_dark_n", "top3"):
            r[k] = int(float(r[k]))
    return rows


def oratio(rows):
    pk = sum(r["peak_dark"] for r in rows) / len(rows)
    pc = sum(r["ctrl_dark_n"] for r in rows) / sum(r["ctrl_n"] for r in rows)
    return odds(pk) / odds(pc), pk, pc


def boot(rows, f, n=1000, seed=1):
    by = {}
    for r in rows:
        by.setdefault(r["site"], []).append(r)
    sites = list(by)
    rng = random.Random(seed)
    v = sorted(f([r for s in (rng.choice(sites) for _ in sites) for r in by[s]]) for _ in range(n))
    return v[int(0.025 * n)], v[int(0.975 * n) - 1]


def durations(rows):
    """Hours at or above the site median peak stage in complete peak windows that reach it."""
    by = {}
    for r in rows:
        if r["captured"] != "":
            by.setdefault(r["site"], []).append(r)
    hrs = []
    for site, rs in by.items():
        if len(rs) < 5:
            continue
        c = statistics.median(float(r["peak_stage"]) for r in rs)
        for r in rs:
            if r["peak_dark"]:
                continue
            d = dt.datetime.fromisoformat(r["peak_date"]).replace(tzinfo=dt.timezone.utc)
            pts = json.load(open(f"data/k1/cont/{site}_{r['peak_date']}.json", encoding="utf-8"))["rows"]
            v = [(dt.datetime.fromisoformat(t.replace("Z", "+00:00")), float(x)) for t, x, _ in pts if x not in (None, "")]
            ins = [x for t, x in v if d <= t < d + dt.timedelta(hours=48)]
            if ins and max(ins) >= c:
                step = float(r["step_min"]) / 60
                hrs.append(sum(1 for x in ins if x >= c) * step)
    return hrs


def station_hourly(st, year):
    p = f"{MIDC}/{st}_{year}.parquet"
    if not os.path.exists(p):
        return None, None
    d = pd.read_parquet(p)
    g = d.columns[0]
    d["time"] = d["time"] + pd.Timedelta(hours=STATIONS[st][2])  # local standard time
    d[g] = d[g].clip(lower=0)
    d = d.set_index("time")
    day_n = d[g].resample("D").count()
    daily = (d[g].resample("D").sum() / 60).where(day_n >= 0.9 * 1440)
    hourly = d[g].resample("h").mean()  # W/m^2 mean over the hour = Wh/m^2 in that hour
    hourly = hourly.groupby([hourly.index.month, hourly.index.hour]).transform(lambda s: s.fillna(s.mean())).fillna(0)
    return daily, hourly


def alarm_attempts(hourly_units, onset_idx, B0, K):
    """Attempts made in the window along the all-fail path (an attempt each hour while B >= 1)."""
    B, n = B0, 0
    for t in range(onset_idx, min(onset_idx + WINDOW_D, len(hourly_units))):
        if B >= 1:
            B -= 1
            n += 1
        B = min(B + hourly_units[t], K)
    return n


def routine_battery(hourly_units, K, thresh):
    """Battery at the start of each hour under a routine policy (send one unit when B >= thresh)."""
    B = float(K)
    out = np.empty(len(hourly_units))
    for t, h in enumerate(hourly_units):
        out[t] = B
        if thresh is not None and B >= thresh:
            B -= 1
        B = min(B + h, K)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L = ["# Calibration of the certifiable-silence theory (Part B, docs/CALIBRATION_REPLAY_PROTOCOL.md)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/calib/calibrate.py.", ""]
    rows = k1_rows()
    top = [r for r in rows if r["top3"]]

    # 1-2 Gamma and eta
    L += ["## 1-2. Selection ratio Gamma and hazard eta (K1, non-ice peaks)", "",
          "| Stratum | P(dark, peak) | P(dark, control) | odds ratio (lower bound on Gamma) | 95% CI | eta_excess |", "|---|---|---|---|---|---|"]
    gam = {}
    for name, rs in (("All", rows), ("Top-3", top)):
        o, pk, pc = oratio(rs)
        lo, hi = boot(rs, lambda x: oratio(x)[0])
        gam[name] = (o, lo, hi)
        L.append(f"| {name} | {pk:.2%} | {pc:.2%} | {o:.2f} | {lo:.2f}-{hi:.2f} | {pk - pc:.2%} |")
    L += ["", "eta_total, eta_excess and eta_miss with intervals: results/k1/k1_decision.md.", ""]

    # 3 durations
    hrs = durations(rows)
    L += ["## 3. Time above the alarm threshold (site median peak stage), complete peak windows that reach it", "",
          f"Windows: {len(hrs)}; hours above threshold within the 48 h window: median {statistics.median(hrs):.1f}, "
          f"mean {statistics.mean(hrs):.1f}, IQR {statistics.quantiles(hrs, n=4)[0]:.1f}-{statistics.quantiles(hrs, n=4)[2]:.1f}; "
          f"share truncated at 48 h: {sum(h >= 47.75 for h in hrs) / len(hrs):.1%}. An alarm window of {WINDOW_D} h is "
          f"shorter than {sum(h > WINDOW_D for h in hrs) / len(hrs):.0%} of these exceedances.", ""]

    # 4-5 harvest and node
    sample = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    rng = random.Random(SEED)
    flood, ctrl_ratio_rows = [], []
    node = {}  # (policy, K, scale, kind, onset_mode) -> list of attempts
    for st, (la, lo, tz) in STATIONS.items():
        near = [r for r in sample if r["lat"] and km(la, lo, float(r["lat"]), float(r["lon"])) <= RADIUS]
        for year in range(2015, 2024):
            daily, hourly = station_hourly(st, year)
            if daily is None:
                continue
            dates = sorted({r["peak_date"] for r in near if r["peak_date"].startswith(str(year))})
            if not dates:
                continue
            pdays = [pd.Timestamp(x) for x in dates]
            allpk = [pd.Timestamp(r["peak_date"]) for r in near]
            calm_ok = lambda day: all(abs((day - p).days) > 5 for p in allpk)
            for pdy in pdays:
                calm = [day for day in daily.index if day.month == pdy.month and calm_ok(day) and not np.isnan(daily[day])]
                if pdy not in daily.index or np.isnan(daily[pdy]) or len(calm) < 5:
                    continue
                prev = [pdy - pd.Timedelta(days=k) for k in (1, 2, 3)]
                pv = [daily[x] for x in prev if x in daily.index and not np.isnan(daily[x])]
                cm = float(np.mean([daily[x] for x in calm]))
                flood.append({"station": st, "date": pdy, "peak_day": daily[pdy], "prev3": np.mean(pv) if pv else np.nan,
                              "calm": cm, "calm_days": calm})
            # node simulation for this station-year
            mean_daily = float(hourly.sum() / (len(hourly) / 24))
            idx = {t: i for i, t in enumerate(hourly.index)}
            fl_here = [f for f in flood if f["station"] == st and f["date"].year == year]
            for scale in SCALES:
                units = (hourly.values * 24 * scale / mean_daily)
                for K in KS:
                    for pol, th in POLICIES.items():
                        bat = routine_battery(units, K, th)
                        for f in fl_here:
                            for kind, days in (("flood", [f["date"]]), ("control", rng.sample(f["calm_days"], min(20, len(f["calm_days"]))))):
                                for day in days:
                                    # onset 18:00 UTC on the day before = local time 18 + tz
                                    for mode, hours in (("18 UTC", [18]), ("all hours", range(24))):
                                        for hh in hours:
                                            t0 = day - pd.Timedelta(days=1) + pd.Timedelta(hours=(hh + tz) if mode == "18 UTC" else hh)
                                            if t0 not in idx:
                                                continue
                                            i = idx[t0]
                                            node.setdefault((pol, K, scale, kind, mode), []).append(alarm_attempts(units, i, bat[i], K))
    fl = pd.DataFrame(flood)
    L += ["## 4. Harvest on flood days (Paper 6 MIDC irradiance; gauges within 150 km)", "",
          f"Flood days: {len(fl)} (stations: {', '.join(f'{k} {v}' for k, v in fl['station'].value_counts().items())}).", ""]
    def rb(col):
        x = fl[[col, "calm"]].dropna()
        r = x[col].mean() / x["calm"].mean()
        bs = []
        g = np.random.default_rng(1)
        for _ in range(2000):
            s = x.iloc[g.integers(0, len(x), len(x))]
            bs.append(s[col].mean() / s["calm"].mean())
        bs.sort()
        return r, bs[50], bs[1949], len(x)
    for col, name in (("peak_day", "peak day"), ("prev3", "mean of the 3 days before the peak")):
        r, a, b, n = rb(col)
        L.append(f"- Insolation on the {name} relative to calm days of the same month: {r:.2f} (95% CI {a:.2f}-{b:.2f}; n = {n}).")
    share_dark = (fl["peak_day"] < 0.5 * fl["calm"]).mean()
    L += [f"- Share of flood days with less than half the calm-day insolation: {share_dark:.0%}.", ""]

    L += ["## 5. Trace-driven node: alarm loss P(L) (hourly steps, 6 h alarm window, one attempt per hour until acknowledged)", "",
          "Harvest scaled so the station-year mean is 24 units per day at scale 1 (energy-neutral at one report per hour). "
          "P(L) = mean over onsets of (1 - rho)^attempts, attempts limited by energy along the all-fail path.", ""]
    for mode in ("18 UTC", "all hours"):
        L += [f"### Onset time: {mode}{' (protocol)' if mode == '18 UTC' else ' (sensitivity, change 1)'}", "",
              "| Policy | K | scale | P(L) flood, rho 0.5 / 0.7 / 0.9 | P(L) control, rho 0.7 | flood onsets with < 6 attempts |", "|---|---|---|---|---|---|"]
        for pol in POLICIES:
            for K in KS:
                for scale in SCALES:
                    a = np.array(node.get((pol, K, scale, "flood", mode), []))
                    c = np.array(node.get((pol, K, scale, "control", mode), []))
                    if not len(a):
                        continue
                    pls = [float(np.mean((1 - r) ** a)) for r in RHOS]
                    pc = float(np.mean((1 - 0.7) ** c))
                    L.append(f"| {pol} | {K} | {scale} | {pls[0]:.4f} / {pls[1]:.4f} / {pls[2]:.4f} | {pc:.4f} | {np.mean(a < WINDOW_D):.1%} |")
        L.append("")

    # 6 certificate
    eta = {"eta_total all": 0.0413, "eta_total top-3": 0.0760, "eta_excess all": 0.0058, "eta_excess top-3": 0.0333,
           "eta_miss all": 0.0122, "eta_miss top-3": 0.0208}
    L += ["## 6. Certificate: beta = eta + P(L) and the understatement factor (P(L) + eta) / P(L), rho = 0.7, onset 18 UTC, scale 1", "",
          "| Policy, K | P(L) | " + " | ".join(eta) + " |", "|---|---|" + "---|" * len(eta)]
    for pol in POLICIES:
        for K in KS:
            a = np.array(node.get((pol, K, 1.0, "flood", "18 UTC"), []))
            if not len(a):
                continue
            p = float(np.mean(0.3 ** a))
            cells = [f"{e + p:.2%}, {(p + e) / p:.1f}x" for e in eta.values()]
            L.append(f"| {pol}, K = {K} | {p:.4f} | " + " | ".join(cells) + " |")
    L += ["", "eta values from results/k1/k1_decision.md (point estimates).", ""]
    os.makedirs("results/calib", exist_ok=True)
    open("results/calib/calibration.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
