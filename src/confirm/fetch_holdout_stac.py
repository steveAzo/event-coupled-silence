"""Fetch the holdout C1 stage windows from the USGS STAC parquet files (deviation D1, docs/REPLAY_FREEZE_DEVIATION.md).

The frozen fetcher (src/k1/fetch_windows.py via src/confirm/fetch_holdout.py) pulls each 33-day window from the OGC
'continuous' endpoint at 1,000 requests/hour. USGS advised (WDFN team, e-mail of 2026-11-30) using the STAC service,
which serves the whole period of record of a station as one parquet file at 10,000 files/hour. This script rebuilds
exactly the same cache files from those parquet files: rows of the peak's primary series (time_series_id from
frozen/holdout_c1_sample.csv) with approval_status 'Approved', times from peak_date - 16 d to peak_date + 17 d
inclusive (UTC), written as {"n": count, "rows": [[iso_time, value, qualifier], ...]} in time order.
No frozen file is changed; the frozen confirmation (src/confirm/confirm_replay.py) reads the cache unchanged.

Modes (from Paper7):
  python -I src/confirm/fetch_holdout_stac.py test N   rebuild every cached window of N fully cached sites and
                                                        compare with the OGC files byte for byte (nothing written)
  python -I src/confirm/fetch_holdout_stac.py fetch    write the missing windows; existing files are never touched
Downloads go to a scratch folder one station at a time and are deleted after use (disk space is short).
The USGS key is read from the environment variable USGS_API_KEY and sent as a header.
"""
import csv
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.request
from collections import defaultdict

import pyarrow.compute as pc
import pyarrow.parquet as pq

URL = "https://api.waterdata.usgs.gov/stac-files/continuous/{s}/{s}.parquet"
DIR = "data/holdout/cont"
TMP = os.environ.get("STAC_TMP", "data/holdout/stac_tmp")
KEY = os.environ.get("USGS_API_KEY", "")
HDR = {"User-Agent": "Paper7-research/0.1"}
if KEY:
    HDR["X-Api-Key"] = KEY


def download(site):
    os.makedirs(TMP, exist_ok=True)
    path = f"{TMP}/{site}.parquet"
    for a in range(30):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(s=site), headers=HDR), timeout=600) as r:
                with open(path + ".part", "wb") as fh:
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        fh.write(b)
            os.replace(path + ".part", path)
            return path
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 404:
                print(f"  {site}: no STAC file (404)", flush=True)
                return None
            if getattr(e, "code", None) == 429:
                ra = int(e.headers.get("Retry-After") or 120)
                print(f"  429, pausing {ra} s", flush=True)
                time.sleep(ra + 5)
            else:
                print(f"  {site}: network error {str(e)[:80]}, retry {a} {time.strftime('%H:%M:%S')}", flush=True)
                time.sleep(min(300, 10 * (a + 1)))
    return None


def windows(path, peaks):
    """Rebuild the cache record of every peak of one site from its parquet file."""
    out = {}
    sids = sorted({r["series_id"] for r in peaks})
    t = pq.read_table(path, columns=["time_series_id", "time", "value", "approval_status", "qualifier"],
                      filters=[("time_series_id", "in", sids)])
    t = t.filter(pc.equal(t["approval_status"], "Approved"))
    for r in peaks:
        d = dt.date.fromisoformat(r["peak_date"])
        t0 = dt.datetime.combine(d - dt.timedelta(days=16), dt.time(), dt.timezone.utc)
        t1 = dt.datetime.combine(d + dt.timedelta(days=17), dt.time(), dt.timezone.utc)
        w = t.filter(pc.and_(pc.equal(t["time_series_id"], r["series_id"]),
                             pc.and_(pc.greater_equal(t["time"], t0), pc.less_equal(t["time"], t1))))
        w = w.sort_by("time")
        rows = []
        for tm, v, q in zip(w["time"].to_pylist(), w["value"].to_pylist(), w["qualifier"].to_pylist()):
            rows.append([tm.isoformat(), v, list(q) if q is not None else None])
        out[r["peak_date"]] = {"n": len(rows), "rows": rows}
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1]
    rows = list(csv.DictReader(open("frozen/holdout_c1_sample.csv", encoding="utf-8")))
    by_site = defaultdict(list)
    for r in rows:
        by_site[r["site"]].append(r)
    cached = lambda s, r: os.path.exists(f"{DIR}/{s}_{r['peak_date']}.json")  # noqa: E731
    if mode == "test":
        full = sorted(s for s, ps in by_site.items() if all(cached(s, r) for r in ps))
        random.Random(20261130).shuffle(full)
        n_sites, n_win, bad = 0, 0, []
        for s in full[: int(sys.argv[2])]:
            p = download(s)
            if p is None:
                bad.append((s, "no file")); continue
            got = windows(p, by_site[s])
            os.remove(p)
            n_sites += 1
            for r in by_site[s]:
                old = json.load(open(f"{DIR}/{s}_{r['peak_date']}.json", encoding="utf-8"))
                new = got[r["peak_date"]]
                n_win += 1
                if json.dumps(old, sort_keys=True) != json.dumps(new, sort_keys=True):
                    a, b = {tuple(map(json.dumps, x)) for x in old["rows"]}, {tuple(map(json.dumps, x)) for x in new["rows"]}
                    bad.append((s, r["peak_date"], old["n"], new["n"], len(a - b), len(b - a)))
            print(f"{s}: {len(by_site[s])} windows compared", flush=True)
        print(f"TEST sites {n_sites} windows {n_win} mismatched {len(bad)}")
        for b in bad[:30]:
            print("  mismatch (site, peak, n OGC, n STAC, only OGC, only STAC):", b)
        return
    todo = [s for s, ps in by_site.items() if not all(cached(s, r) for r in ps)]
    random.Random(20261128).shuffle(todo)
    print(f"sites to fetch {len(todo)}", flush=True)
    done = 0
    for s in todo:
        p = download(s)
        if p is None:
            continue
        got = windows(p, by_site[s])
        os.remove(p)
        for r in by_site[s]:
            path = f"{DIR}/{s}_{r['peak_date']}.json"
            if os.path.exists(path):
                continue
            with open(path + ".part", "w", encoding="utf-8") as fh:
                json.dump(got[r["peak_date"]], fh)
            os.replace(path + ".part", path)
        done += 1
        if done % 25 == 0:
            print(f"{done}/{len(todo)} sites {time.strftime('%H:%M:%S')}", flush=True)
    print(f"done: {done} of {len(todo)} sites", flush=True)


if __name__ == "__main__":
    main()
