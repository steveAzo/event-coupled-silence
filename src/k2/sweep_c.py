"""K2 Part C regime sweep: is the age-optimal policy dark during events when energy is scarce or events are long?
For each regime: unconstrained age-optimal policy (LP), then the cost in average age of halving P(dark | event).
Output: results/k2/sweep_c.txt. Usage (from Paper7): python -I src/k2/sweep_c.py
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sketch import build, cmdp, summarize  # noqa: E402

out = []
hdr = "lam_calm lam_event K mean_event | opt: avg_age P(dark|event) P(dark|calm) P(event|dark) | halved: avg_age (cost %)"
print(hdr); out.append(hdr)
for l0, l1, K, a10 in itertools.product((0.3, 0.6), (0.02, 0.1), (2, 4, 8), (0.10, 0.03)):
    a01 = 0.02
    st, idx, P = build(K, 60, {0: l0, 1: l1}, {0: 0.95, 1: 0.70}, a01, a10)
    pe = a01 / (a01 + a10)
    pi, _ = cmdp(st, idx, P, None, pe)
    r = summarize(st, pi)
    pi2, _ = cmdp(st, idx, P, r["P(dark|event)"] / 2, pe)
    r2 = summarize(st, pi2) if pi2 is not None else None
    s = (f"{l0} {l1} {K} {1/a10:.0f} | {r['avg age']:.2f} {r['P(dark|event)']:.3f} {r['P(dark|calm)']:.3f} {r['P(event|dark)']:.3f} | "
         + (f"{r2['avg age']:.2f} ({100*(r2['avg age']/r['avg age']-1):.1f}%)" if r2 else "infeasible"))
    print(s, flush=True); out.append(s)
os.makedirs("results/k2", exist_ok=True)
open("results/k2/sweep_c.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
