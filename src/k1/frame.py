"""K1 step 1: sampling frame and sample (docs/K1_PROTOCOL.md).

Pulls, per state (cached in data/k1/raw/, resumable), (a) annual peak gauge heights (OGC collection `peaks`, 00065, WY 2008-2025) and
(b) primary instantaneous 00065 series metadata (`time-series-metadata`). Writes
  data/k1/frame.csv   one row per usable (site, peak)
  data/k1/sample.csv  peaks of 1,200 randomly drawn sites (seed 20261126)
Usage (from Paper7): python -I src/k1/frame.py
"""
import csv
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/"
UA = {"User-Agent": "Paper7-research/0.1"}
if os.environ.get("USGS_API_KEY"):  # key is read from the environment, never stored in the project
    UA["X-Api-Key"] = os.environ["USGS_API_KEY"]
OUT = "data/k1"
STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "District of Columbia",
          "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine",
          "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
          "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
          "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia",
          "Washington", "West Virginia", "Wisconsin", "Wyoming", "Puerto Rico"]


def get(url):
    for a in range(30):  # rate limits wait as long as the server asks; network errors back off up to 5 min
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 429:
                wait = int(e.headers.get("Retry-After") or 120) + 5
            else:
                wait = min(300, 10 * (a + 1))
            print("  retry", a, e, f"waiting {wait} s", flush=True)
            time.sleep(wait)
    raise RuntimeError(url)


def pages(coll, params):
    url = API + coll + "/items?" + urllib.parse.urlencode({"f": "json", "limit": 10000, **params})
    while url:
        d = get(url)
        yield from d.get("features", [])
        url = next((l["href"] for l in d.get("links", []) if l.get("rel") == "next"), None)


def fetch(kind, path, coll, params_of):
    """Per-state cache in data/k1/raw/<kind>_<state>.jsonl, so an interrupted run resumes by state."""
    os.makedirs(f"{OUT}/raw", exist_ok=True)
    rows = []
    for st in STATES:
        sp = f"{OUT}/raw/{kind}_{st.replace(' ', '_')}.jsonl"
        if not os.path.exists(sp):
            with open(sp + ".part", "w", encoding="utf-8") as fh:
                n = 0
                for f in pages(coll, params_of(st)):
                    p = f["properties"]
                    if kind == "series":
                        p = {k: p.get(k) for k in ("id", "monitoring_location_id", "primary", "begin_utc", "end_utc", "thresholds",
                                                   "computation_period_identifier", "web_description", "state_name")}
                    else:
                        g = (f.get("geometry") or {}).get("coordinates") or [None, None]
                        p = {k: p.get(k) for k in ("monitoring_location_id", "time", "water_year", "value", "qualifier",
                                                   "state_name", "drainage_area", "time_zone_abbreviation", "site_type_code")}
                        p["lon"], p["lat"] = g[0], g[1]
                    fh.write(json.dumps(p) + "\n")
                    n += 1
            os.replace(sp + ".part", sp)
            print(kind, st, n, flush=True)
        rows += [json.loads(l) for l in open(sp, encoding="utf-8")]
    return rows


def opmax(thresholds):
    for t in thresholds or []:
        if t.get("Type") == "ThresholdAbove" and "Operational" in (t.get("Name") or ""):
            for per in t.get("Periods") or []:
                if per.get("SuppressData") and per.get("ReferenceValue") is not None:
                    return per["ReferenceValue"]
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    peaks = fetch("peaks", None, "peaks",
                  lambda st: {"state_name": st, "parameter_code": "00065", "time": "2007-10-01/2025-09-30"})
    series = fetch("series", None, "time-series-metadata",
                   lambda st: {"state_name": st, "parameter_code": "00065", "computation_period_identifier": "Points"})
    ser = {}
    for s in series:
        if s["primary"] != "Primary" or not s["begin_utc"]:
            continue
        b, e = dt.datetime.fromisoformat(s["begin_utc"]), dt.datetime.fromisoformat(s["end_utc"])
        site = s["monitoring_location_id"]
        if site not in ser or b < ser[site][0]:
            ser[site] = (b, e, opmax(s["thresholds"]), s["id"])
    frame = []
    for p in peaks:
        site = p["monitoring_location_id"]
        if site not in ser or p["value"] in (None, ""):
            continue
        d = dt.datetime.fromisoformat(p["time"][:10]).replace(tzinfo=dt.timezone.utc)
        b, e, om, sid = ser[site]
        if d - dt.timedelta(days=16) < b or d + dt.timedelta(days=17) > e:
            continue
        frame.append({"site": site, "peak_date": p["time"][:10], "water_year": p["water_year"], "peak_stage": p["value"],
                      "qualifier": json.dumps(p["qualifier"]) if p["qualifier"] else "", "state": p["state_name"],
                      "lat": p["lat"], "lon": p["lon"], "drainage_area": p["drainage_area"], "tz": p["time_zone_abbreviation"],
                      "op_max": om if om is not None else "", "series_id": sid})
    # one peak per site and water year (the peaks file can carry duplicates)
    uniq = {}
    for r in frame:
        uniq.setdefault((r["site"], r["water_year"]), r)
    frame = list(uniq.values())
    cols = list(frame[0])
    with open(f"{OUT}/frame.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(frame)
    by_site = {}
    for r in frame:
        by_site.setdefault(r["site"], []).append(r)
    eligible = sorted(s for s, rs in by_site.items() if len(rs) >= 5)
    rng = random.Random(20261126)
    chosen = set(rng.sample(eligible, min(1200, len(eligible))))
    sample = [r for r in frame if r["site"] in chosen]
    with open(f"{OUT}/sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(sample, key=lambda r: (r["site"], r["peak_date"])))
    print(f"peaks {len(peaks)}, primary series sites {len(ser)}, frame peaks {len(frame)}, frame sites {len(by_site)}, "
          f"eligible sites (>=5 peaks) {len(eligible)}, sampled sites {len(chosen)}, sampled peaks {len(sample)}")


if __name__ == "__main__":
    main()
