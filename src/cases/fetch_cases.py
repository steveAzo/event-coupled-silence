"""Case studies (docs/CASE_STUDIES_PROTOCOL.md): fetch the data for Hurricanes Harvey and Ian.

1 gauge list from the K1 raw caches (data/k1/raw/peaks_*.jsonl, series_*.jsonl) -> data/cases/gauges.csv
2 USGS continuous stage per gauge, 21 days before the event span to 1 day after (paced to 1,000 requests per hour)
  -> data/cases/cont/<event>_<site>.json
3 NLDI mainstem neighbours within 40 km (upstream and downstream), for gauges dark in the event span -> data/cases/nldi.json
4 NOAA CO-OPS 6-minute water level for the listed tide gauges -> data/cases/coops/<event>_<station>.json
Resumable (cached files are skipped). The USGS key is read from USGS_API_KEY (never stored).
Usage (from Paper7): python -I src/cases/fetch_cases.py
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

OGC = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?"
NLDI = "https://api.water.usgs.gov/nldi/linked-data/nwissite/{}/navigation/{}/nwissite?distance=40"
COOPS = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=water_level&application=research"
         "&begin_date={}&end_date={}&datum=MLLW&station={}&time_zone=gmt&units=metric&format=json")
UA = {"User-Agent": "Paper7-research/0.1"}
if os.environ.get("USGS_API_KEY"):
    UA["X-Api-Key"] = os.environ["USGS_API_KEY"]
GAP_S = 3.7
EVENTS = {
    "Harvey": {"states": ["Texas", "Louisiana"], "box": (-97.6, 28.3, -93.3, 31.2), "start": "2017-08-25", "end": "2017-09-04",
               "coops": ["8770570", "8770613", "8771013", "8771341", "8771450", "8772447", "8773259", "8774770", "8775237", "8775870"]},
    "Ian": {"states": ["Florida"], "box": (-82.9, 25.8, -80.6, 29.0), "start": "2022-09-27", "end": "2022-10-04",
            "coops": ["8723970", "8724580", "8725110", "8725520", "8726384", "8726520", "8726724", "8727520"]},
}
OUT = "data/cases"
_last = {"t": 0.0}


def get(url, pace=GAP_S, headers=UA):
    for a in range(30):
        wait = _last["t"] + pace - time.time()
        if wait > 0:
            time.sleep(wait)
        _last["t"] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 429:
                time.sleep(int(e.headers.get("Retry-After") or 120) + 5)
            elif getattr(e, "code", None) in (400, 404):
                return None
            else:
                print("  retry", a, e, flush=True)
                time.sleep(min(300, 10 * (a + 1)))
    return None


def raw(kind, st):
    return [json.loads(l) for l in open(f"data/k1/raw/{kind}_{st}.jsonl", encoding="utf-8")]


def gauge_list():
    out = []
    for ev, E in EVENTS.items():
        x0, y0, x1, y1 = E["box"]
        ser = {}
        for st in E["states"]:
            for s in raw("series", st):
                if s["primary"] == "Primary" and s["begin_utc"] and s["begin_utc"][:10] <= E["start"] and (s["end_utc"] or "9")[:10] >= E["end"]:
                    ser[s["monitoring_location_id"]] = s["id"]
        peaks = {}
        for st in E["states"]:
            for p in raw("peaks", st):
                if p["lon"] is not None and x0 <= p["lon"] <= x1 and y0 <= p["lat"] <= y1 and p["value"] not in (None, ""):
                    peaks.setdefault(p["monitoring_location_id"], []).append(p)
        for site, ps in peaks.items():
            if site in ser:
                out.append({"event": ev, "site": site, "series_id": ser[site], "lat": ps[0]["lat"], "lon": ps[0]["lon"],
                            "peaks": json.dumps([[p["time"][:10], p["water_year"], p["value"], p["qualifier"]] for p in ps])})
    return out


def dark_in_event(g):
    """True if the gauge's cached record has a gap of at least 2 h in the event span (or no record)."""
    p = f"{OUT}/cont/{g['event']}_{g['site']}.json"
    if not os.path.exists(p):
        return True
    E = EVENTS[g["event"]]
    s = dt.datetime.fromisoformat(E["start"]).replace(tzinfo=dt.timezone.utc)
    e = dt.datetime.fromisoformat(E["end"]).replace(tzinfo=dt.timezone.utc)
    ts = sorted(dt.datetime.fromisoformat(r[0].replace("Z", "+00:00")) for r in json.load(open(p, encoding="utf-8"))["rows"]
                if r[1] not in (None, ""))
    edges = [s] + [x for x in ts if s <= x < e] + [e]
    return any(y - x >= dt.timedelta(hours=2) for x, y in zip(edges, edges[1:]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(f"{OUT}/cont", exist_ok=True)
    os.makedirs(f"{OUT}/coops", exist_ok=True)
    gl = gauge_list()
    with open(f"{OUT}/gauges.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(gl[0]))
        w.writeheader()
        w.writerows(gl)
    print("gauges", {ev: sum(g["event"] == ev for g in gl) for ev in EVENTS}, flush=True)
    # 4 CO-OPS first (small, separate service)
    for ev, E in EVENTS.items():
        b = (dt.date.fromisoformat(E["start"]) - dt.timedelta(days=21)).strftime("%Y%m%d")
        mid = (dt.date.fromisoformat(E["start"]) + dt.timedelta(days=2)).strftime("%Y%m%d")
        e = (dt.date.fromisoformat(E["end"]) + dt.timedelta(days=1)).strftime("%Y%m%d")
        for st in E["coops"]:
            p = f"{OUT}/coops/{ev}_{st}.json"
            if os.path.exists(p):
                continue
            data = []
            for b1, e1 in ((b, mid), (mid, e)):  # 6-minute data: at most 31 days per request
                js = get(COOPS.format(b1, e1, st), pace=1.0, headers={"User-Agent": UA["User-Agent"]})
                data += (js or {}).get("data", [])
            json.dump({"data": data}, open(p, "w", encoding="utf-8"))
            print("coops", ev, st, len(data), flush=True)
    # 2 USGS continuous
    done = 0
    for g in gl:
        E = EVENTS[g["event"]]
        p = f"{OUT}/cont/{g['event']}_{g['site']}.json"
        if os.path.exists(p):
            continue
        t0 = dt.date.fromisoformat(E["start"]) - dt.timedelta(days=21)
        t1 = dt.date.fromisoformat(E["end"]) + dt.timedelta(days=1)
        params = {"f": "json", "limit": 50000, "monitoring_location_id": g["site"], "parameter_code": "00065",
                  "time": f"{t0}T00:00:00Z/{t1}T00:00:00Z", "properties": "time,value,qualifier,approval_status,time_series_id"}
        url, rows = OGC + urllib.parse.urlencode(params), []
        while url:
            js = get(url)
            if js is None:
                break
            for f in js.get("features", []):
                q = f["properties"]
                if q.get("time_series_id") == g["series_id"] and q.get("approval_status") == "Approved":
                    rows.append([q["time"], q["value"], q.get("qualifier")])
            url = next((l["href"] for l in js.get("links", []) if l.get("rel") == "next"), None)
        json.dump({"n": len(rows), "rows": rows}, open(p + ".part", "w", encoding="utf-8"))
        os.replace(p + ".part", p)
        done += 1
        if done % 25 == 0:
            print("continuous", done, time.strftime("%H:%M:%S"), flush=True)
    # 3 NLDI neighbours
    np_ = f"{OUT}/nldi.json"
    nl = json.load(open(np_, encoding="utf-8")) if os.path.exists(np_) else {}
    for g in gl:
        if g["site"] in nl or not dark_in_event(g):
            continue
        nb = {}
        for nav in ("UM", "DM"):
            js = get(NLDI.format(g["site"], nav), pace=0.5, headers={"User-Agent": UA["User-Agent"]})
            nb[nav] = [f["properties"].get("identifier") for f in (js or {}).get("features", [])]
        nl[g["site"]] = nb
        if len(nl) % 25 == 0:
            json.dump(nl, open(np_, "w", encoding="utf-8"))
    json.dump(nl, open(np_, "w", encoding="utf-8"))
    print("nldi done", len(nl), flush=True)
    print("all done", flush=True)


if __name__ == "__main__":
    main()
