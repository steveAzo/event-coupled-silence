"""K2 Theorem 3(e) with harvest during events (lambda_event > 0): numerical check of the property set used in the
proof (docs/K2_THEORY_SKETCH.md Sec 10.6).

Onset-embedded dynamic program. Onset value V(m). After the window: H_e(x) (event continues: harvest lambda_event per
step until it ends, then calm) and H_c(x) (event ended: calm), both E[V(next onset battery)]. Window values, c = d..1:
    T_e(b, k) = f(k) + H_e(b),  f(k) = (1 - rho)^k
    G_c(y, k) = sum_h P(h) [ a10 (f(k) + H_c(min(y + h, K))) + (1 - a10) W_{c+1}(min(y + h, K), k) ],  W_{d+1} = T_e
    W_c(b, k) = min( G_c(b, k), G_c(b - 1, k + 1) )   (second option only if b >= 1)
    V(m) = W_1(m, 0)
Properties checked on the full grid b = 0..K, k = 0..d+2 for every G_c and W_c at convergence, D(b, k) = F(b, k) - F(b-1, k+1):
  P0 nonincreasing in b; P1 D nondecreasing in b; P2 D nonincreasing in k; P4 F(b+1,k) - F(b,k) nondecreasing in k;
  Pb convex in b.  Plus: the long-run loss g equals the full no-ACK LP floor (src/k2/noack.py).
Output: results/k2/reserve_general.txt.  Usage (from Paper7): python -I src/k2/reserve_general.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noack  # noqa: E402
from reserve_table import harvest_kernel  # noqa: E402

OUT = []
TOL = 1e-9


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def event_then_calm_kernel(K, lam1, a10, Mc):
    """Reserve x at window end, event still on: harvest lam1 per step, event ends w.p. a10 after each step, then calm."""
    E = np.zeros((K + 1, K + 1))
    for x in range(K + 1):
        dist = np.zeros(K + 1)
        dist[x] = 1.0
        out = np.zeros(K + 1)
        for _ in range(5000):
            nxt = np.zeros(K + 1)
            nxt[:K] += dist[:K] * (1 - lam1)
            nxt[1:] += dist[:K] * lam1
            nxt[K] += dist[K]
            out += a10 * nxt
            dist = (1 - a10) * nxt
            if dist.sum() < 1e-15:
                break
        E[x] = out / out.sum()
    return E @ Mc


def solve(K, d, rho, a10, lam0, lam1, a01, iters=100000, tol=1e-12):
    Mc = harvest_kernel(K, lam0, a01)
    Me = event_then_calm_kernel(K, lam1, a10, Mc)
    km = d + 3
    f = np.array([(1 - rho) ** k for k in range(km + 1)])
    ph = ((1, lam1), (0, 1 - lam1))
    V = np.zeros(K + 1)
    for _ in range(iters):
        Hc, He = Mc @ V, Me @ V
        W = f[None, :] + He[:, None]  # W_{d+1} = T_e, shape (K+1, km+1)
        Gs, Ws = [], []
        for c in range(d, 0, -1):
            G = np.zeros((K + 1, km + 1))
            for y in range(K + 1):
                for hv, p in ph:
                    b2 = min(y + hv, K)
                    G[y] += p * (a10 * (f + Hc[b2]) + (1 - a10) * W[b2])
            Wn = G.copy()
            Wn[1:, :-1] = np.minimum(G[1:, :-1], G[:-1, 1:])  # send: (b-1, k+1)
            Gs.append(G)
            Ws.append(Wn)
            W = Wn
        newV = W[:, 0].copy()
        g = newV[0] - V[0]
        newV -= newV[0]
        if np.max(np.abs(newV - V)) < tol:
            V = newV
            break
        V = newV
    return g, Gs, Ws, km


def props(F, km):
    K = F.shape[0] - 1
    kk = km - 1  # keep k + 1 inside the grid
    D = F[1:, :kk] - F[:-1, 1:kk + 1]  # D[b-1, k] = F(b, k) - F(b-1, k+1), b = 1..K
    v = {}
    v["P0"] = int(np.sum(np.diff(F[:, :kk], axis=0) > TOL))
    v["P1"] = int(np.sum(np.diff(D, axis=0) < -TOL))
    v["P2"] = int(np.sum(np.diff(D, axis=1) > TOL))
    db = np.diff(F[:, :kk], axis=0)
    v["P4"] = int(np.sum(np.diff(db, axis=1) < -TOL))
    v["Pb"] = int(np.sum(np.diff(F[:, :kk], 2, axis=0) < -TOL)) if K >= 2 else 0
    return v


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("K d lam_calm lam_event a01 a10 rho | g (2-D DP) | no-ACK LP floor | gap | property violations over all G_c, W_c")
    tot = {"P0": 0, "P1": 0, "P2": 0, "P4": 0, "Pb": 0}
    maxgap, n = 0.0, 0
    regs = list(itertools.product((2, 4, 6), (3, 6), (0.05, 0.6), (0.05, 0.1, 0.3), (0.05, 0.3), (0.1, 0.5), (0.5, 0.9)))
    for K, d, l0, l1, a01, a10, r1 in regs:
        g, Gs, Ws, km = solve(K, d, r1, a10, l0, l1, a01)
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1}, rho={0: 0.95, 1: r1})
        _, v_no, _, _, _, _ = noack.floors(p)
        v = {"P0": 0, "P1": 0, "P2": 0, "P4": 0, "Pb": 0}
        for F in Gs + Ws:
            for key, val in props(F, km).items():
                v[key] += val
        for key in tot:
            tot[key] += v[key]
        maxgap = max(maxgap, abs(g - v_no))
        n += 1
        if any(v.values()) or abs(g - v_no) > 1e-6:
            say(f"{K} {d} {l0} {l1} {a01} {a10} {r1} | {g:.6f} | {v_no:.6f} | {g - v_no:+.1e} | {v}")
    say(f"\n{n} regimes with harvest during events (lambda_event 0.05-0.3): largest |g - LP floor| = {maxgap:.1e}; "
        f"total property violations {tot}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/reserve_general.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
