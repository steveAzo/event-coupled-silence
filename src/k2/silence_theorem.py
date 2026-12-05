"""K2: numerical checks of the certifiable-silence theorem (docs/K2_THEORY_SKETCH.md Sec 9).

Model: exogenous calm/event chain S; battery 0..K; harvest prob lam[S]; delivery prob rho[S]; age A (capped);
event-step counter c (0 calm, 1..d alarm window, d+1 later in the event). Alarm window = first d steps of an event.
L = no delivery during the alarm window (or before the event ends, if it ends earlier).

Checks:
  C1  greedy sending is optimal inside the window: min over all window policies of P(L | battery b) equals the
      greedy value phi_d(b) (dynamic programming over all policies), and phi_d is nonincreasing in b.
  C2  battery dominance / converse: among all policies, P(L) is minimised by the policy that is silent outside alarm
      windows and greedy inside (LP minimising P(L) over all policies with free actions outside the window).
  C3  worst-case hazard is additive: Monte Carlo with an omniscient hazard that silences the node at onset, with
      probability eta, on exactly those onsets where the alarm would have succeeded; compare with eta + P(L).
  C4  exact trade-off: LP  min average age  s.t.  P(L) <= beta0 - eta, over a grid of beta0; feasibility starts at
      the C2 floor; value convex and nonincreasing.
  C5  paradox: odds understatement factor (P(L)+eta)/P(L) of a known-mechanism receiver along the trade-off curve.
Output: results/k2/silence_theorem.txt.  Usage (from Paper7): python -I src/k2/silence_theorem.py
"""
import os
import sys

import numpy as np
from scipy.optimize import linprog

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


P = dict(K=4, A=60, d=3, a01=0.02, a10=0.10, lam={0: 0.6, 1: 0.1}, rho={0: 0.95, 1: 0.7}, eta=0.05)


def phi_tables(K, d, lam1, rho1, a10):
    """phi_g[b][k]: P(all fail | battery b, k window steps left, greedy); phi_m: min over all policies."""
    g = np.ones((K + 1, d + 1))
    m = np.ones((K + 1, d + 1))
    for k in range(1, d + 1):
        for b in range(K + 1):
            def cont(tab, b2):  # after harvest and possible event end
                return sum(ph * ((1 - a10) * tab[min(b2 + hv, K)][k - 1] + a10 * 1.0)
                           for hv, ph in ((1, lam1), (0, 1 - lam1)))
            wait = cont(m, b)
            send = (1 - rho1) * cont(m, b - 1) if b >= 1 else np.inf
            m[b][k] = min(wait, send)
            g[b][k] = (1 - rho1) * cont(g, b - 1) if b >= 1 else cont(g, b)
    return g, m


def build(p, window_greedy=True):
    K, A, d = p["K"], p["A"], p["d"]
    states = [(s, b, a, c) for s in (0, 1) for b in range(K + 1) for a in range(1, A + 1)
              for c in ((0,) if s == 0 else range(1, d + 2))]
    idx = {st: i for i, st in enumerate(states)}
    T = {}
    for (s, b, a, c) in states:
        in_win = s == 1 and 1 <= c <= d
        acts = (0, 1) if b >= 1 else (0,)
        if in_win and window_greedy:
            acts = (1,) if b >= 1 else (0,)
        for u in acts:
            nxt = {}
            for dl, pd in (((1, p["rho"][s]), (0, 1 - p["rho"][s])) if u else ((0, 1.0),)):
                a2 = 1 if dl else min(a + 1, A)
                for hv, ph in ((1, p["lam"][s]), (0, 1 - p["lam"][s])):
                    b2 = min(b - u + hv, K)
                    sw = p["a01"] if s == 0 else p["a10"]
                    for s2, ps in ((1 - s, sw), (s, 1 - sw)):
                        c2 = 0 if s2 == 0 else (1 if s == 0 else min(c + 1, d + 1))
                        k = idx[(s2, b2, a2, c2)]
                        nxt[k] = nxt.get(k, 0) + pd * ph * ps
            T[(idx[(s, b, a, c)], u)] = list(nxt.items())
    return states, idx, T


