"""K1 helper: state, drainage area and time zone for every USGS monitoring location (the `peaks`
collection returns these fields as null). One paged request series per state.
Output: data/k1/site_meta.csv (site, state, drainage_area, tz). Resumable per state (data/k1/raw/meta_<state>.jsonl).
Usage (from Paper7): python -I src/k1/site_meta.py
"""
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame import STATES, get  # noqa: E402

API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/monitoring-locations/items?"
KEY = os.environ.get("USGS_API_KEY", "")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs("data/k1/raw", exist_ok=True)
    out = []
    for st in STATES:
        sp = f"data/k1/raw/meta_{st.replace(' ', '_')}.jsonl"
        if not os.path.exists(sp):
            url = API + urllib.parse.urlencode({"f": "json", "limit": 10000, "state_name": st, "site_type_code": "ST",
                                                "properties": "id,drainage_area,time_zone_abbreviation"})
            with open(sp + ".part", "w", encoding="utf-8") as fh:
                while url:
                    d = get(url)
                    for f in d.get("features", []):
                        p = f["properties"]
                        fh.write(json.dumps({"site": f.get("id") or p.get("id"), "state": st, "drainage_area": p.get("drainage_area"),
                                             "tz": p.get("time_zone_abbreviation")}) + "\n")
                    url = next((l["href"] for l in d.get("links", []) if l.get("rel") == "next"), None)
                    time.sleep(1)
            os.replace(sp + ".part", sp)
            print("meta", st, flush=True)
        out += [json.loads(l) for l in open(sp, encoding="utf-8")]
    with open("data/k1/site_meta.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["site", "state", "drainage_area", "tz"])
        w.writeheader()
        w.writerows(out)
    print("sites", len(out), "with drainage area", sum(1 for o in out if o["drainage_area"]))


if __name__ == "__main__":
    main()
