"""Case studies (docs/CASE_STUDIES_PROTOCOL.md): Harvey 2017 and Ian 2022.

Reads data/cases/gauges.csv, cont/, nldi.json, coops/ and results/calib/qcal_table.json.
Writes results/cases/cases.md and results/cases/gauges_out.csv.
Usage (from Paper7): python -I src/cases/analyze_cases.py
"""
import csv
import datetime as dt
import json
import math
import os
import statistics
import sys

sys.path.insert(0, "src/calib")
from replay import gaps, q_gap, decide, TOL  # noqa: E402

sys.path.insert(0, "src/cases")
from fetch_cases import EVENTS  # noqa: E402

GAP = dt.timedelta(hours=2)
H = dt.timedelta(hours=1)
G_PRIMARY = 2


def parse(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def utc(d):
    return dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc)


def dark(ts, a, b):
    inside = [t for t in ts if a <= t < b]
    edges = [a] + inside + [b]
    return any(y - x >= GAP for x, y in zip(edges, edges[1:]))


def qcal_fn():
    tab = json.load(open("results/calib/qcal_table.json", encoding="utf-8"))
    QB, cells = tab["QB"], tab["cells"]

    def f(q, T):
        if q >= 1:
            return 1.0
        i = next(k for k in range(len(QB) - 1) if QB[k] <= q < QB[k + 1])
        tc = 0 if T is None else (0 if T <= 4 else 1 if T <= 12 else 2)
        n, e = cells.get(f"{i},{tc}", [0, 0])
        return (e + 0.5) / (n + 1)
    return f


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    qcal = qcal_fn()
    nldi = json.load(open("data/cases/nldi.json", encoding="utf-8"))
    G = list(csv.DictReader(open("data/cases/gauges.csv", encoding="utf-8")))
    recs = {}
    for g in G:
        p = f"data/cases/cont/{g['event']}_{g['site']}.json"
        if not os.path.exists(p):
            continue
        rows = json.load(open(p, encoding="utf-8"))["rows"]
        pts = sorted((parse(t), float(v)) for t, v, _ in rows if v not in (None, ""))
        recs[(g["event"], g["site"])] = pts
    out = []
    for g in G:
        key = (g["event"], g["site"])
        if key not in recs:
            continue
        E = EVENTS[g["event"]]
        S, Z = utc(E["start"]), utc(E["end"])
        span = Z - S
        Sb = S - dt.timedelta(days=20)  # change 1: baseline inside the fetched record (fetch starts 21 d before the event)
        pts = recs[key]
        ts = [t for t, _ in pts]
        has_base = any(Sb <= t < Sb + span for t in ts)
        peaks = json.loads(g["peaks"])
        stages = [float(v) for _, _, v, _ in peaks]
        c = statistics.median(stages) if len(stages) >= 5 else None
        ev_peaks = [p for p in peaks if E["start"] <= p[0] <= E["end"]]
        wy = ev_peaks[0][1] if ev_peaks else (S + dt.timedelta(days=92)).year  # water year of the event
        wy_peak = next((p for p in peaks if p[1] == wy), None)
        o = {"event": g["event"], "site": g["site"], "n_points": len(pts), "has_baseline": int(has_base),
             "dark_event": int(dark(ts, S, Z)), "dark_base": int(dark(ts, Sb, Sb + span)) if has_base else "",
             "c": c if c is not None else "", "peak_in_event": int(bool(ev_peaks))}
        inside = [v for t, v in pts if S <= t < Z]
        o["obs_max"] = max(inside) if inside else ""
        o["c90"] = sorted(stages)[min(len(stages) - 1, int(round(0.9 * (len(stages) - 1))))] if len(stages) >= 5 else ""
        if ev_peaks:
            pdate, _, pstage, pq = ev_peaks[0]
            d = utc(pdate)
            o["peak_date"], o["peak_stage"], o["peak_qual"] = pdate, pstage, json.dumps(pq) if pq else ""
            o["dark48"] = int(dark(ts, d, d + dt.timedelta(hours=48)))
            w48 = [v for t, v in pts if d <= t < d + dt.timedelta(hours=48)]
            o["captured"] = int(bool(w48) and max(w48) >= float(pstage) - TOL)
        # truth
        Et = ""
        if c is not None and wy_peak is not None:
            if ev_peaks:
                Et = int(float(ev_peaks[0][2]) >= c)
            elif float(wy_peak[2]) < c:
                Et = 0
        o["E"] = Et
        # receiver
        if c is not None:
            obs = bool(inside) and max(inside) >= c - TOL
            vals = dict(pts)
            dif = [(vals[t + H] - v) ** 2 for t, v in pts if S <= t < Z and t.minute == 0 and (t + H) in vals]
            sigma = math.sqrt(sum(dif) / len(dif)) if len(dif) >= 6 else 0.0
            gl = gaps(pts, S, Z) if pts else [(None, None, None, False)]
            qr = 1 - math.prod(1 - q_gap(a, b, T, res, c, sigma) for a, b, T, res in gl) if gl else 0.0
            qc = 1 - math.prod(1 - (1.0 if a is None else qcal(q_gap(a, b, T, res, c, sigma), T)) for a, b, T, res in gl) if gl else 0.0
            o.update({"obs_exc": int(obs), "sigma": round(sigma, 4), "q_raw": qr, "q_cal": qc,
                      "R0": "alert" if obs else "clear", "R1": decide(obs, qr, 1), "R2": decide(obs, qc, G_PRIMARY)})
            # change 3: same receivers at the gauge's 90th-percentile annual peak (about the 10-year flood)
            c9 = o["c90"]
            obs9 = bool(inside) and max(inside) >= c9 - TOL
            qr9 = 1 - math.prod(1 - q_gap(a, b, T, res, c9, sigma) for a, b, T, res in gl) if gl else 0.0
            qc9 = 1 - math.prod(1 - (1.0 if a is None else qcal(q_gap(a, b, T, res, c9, sigma), T)) for a, b, T, res in gl) if gl else 0.0
            E9 = ""
            if wy_peak is not None:
                if ev_peaks:
                    E9 = int(float(ev_peaks[0][2]) >= c9)
                elif float(wy_peak[2]) < c9:
                    E9 = 0
            o.update({"E90": E9, "obs_exc90": int(obs9), "R0_90": "alert" if obs9 else "clear", "R1_90": decide(obs9, qr9, 1),
                      "R2_90": decide(obs9, qc9, G_PRIMARY)})
        out.append(o)
    # neighbour evidence
    by = {(o["event"], o["site"]): o for o in out}
    for o in out:
        nb = nldi.get(o["site"], {})
        ids = [x for x in (nb.get("UM", []) + nb.get("DM", [])) if x != o["site"]]
        usable = [by[(o["event"], x)] for x in ids if (o["event"], x) in by and by[(o["event"], x)]["dark_event"] == 0
                  and by[(o["event"], x)]["c"] != "" and by[(o["event"], x)]["obs_max"] != ""]
        o["n_neighbours"] = len(usable)
        o["neighbour_exc"] = int(any(u["obs_max"] >= u["c"] - TOL for u in usable)) if usable else ""
        if "R2" in o:
            if o["R2"] == "abstain" and usable:
                o["R2n"] = "alert" if o["neighbour_exc"] else "clear"
            else:
                o["R2n"] = o["R2"]
            ex90 = int(any(u["obs_max"] >= u["c90"] - TOL for u in usable if u["c90"] != "")) if usable else ""
            o["neighbour_exc90"] = ex90
            o["R2n_90"] = ("alert" if ex90 else "clear") if (o["R2_90"] == "abstain" and usable) else o["R2_90"]
    os.makedirs("results/cases", exist_ok=True)
    cols = sorted({k for o in out for k in o}, key=lambda k: list(out[0]).index(k) if k in out[0] else 99)
    with open("results/cases/gauges_out.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    L = ["# Case studies: Hurricane Harvey (2017) and Hurricane Ian (2022)", "",
         f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/cases/analyze_cases.py. Protocol: docs/CASE_STUDIES_PROTOCOL.md.", ""]
    for ev, Ev in EVENTS.items():
        oo = [o for o in out if o["event"] == ev and o["has_baseline"]]  # change 4: gauges with no data before the event are fetch artefacts
        if not oo:
            continue
        pb = [o for o in oo if o["has_baseline"]]
        b = sum(1 for o in pb if o["dark_event"] and not o["dark_base"])
        cc = sum(1 for o in pb if not o["dark_event"] and o["dark_base"])
        L += [f"## {ev} ({Ev['start']} to {Ev['end']})", "",
              f"- Gauges with a fetched record: {len(oo)}; with data in the baseline span: {len(pb)}.",
              f"- Dark (gap of at least 2 h) during the event: {sum(o['dark_event'] for o in pb)} of {len(pb)} "
              f"({sum(o['dark_event'] for o in pb) / max(1, len(pb)):.0%}); in the baseline span: {sum(o['dark_base'] for o in pb)} "
              f"({sum(o['dark_base'] for o in pb) / max(1, len(pb)):.0%}); dark only in the event {b}, only in the baseline {cc}, "
              f"McNemar exact p = {mcnemar(b, cc):.2g}."]
        pe = [o for o in oo if o["peak_in_event"]]
        if pe:
            L.append(f"- Annual peak during the event: {len(pe)} gauges; peak window (48 h) dark: {sum(o['dark48'] for o in pe)} "
                     f"({sum(o['dark48'] for o in pe) / len(pe):.0%}); published peak not captured by the record: "
                     f"{sum(1 - o['captured'] for o in pe)} ({sum(1 - o['captured'] for o in pe) / len(pe):.0%}).")
            nc = [o for o in pe if not o["captured"]]
            quals = {}
            for o in nc:
                for qv in json.loads(o["peak_qual"]) if o["peak_qual"] else ["(none)"]:
                    quals[qv] = quals.get(qv, 0) + 1
            L.append(f"- Qualifiers of the published peaks the record missed: {dict(sorted(quals.items(), key=lambda x: -x[1]))}.")
            above = [o for o in pe if o["c"] != "" and o["E"] == 1]
            L.append(f"- Of the gauges whose event peak exceeded their median annual peak, dark at the peak: "
                     f"{sum(o['dark48'] for o in above)} of {len(above)}.")
        dk = [o for o in pe if o["dark48"]]
        if dk:
            sf = sorted(float(o["peak_stage"]) - o["obs_max"] for o in dk if o["obs_max"] != "")
            L.append(f"- Change 2: gauges dark at the peak ({len(dk)}): the record's maximum, which is the MAR-imputed peak, falls short of the "
                     f"published peak by a median of {statistics.median(sf):.2f} ft (IQR {statistics.quantiles(sf, n=4)[0]:.2f}-"
                     f"{statistics.quantiles(sf, n=4)[2]:.2f} ft, max {sf[-1]:.2f} ft); shortfall above 1 ft: {sum(x > 1 for x in sf)}; "
                     f"no data at all in the event span: {sum(1 for o in dk if o['obs_max'] == '')}.")
            top = sorted(dk, key=lambda o: -(float(o["peak_stage"]) - (o["obs_max"] if o["obs_max"] != "" else float("nan"))))[:5]
            L.append("- Largest shortfalls: " + "; ".join(f"{o['site']} published {float(o['peak_stage']):.2f} ft, record max "
                     f"{o['obs_max'] if o['obs_max'] == '' else round(o['obs_max'], 2)} ft" for o in top) + ".")
        rr = [o for o in oo if "R2" in o and o["dark_event"] and not o["obs_exc"] and o["E"] != ""]
        L += ["", f"Receivers on dark gauges without an observed exceedance and with known truth: {len(rr)} "
                  f"(floods: {sum(o['E'] for o in rr)}).", "",
              "| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |", "|---|---|---|---|---|---|"]
        for name, k in (("R0 MAR imputation", "R0"), ("R1 raw three-way, Gamma 1", "R1"), ("R2 calibrated, Gamma 2", "R2"),
                        ("R2 then neighbour evidence", "R2n")):
            cl = [o for o in rr if o[k] == "clear"]
            ab = [o for o in rr if o[k] == "abstain"]
            al = [o for o in rr if o[k] == "alert"]
            L.append(f"| {name} | {len(cl)} | {sum(o['E'] for o in cl)} | {len(ab)} | {sum(o['E'] for o in ab)} | {len(al)} "
                     f"({sum(o['E'] for o in al)} floods) |")
        r9 = [o for o in oo if "R2_90" in o and o["dark_event"] and not o["obs_exc90"] and o["E90"] != ""]
        L += ["", f"Change 3, threshold = 90th-percentile annual peak: dark gauges without an observed exceedance and with known truth: "
                  f"{len(r9)} (floods: {sum(o['E90'] for o in r9)}).", "",
              "| Receiver | cleared | floods cleared | abstained | floods among abstained | alerted |", "|---|---|---|---|---|---|"]
        for name, k in (("R0 MAR imputation", "R0_90"), ("R1 raw three-way, Gamma 1", "R1_90"), ("R2 calibrated, Gamma 2", "R2_90"),
                        ("R2 then neighbour evidence", "R2n_90")):
            cl = [o for o in r9 if o[k] == "clear"]
            ab = [o for o in r9 if o[k] == "abstain"]
            al = [o for o in r9 if o[k] == "alert"]
            L.append(f"| {name} | {len(cl)} | {sum(o['E90'] for o in cl)} | {len(ab)} | {sum(o['E90'] for o in ab)} | {len(al)} "
                     f"({sum(o['E90'] for o in al)} floods) |")
        L.append("")
        # coastal
        L += ["Tide gauges (NOAA CO-OPS, 6-minute water level above MLLW):", "", "| Station | values in event span | gaps >= 2 h in event span | first gap starts (UTC) | last value before it (m) | rising over the 3 h before | event max observed (m) |", "|---|---|---|---|---|---|---|"]
        S, Z = utc(Ev["start"]), utc(Ev["end"])
        for st in Ev["coops"]:
            p = f"data/cases/coops/{ev}_{st}.json"
            if not os.path.exists(p):
                continue
            dd = sorted({dt.datetime.strptime(x["t"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc): float(x["v"])
                         for x in json.load(open(p, encoding="utf-8"))["data"] if x.get("v") not in (None, "")}.items())  # two requests overlap by a day
            ins = [x for x in dd if S <= x[0] < Z]
            edges = [(S, None)] + ins + [(Z, None)]
            gl = [(a, b) for a, b in zip(edges, edges[1:]) if b[0] - a[0] >= GAP]
            if gl:
                a = gl[0][0]
                prev = [v for t, v in dd if a[0] - dt.timedelta(hours=3) <= t <= a[0] - dt.timedelta(hours=2.9)]
                rising = "" if a[1] is None or not prev else ("yes" if a[1] - prev[0] > 0.05 else "no")
                L.append(f"| {st} | {len(ins)} | {len(gl)} | {a[0]:%Y-%m-%d %H:%M} | {'' if a[1] is None else f'{a[1]:.2f}'} | {rising} | "
                         f"{max((v for _, v in ins), default=float('nan')):.2f} |")
            else:
                L.append(f"| {st} | {len(ins)} | 0 | | | | {max((v for _, v in ins), default=float('nan')):.2f} |")
        L.append("")
    open("results/cases/cases.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
