"""K2 Theorem 3(e): reserve-threshold structure without acknowledgments, case lambda_event = 0 (docs/K2_THEORY_SKETCH.md Sec 10.5).

Reduction: with no harvest during events, the problem embeds at onsets. State m = battery at onset. In the window the
node sends front-loaded; with j sends made the alarm is lost w.p. (1 - rho)^j and the reserve is m - j; the event lasts
T window steps (P(T = t) = a10 (1 - a10)^(t-1)), so j <= min(m, d, T). After the window the node is silent; the next
onset battery is min(x + N, K) with N the harvest over the calm period (geometric length, Bernoulli(lambda_calm) per step).
Relative value iteration on m = 0..K:
    V(m) + g = E_T[ min_{j <= min(m, d, T)} psi_m(j) ],   psi_m(j) = (1 - rho)^j + H(m - j),   H(x) = E[V(min(x + N, K))]
Checks per regime (lambda_event = 0 regimes of the 132-regime sweep):
  R1 g equals the full no-ACK LP floor (src/k2/noack.py);
  R2 V convex and nonincreasing in m; H convex and nonincreasing;
  R3 r*(m) = smallest argmin of psi_m and the reserve m - r*(m) are both nondecreasing in m (increments <= 1).
Prints the reserve table r*(m), m - r*(m).  Output: results/k2/reserve_table.txt.
Usage (from Paper7): python -I src/k2/reserve_table.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noack  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def harvest_kernel(K, lam0, a01):
    """M[x, y] = P(next onset battery = y | reserve x), calm length L ~ Geom(a01) on {1, 2, ...}."""
    M = np.zeros((K + 1, K + 1))
    for x in range(K + 1):
        dist = np.zeros(K + 1)
        dist[x] = 1.0
        out = np.zeros(K + 1)
        stay = 1.0
        for _ in range(5000):  # one calm step: harvest, then the calm period ends w.p. a01
            nxt = np.zeros(K + 1)
            nxt[:K] += dist[:K] * (1 - lam0)
            nxt[1:] += dist[:K] * lam0
            nxt[K] += dist[K]
            dist = nxt
            out += a01 * dist
            dist = (1 - a01) * dist
            stay *= 1 - a01
            if stay < 1e-15:
                break
        M[x] = out / out.sum()
    return M


def solve(K, d, rho, a10, lam0, a01, iters=200000, tol=1e-13):
    M = harvest_kernel(K, lam0, a01)
    tmax = 400
    pT = np.array([a10 * (1 - a10) ** (t - 1) for t in range(1, tmax + 1)])
    pT[-1] += 1 - pT.sum()
    V = np.zeros(K + 1)
    for _ in range(iters):
        H = M @ V
        newV = np.zeros(K + 1)
        for m in range(K + 1):
            psi = np.array([(1 - rho) ** j + H[m - j] for j in range(0, min(m, d) + 1)])
            pref = np.minimum.accumulate(psi)  # best index reachable when at most n sends can be made
            n_t = np.minimum(np.arange(1, tmax + 1), min(m, d))
            newV[m] = float(pT @ pref[n_t])
        g = newV[0] - V[0]
        newV -= newV[0]
        if np.max(np.abs(newV - V)) < tol:
            V = newV
            break
        V = newV
    H = M @ V
    r = []
    for m in range(K + 1):
        psi = [(1 - rho) ** j + H[m - j] for j in range(0, min(m, d) + 1)]
        r.append(int(np.argmin(psi)))
    return g, V, H, r


def convex(f):
    return bool(np.all(np.diff(f, 2) >= -1e-9))


def nonincr(f):
    return bool(np.all(np.diff(f) <= 1e-9))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("K d lam_calm a01 a10 rho | 1-D value g | full no-ACK LP floor | gap | V convex,nonincr | H convex,nonincr | "
        "r* and reserve nondecreasing | reserve table m:r*(m)")
    bad = 0
    regs = [(K, d, l0, a01, a10, r1) for K, d, l0, a01, a10, r1 in
            itertools.product((2, 4, 8), (3, 6), (0.05, 0.3, 0.6), (0.05, 0.3), (0.1, 0.5), (0.5, 0.9))]
    for K, d, l0, a01, a10, r1 in regs:
        g, V, H, r = solve(K, d, r1, a10, l0, a01)
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: 0.0}, rho={0: 0.95, 1: r1})
        _, v_no, _, _, _, _ = noack.floors(p)
        res = [m - r[m] for m in range(K + 1)]
        mono = all(0 <= r[m + 1] - r[m] <= 1 and 0 <= res[m + 1] - res[m] <= 1 for m in range(K))
        ok = abs(g - v_no) < 1e-6 and convex(V) and nonincr(V) and convex(H) and nonincr(H) and mono
        bad += not ok
        say(f"{K} {d} {l0} {a01} {a10} {r1} | {g:.6f} | {v_no:.6f} | {g - v_no:+.1e} | {convex(V)},{nonincr(V)} | "
            f"{convex(H)},{nonincr(H)} | {mono} | " + " ".join(f"{m}:{r[m]}" for m in range(K + 1)))
    say(f"\n{len(regs)} regimes, any check failed in {bad}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/reserve_table.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
