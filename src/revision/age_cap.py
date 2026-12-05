"""Revision check: does the freshness trade-off of Theorem 1(c) depend on the age cap? (post hoc, 2026-12-05 review)

Same model and regimes as results/k2/silence_theorem_ack.txt (section C4''), built by src/k2/silence_theorem_ack.py; the LP
is solved here with a sparse constraint matrix so that larger caps fit in memory. For each regime and cap A it reports the
alarm-loss floor, the unconstrained age optimum, and the least average age under caps on P(L) at floor + delta, together
with the stationary probability that the age sits at the cap (zero mass at the cap means the capped and uncapped problems
coincide for that policy).
Writes results/revision/age_cap.md (rows appended as they finish). Usage (from Paper7):
  python -I src/revision/age_cap.py                 all regimes and caps
  python -I src/revision/age_cap.py K d rho A [A..]  one regime, the listed caps (appends)
"""
import datetime as dt
import os
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack, csr_matrix

sys.path.insert(0, "src/k2")
from silence_theorem_ack import build  # noqa: E402

CAPS = [40, 80, 160, 320]
DELTAS = [0.0005, 0.002, 0.01, 0.03, 0.1]
BASE = dict(a01=0.02, a10=0.10, lam={0: 0.6, 1: 0.1}, eta=0.05)
REGIMES = [(4, 3, 0.7), (8, 6, 0.9), (2, 6, 0.7)]


def solve(states, T, cost_vec, keys, ub_rows=None, ub_vals=None):
    n, m = len(states), len(keys)
    r, c, v = [], [], []
    for j, (i, u) in enumerate(keys):
        r.append(i); c.append(j); v.append(1.0)
        for k, pr in T[(i, u)]:
            r.append(k); c.append(j); v.append(-pr)
    Aeq = vstack([coo_matrix((v, (r, c)), shape=(n, m)), csr_matrix(np.ones((1, m)))]).tocsr()
    beq = np.zeros(n + 1)
    beq[n] = 1
    A_ub = csr_matrix(np.array(ub_rows)) if ub_rows is not None else None
    res = linprog(cost_vec, A_ub=A_ub, b_ub=ub_vals, A_eq=Aeq, b_eq=beq, bounds=(0, None), method="highs")
    return (res.fun, res.x) if res.status == 0 else (None, None)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L = ["# Age cap check for Theorem 1(c)", "", f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} by src/revision/age_cap.py "
         f"(post hoc). Regimes and P(L) caps as results/k2/silence_theorem_ack.txt, section C4''; onset 0.02, end 0.10, "
         f"harvest 0.6/0.1, rho_calm 0.95.", "",
         "| K, d, rho_event | age cap A | floor P(L) | unconstrained: age, P(L), mass at cap | " +
         " | ".join(f"P(L) <= floor + {d:g}: age (mass at cap)" for d in DELTAS) + " |",
         "|---|---|---|---|" + "---|" * len(DELTAS)]
    path = "results/revision/age_cap.md"
    os.makedirs("results/revision", exist_ok=True)
    if len(sys.argv) > 1:
        regimes = [(int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]))]
        caps = [int(x) for x in sys.argv[4:]]
        if os.path.exists(path):
            L = []
    else:
        regimes, caps = REGIMES, CAPS
    if L:
        open(path, "w", encoding="utf-8").write(chr(10).join(L) + chr(10))
    for K, d, r1 in regimes:
        for A in caps:
            p = dict(BASE, K=K, d=d, A=A, rho={0: 0.95, 1: r1})
            st, idx, T, loss = build(p)
            pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))
            keys = sorted(T)
            lv = np.array([loss[k] / pon for k in keys])
            age = np.array([st[i][2] for i, _ in keys], float)
            atcap = np.array([1.0 if st[i][2] == A else 0.0 for i, _ in keys])
            vmin, _ = solve(st, T, lv, keys)
            va, xa = solve(st, T, age, keys)
            cells = []
            for dl in DELTAS:
                v, x = solve(st, T, age, keys, [lv], [vmin + dl])
                cells.append(f"{v:.3f} ({atcap @ x:.1e})" if v is not None else "infeasible")
            row = f"| {K}, {d}, {r1} | {A} | {vmin:.5f} | {va:.3f}, {lv @ xa:.4f}, {atcap @ xa:.1e} | " + " | ".join(cells) + " |"
            print(row, flush=True)
            open(path, "a", encoding="utf-8").write(row + "\n")


if __name__ == "__main__":
    main()
