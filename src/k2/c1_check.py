"""K2, conjecture C1: numerical check of the reserve-isomorphism bound (docs/K2_THEORY_SKETCH.md, Sec 6).

Claims checked, per regime of the 24-regime sweep:
  L1  permanent one-unit reserve in a capacity-K node is isomorphic to a capacity-(K-1) node:
      the stationary law of the (K-1) optimum, shifted b -> b+1, is stationary in the K-system under the lifted policy
      pi_R(s, b, a) = pi*_{K-1}(s, b-1, a) (no send at b <= 1); so the reserve policy has age J*_{K-1} and no darkness.
      Reported: lifted age and the stationarity residual |pi T - pi|_1.
  L2  J*(g) is convex and nonincreasing in g (checked on a grid).
  T1  bound: J*(g) - J*_K <= (1 - g/d*) (J*_{K-1} - J*_K) for g <= d*; reported at g = d*/2 with the actual LP value.
Output: results/k2/c1_check.txt.  Usage (from Paper7): python -I src/k2/c1_check.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sketch import build, summarize  # noqa: E402
from scipy.optimize import linprog  # noqa: E402

A_CAP = 60


def solve(states, P, gamma=None, p_event=None):
    """Return (stationary distribution, randomised policy dict state_index -> P(send))."""
    keys = sorted(P)
    col = {k: i for i, k in enumerate(keys)}
    n, m = len(states), len(keys)
    cost = np.array([states[i][2] for i, _ in keys], float)
    Aeq = np.zeros((n + 1, m))
    for (i, u), j in col.items():
        Aeq[i, j] += 1.0
        for k, p in P[(i, u)]:
            Aeq[k, j] -= p
    Aeq[n, :] = 1.0
    beq = np.zeros(n + 1)
    beq[n] = 1.0
    A_ub = b_ub = None
    if gamma is not None:
        A_ub = np.zeros((1, m))
        for (i, u), j in col.items():
            if states[i][0] == 1 and states[i][1] == 0:
                A_ub[0, j] = 1.0
        b_ub = np.array([gamma * p_event])
    r = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=Aeq, b_eq=beq, bounds=(0, None), method="highs")
    if r.status != 0:
        return None, None
    pi = np.zeros(n)
    for (i, u), j in col.items():
        pi[i] += r.x[j]
    pol = {}
    for i in range(n):
        y1 = r.x[col[(i, 1)]] if (i, 1) in col else 0.0
        pol[i] = y1 / pi[i] if pi[i] > 1e-12 else 0.0
    return pi, pol


def evaluate(states, P, psend):
    n = len(states)
    T = np.zeros((n, n))
    for i in range(n):
        p1 = psend(i) if (i, 1) in P else 0.0
        for u, w in ((1, p1), (0, 1 - p1)):
            if w <= 0:
                continue
            for j, p in P[(i, u)]:
                T[i, j] += w * p
    # stationary distribution by power iteration from a start with battery >= 1 (the reserve chain never reaches b = 0)
    x = np.ones(n) / n
    for _ in range(20000):
        x2 = x @ T
        if np.abs(x2 - x).sum() < 1e-13:
            break
        x = x2
    return x2 / x2.sum()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = []

    def say(s):
        out.append(s)
        print(s, flush=True)

    say("lam_calm lam_event K mean_event | J*_K d* | J*_{K-1} | L1: lifted age, stationarity residual | "
        "g=d*/2: LP age, T1 bound, bound slack | L2 convex+monotone")
    for l0, l1, K, a10 in itertools.product((0.3, 0.6), (0.02, 0.1), (2, 4, 8), (0.10, 0.03)):
        a01 = 0.02
        lam, rho = {0: l0, 1: l1}, {0: 0.95, 1: 0.70}
        pe = a01 / (a01 + a10)
        stK, idxK, PK = build(K, A_CAP, lam, rho, a01, a10)
        stM, idxM, PM = build(K - 1, A_CAP, lam, rho, a01, a10)
        piK, _ = solve(stK, PK)
        rK = summarize(stK, piK)
        JK, dstar = rK["avg age"], rK["P(dark|event)"]
        piM, polM = solve(stM, PM)
        JM = summarize(stM, piM)["avg age"]
        # L1: lift the (K-1) optimal policy to the K-system with a one-unit reserve
        def psend(i, stK=stK, idxM=idxM, polM=polM):
            s, b, a = stK[i]
            if b <= 1:
                return 0.0
            return polM[idxM[(s, b - 1, a)]]
        # exact test of the isomorphism: lift the (K-1) stationary law (b -> b+1) and check it is stationary
        # for the lifted policy in the K-system (states the (K-1) optimum never visits carry zero mass)
        piR = np.zeros(len(stK))
        for j, (s, b, a) in enumerate(stM):
            piR[idxK[(s, b + 1, a)]] = piM[j]
        T = np.zeros((len(stK), len(stK)))
        for i in range(len(stK)):
            if piR[i] <= 0:
                continue
            p1 = psend(i) if (i, 1) in PK else 0.0
            for u, w in ((1, p1), (0, 1 - p1)):
                if w > 0:
                    for j, p in PK[(i, u)]:
                        T[i, j] += w * p
        resid = float(np.abs(piR @ T - piR).sum())
        rR = summarize(stK, piR)
        darkR = resid  # report the stationarity residual; P(dark) is 0 by construction (no mass at b = 0)
        # T1 at g = d*/2
        g = dstar / 2
        piG, _ = solve(stK, PK, g, pe)
        JG = summarize(stK, piG)["avg age"]
        bound = JK + (1 - g / dstar) * (JM - JK)
        # L2 on a grid of g in (0, d*]
        grid = np.linspace(dstar * 0.05, dstar, 8)
        vals = []
        for gg in grid:
            pg, _ = solve(stK, PK, gg, pe)
            vals.append(summarize(stK, pg)["avg age"] if pg is not None else np.inf)
        vals = np.array(vals)
        mono = bool(np.all(np.diff(vals) <= 1e-7))
        conv = bool(np.all(vals[:-2] + vals[2:] - 2 * vals[1:-1] >= -1e-6))
        say(f"{l0} {l1} {K} {1/a10:.0f} | {JK:.4f} {dstar:.3f} | {JM:.4f} | {rR['avg age']:.4f}, {darkR:.1e} | "
            f"{JG:.4f}, {bound:.4f}, {bound - JG:.4f} | {conv and mono}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/c1_check.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
