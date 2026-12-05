"""K1 step 2: fetch the instantaneous stage record around every sampled peak (docs/K1_PROTOCOL.md).

For each row of data/k1/sample.csv, pulls approved values of the primary 00065 series from
peak_date - 16 d to peak_date + 17 d (UTC) and caches them as data/k1/cont/<site>_<date>.json:
  {"n": count, "rows": [[iso_time, value, qualifier], ...]}
Resumable (cached files are skipped); 4 worker threads; paced to 1,000 requests/hour (the limit with or without a key); sends the key in the environment
variable USGS_API_KEY holds a key (https://api.waterdata.usgs.gov/signup/); honours Retry-After on HTTP 429.
Usage (from Paper7): python -I src/k1/fetch_windows.py [limit]
"""
import csv
import datetime as dt
import json
import os
import random
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?"
UA = {"User-Agent": "Paper7-research/0.1"}
KEY = os.environ.get("USGS_API_KEY", "")
if KEY:
    UA["X-Api-Key"] = KEY
GAP_S = 3.7  # the API allows 1,000 requests per hour, with or without a key
NEXT = {"t": 0.0}
DIR = "data/k1/cont"
LOCK = threading.Lock()
PAUSE = {"until": 0.0}


def get(url):
    for a in range(30):  # a network outage is waited out (up to about 2 h) instead of skipping peaks
        with LOCK:  # pace requests globally
            slot = max(NEXT["t"], PAUSE["until"], time.time())
            NEXT["t"] = slot + GAP_S
        if slot > time.time():
            time.sleep(slot - time.time())
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 429:
                ra = int(e.headers.get("Retry-After") or 120)
                with LOCK:
                    PAUSE["until"] = max(PAUSE["until"], time.time() + ra + 5)
                print(f"  429, pausing {ra} s {time.strftime('%H:%M:%S')}", flush=True)
            else:
                print(f"  network error {e}, retry {a} {time.strftime('%H:%M:%S')}", flush=True)
                time.sleep(min(300, 10 * (a + 1)))
    return None


def work(r, stats, total):
    path = f"{DIR}/{r['site']}_{r['peak_date']}.json"
    if os.path.exists(path):
        return
    d = dt.date.fromisoformat(r["peak_date"])
    t0, t1 = d - dt.timedelta(days=16), d + dt.timedelta(days=17)
    params = {"f": "json", "limit": 50000, "monitoring_location_id": r["site"], "parameter_code": "00065",
              "time": f"{t0}T00:00:00Z/{t1}T00:00:00Z", "properties": "time,value,qualifier,approval_status,time_series_id"}
    url = API + urllib.parse.urlencode(params)
    rows = []
    while url:
        js = get(url)
        if js is None:
            with LOCK:
                stats["fail"] += 1
            return
        for f in js.get("features", []):
            p = f["properties"]
            if p.get("time_series_id") == r["series_id"] and p.get("approval_status") == "Approved":
                rows.append([p["time"], p["value"], p.get("qualifier")])
        url = next((l["href"] for l in js.get("links", []) if l.get("rel") == "next"), None)
    with open(path + ".part", "w", encoding="utf-8") as fh:
        json.dump({"n": len(rows), "rows": rows}, fh)
    os.replace(path + ".part", path)
    with LOCK:
        stats["ok"] += 1
        done = stats["ok"] + stats["fail"]
        if done % 100 == 0:
            print(f"{done}/{total} ok {stats['ok']} fail {stats['fail']} {time.strftime('%H:%M:%S')}", flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(DIR, exist_ok=True)
    rows = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    order = sorted({r["site"] for r in rows})
    random.Random(20261127).shuffle(order)  # random site order, peaks of a site kept together: interim results are unbiased
    rank = {s: i for i, s in enumerate(order)}
    rows.sort(key=lambda r: (rank[r["site"]], r["peak_date"]))
    todo = [r for r in rows if not os.path.exists(f"{DIR}/{r['site']}_{r['peak_date']}.json")]
    if len(sys.argv) > 1:  # optional limit for a smoke test
        todo = todo[: int(sys.argv[1])]
    print(f"sample peaks {len(rows)}, to fetch {len(todo)}", flush=True)
    stats = {"ok": 0, "fail": 0}
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda r: work(r, stats, len(todo)), todo))
    print(f"done: ok {stats['ok']} fail {stats['fail']}", flush=True)


if __name__ == "__main__":
    main()
