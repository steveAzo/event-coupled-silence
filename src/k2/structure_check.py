"""K2: structure of the coupling-constrained age-optimal policy (docs/K2_THEORY_SKETCH.md, next step 5).

The constrained optimum (min average age s.t. P(dark | event) <= g) mixes at most two deterministic policies that
are optimal for the Lagrangian cost  c(s, b, a) = a + nu * 1{s = event, b = 0}  (Beutler and Ross 1985; Altman 1999).
For each regime and each multiplier nu, this script computes the Lagrangian-optimal deterministic policy by relative
value iteration (defined in every state, unlike the LP) and tests:
  S1  threshold in age: for each (s, b) the policy sends iff a >= theta(s, b)          (count of violations)
  S2  monotone in battery: theta(s, b) nonincreasing in b                              (count of violations)
  S3  event versus calm: sign of theta(event, b) - theta(calm, b)
It prints the threshold table theta(s, b) for every nu, and the resulting P(dark | event) and average age.
Output: results/k2/structure_check.txt.  Usage (from Paper7): python -I src/k2/structure_check.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sketch import build, summarize  # noqa: E402

A_CAP = 60
OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def matrices(states, P):
    n = len(states)
    T0, T1 = np.zeros((n, n)), np.zeros((n, n))
    can = np.zeros(n, bool)
    for i in range(n):
        for j, p in P[(i, 0)]:
            T0[i, j] += p
        if (i, 1) in P:
            can[i] = True
            for j, p in P[(i, 1)]:
                T1[i, j] += p
    return T0, T1, can


def rvi(states, T0, T1, can, nu, iters=200000, tol=1e-10):
    c = np.array([a + (nu if (s == 1 and b == 0) else 0.0) for s, b, a in states])
    h = np.zeros(len(states))
    for _ in range(iters):
        q0 = c + T0 @ h
        q1 = np.where(can, c + T1 @ h, np.inf)
        hn = np.minimum(q0, q1)
        hn = 0.5 * h + 0.5 * (hn - hn[0])  # aperiodicity transform
        if np.max(np.abs(hn - h)) < tol:
            h = hn
            break
        h = hn
    q0 = c + T0 @ h
    q1 = np.where(can, c + T1 @ h, np.inf)
    return (q1 < q0 - 1e-9).astype(int)


def stationary(T0, T1, u):
    T = np.where(u[:, None] == 1, T1, T0)
    x = np.ones(T.shape[0]) / T.shape[0]
    for _ in range(50000):
        x2 = x @ T
        if np.abs(x2 - x).sum() < 1e-13:
            break
        x = x2
    return x2 / x2.sum()


def analyse(states, idx, u, K):
    thr, s1 = {}, 0
    for s in (0, 1):
        for b in range(1, K + 1):
            acts = [u[idx[(s, b, a)]] for a in range(1, A_CAP + 1)]
            first = next((a for a, v in zip(range(1, A_CAP + 1), acts) if v == 1), None)
            thr[(s, b)] = first
            if first is not None:
                s1 += sum(1 for a in range(first, A_CAP + 1) if acts[a - 1] == 0)
    s2 = 0
    for s in (0, 1):
        ts = [thr[(s, b)] if thr[(s, b)] is not None else A_CAP + 1 for b in range(1, K + 1)]
        s2 += sum(1 for x, y in zip(ts, ts[1:]) if y > x)
    diff = [(thr[(1, b)] or A_CAP + 1) - (thr[(0, b)] or A_CAP + 1) for b in range(1, K + 1)]
    return thr, s1, s2, diff


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    NUS = (0, 5, 20, 100, 1000)
    totals = {"policies": 0, "S1 violations": 0, "S2 violations": 0}
    for l0, l1, K, a10 in itertools.product((0.3, 0.6), (0.02, 0.1), (2, 4, 8), (0.10, 0.03)):
        a01 = 0.02
        states, idx, P = build(K, A_CAP, {0: l0, 1: l1}, {0: 0.95, 1: 0.70}, a01, a10)
        T0, T1, can = matrices(states, P)
        say(f"regime lam_calm={l0} lam_event={l1} K={K} mean_event={1/a10:.0f}")
        for nu in NUS:
            u = rvi(states, T0, T1, can, nu)
            thr, s1, s2, diff = analyse(states, idx, u, K)
            r = summarize(states, stationary(T0, T1, u))
            totals["policies"] += 1
            totals["S1 violations"] += s1
            totals["S2 violations"] += s2
            fmt = lambda s: " ".join(str(thr[(s, b)] if thr[(s, b)] is not None else "-") for b in range(1, K + 1))
            say(f"  nu={nu:5}: theta calm [b=1..{K}] {fmt(0)} | theta event {fmt(1)} | S1 {s1} S2 {s2} | "
                f"event-calm {diff} | avg age {r['avg age']:.3f} P(dark|event) {r['P(dark|event)']:.3f}")
    say()
    say(f"TOTAL {totals}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/structure_check.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