def lp(states, T, cost, A_ub=None, b_ub=None):
    keys = sorted(T)
    col = {k: i for i, k in enumerate(keys)}
    n, m = len(states), len(keys)
    Aeq = np.zeros((n + 1, m))
    for (i, u), j in col.items():
        Aeq[i, j] += 1
        for k, pr in T[(i, u)]:
            Aeq[k, j] -= pr
    Aeq[n] = 1
    beq = np.zeros(n + 1)
    beq[n] = 1
    c = np.array([cost(states[i], u) for i, u in keys], float)
    if A_ub is not None:
        A_ub = np.array([[f(states[i], u) for i, u in keys] for f in A_ub])
    r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=Aeq, b_eq=beq, bounds=(0, None), method="highs")
    if r.status != 0:
        return None, None
    return r.fun, {k: r.x[j] for k, j in col.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = P
    K, d, eta = p["K"], p["d"], p["eta"]
    pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))  # P(onset step) = P(S=0) * a01
    say(f"parameters {p}")
    g, m = phi_tables(K, d, p["lam"][1], p["rho"][1], p["a10"])
    phi = g[:, d]
    say(f"C1 greedy window loss phi_d(b), b=0..K: {np.round(phi, 4).tolist()}")
    say(f"   min over all window policies:      {np.round(m[:, d], 4).tolist()}; max abs gap {np.abs(g - m).max():.2e}; "
        f"phi nonincreasing: {bool(np.all(np.diff(phi) <= 1e-12))}")

    onset_loss = lambda st, u: phi[st[1]] / pon if (st[0] == 1 and st[3] == 1) else 0.0

    # C2: minimise P(L) over all policies (window greedy is optimal by C1; outside the window actions are free)
    st, idx, T = build(p, window_greedy=True)
    vmin, ymin = lp(st, T, onset_loss)
    # the silent-outside-window policy: forbid sends outside windows
    Tsil = {k: v for k, v in T.items() if not (k[1] == 1 and not (st[k[0]][0] == 1 and 1 <= st[k[0]][3] <= d))}
    vsil, _ = lp(st, Tsil, onset_loss)
    say(f"C2 min P(L) over all policies (LP) = {vmin:.5f}; silent-outside-window policy P(L) = {vsil:.5f}; "
        f"converse floor beta_min = eta + that = {eta + vsil:.5f}")

    # C4: trade-off curve
    age = lambda s_, u: s_[2]
    vfree, yfree = lp(st, T, age)
    pl_free = sum(onset_loss(st[i], u) * y for (i, u), y in yfree.items())
    say(f"C4 unconstrained min age = {vfree:.4f} with P(L) = {pl_free:.4f} (beta = {eta + pl_free:.4f})")
    say("   beta0 | min age | P(L) | odds understatement (P(L)+eta)/P(L) of a known-mechanism receiver")
    vals = []
    for beta0 in sorted({round(x, 4) for x in np.linspace(eta + vsil - 0.002, eta + pl_free, 9)} | {eta + vsil + 1e-4}):
        v, y = lp(st, T, age, A_ub=[onset_loss], b_ub=[beta0 - eta])
        if v is None:
            say(f"   {beta0:.4f} | infeasible")
            continue
        pl = sum(onset_loss(st[i], u) * yy for (i, u), yy in y.items())
        vals.append((beta0, v))
        say(f"   {beta0:.4f} | {v:.4f} | {pl:.4f} | {(pl + eta) / pl:.2f}")
    vb = np.array([v for _, v in vals])
    say(f"   nonincreasing in beta0: {bool(np.all(np.diff(vb) <= 1e-7))}")

    # C3: Monte Carlo of the chain under the unconstrained age-optimal policy, with an omniscient hazard
    rng = np.random.default_rng(7)
    pol = {}
    for (i, u), yv in yfree.items():
        pol.setdefault(i, {})[u] = yv
    n_on = lost_nohaz = lost_haz = 0
    s, b, a, c = 0, K, 1, 0
    win_ok = None
    killed = False
    for t in range(3_000_000):
        i = idx[(s, b, a, c)]
        acts = pol.get(i, {0: 1.0})
        tot = sum(acts.values())
        u = 1 if (1 in acts and tot > 0 and rng.random() < acts[1] / tot) else 0
        if s == 1 and 1 <= c <= d and b >= 1:
            u = 1
        dl = u == 1 and rng.random() < p["rho"][s]
        if s == 1 and 1 <= c <= d and dl:
            win_ok = True
        hv = rng.random() < p["lam"][s]
        b2 = min(b - u + hv, K)
        a2 = 1 if dl else min(a + 1, p["A"])
        sw = p["a01"] if s == 0 else p["a10"]
        s2 = 1 - s if rng.random() < sw else s
        c2 = 0 if s2 == 0 else (1 if s == 0 else min(c + 1, d + 1))
        # window closes when leaving the window or the event
        if s == 1 and 1 <= c <= d and (s2 == 0 or c2 == d + 1):
            n_on += 1
            ok = bool(win_ok)
            lost_nohaz += not ok
            # omniscient hazard: silence the node at onset on a set of probability eta chosen among successful onsets
            kill = ok and rng.random() < min(1.0, eta / max(1e-9, 1 - pl_free))
            lost_haz += (not ok) or kill
            win_ok = None
        s, b, a, c = s2, b2, a2, c2
    say(f"C3 Monte Carlo (3,000,000 steps, {n_on} onsets): P(L) no hazard = {lost_nohaz / n_on:.4f} (LP {pl_free:.4f}); "
        f"with omniscient hazard = {lost_haz / n_on:.4f}; predicted eta + P(L) = {eta + pl_free:.4f}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/silence_theorem.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
