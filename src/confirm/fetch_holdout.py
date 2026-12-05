"""Fetch the stage windows for the frozen spatial holdout C1 (docs/REPLAY_FREEZE.md).

Same request, filters, pacing and caching as src/k1/fetch_windows.py (whose work() and get() are reused unchanged),
for the rows of frozen/holdout_c1_sample.csv; cache data/holdout/cont/. Random site order (seed 20261128).
Usage (from Paper7): python -I src/confirm/fetch_holdout.py
"""
import csv
import os
import random
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "src/k1")
import fetch_windows as fw  # noqa: E402

fw.DIR = "data/holdout/cont"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(fw.DIR, exist_ok=True)
    rows = list(csv.DictReader(open("frozen/holdout_c1_sample.csv", encoding="utf-8")))
    order = sorted({r["site"] for r in rows})
    random.Random(20261128).shuffle(order)
    rank = {s: i for i, s in enumerate(order)}
    rows.sort(key=lambda r: (rank[r["site"]], r["peak_date"]))
    todo = [r for r in rows if not os.path.exists(f"{fw.DIR}/{r['site']}_{r['peak_date']}.json")]
    print(f"holdout peaks {len(rows)}, to fetch {len(todo)}", flush=True)
    stats = {"ok": 0, "fail": 0}
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda r: fw.work(r, stats, len(todo)), todo))
    print(f"done: ok {stats['ok']} fail {stats['fail']}", flush=True)


if __name__ == "__main__":
    main()
