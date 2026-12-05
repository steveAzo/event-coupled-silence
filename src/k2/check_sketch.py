"""K2: numerical checks of the propositions in docs/K2_THEORY_SKETCH.md.

Part A  bounds on P(event | blackout) under the bounded-selection class G(Gamma) and its monotone subclass M(Gamma):
        checks P1 (monotone coupling: MAR is a lower bound) and P2 (sharp bounds, attained by step selections).
Part B  Gaussian random-walk blackout: decision rule P3 (no alert / alert / abstain), Monte Carlo check of the
        conditional miss guarantee under the worst selection in the class, abstention duration as a function of Gamma,
        and the mechanism-free certified horizon P4 under bounded increments.
Part C  node model P5: event chain S, harvest and delivery depend on S; dark = empty battery. Exact stationary
        analysis of greedy and reserve policies, and the constrained MDP (min average age s.t. P(dark | event) <= g)
        solved as a linear program over occupation measures.
Output: results/k2/check_sketch.txt
Usage (from Paper7): python -I src/k2/check_sketch.py
"""
import math
import os
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.stats import norm

rng = np.random.default_rng(20261126)
LINES = []


def say(s=""):
    LINES.append(s)
    print(s, flush=True)


def odds(p):
    return p / (1 - p)


def from_odds(o):
    return o / (1 + o)


# ---------------- Part A ----------------
def part_a():
    say("PART A: bounds on P(E | dark)")
    x = np.linspace(-6, 10, 4001)
    c = 2.0
    worst = {"P1 violations": 0, "P2 violations": 0, "max gap to sharp upper": 0.0}
    for trial in range(2000):
        m, s = rng.uniform(-2, 3), rng.uniform(0.5, 2.5)
        f = norm.pdf(x, m, s)
        f /= f.sum()
        ev = x >= c
        q = f[ev].sum()
        if q < 1e-6 or q > 1 - 1e-6:
            continue
        G = rng.uniform(1, 10)
        up, lo = from_odds(G * odds(q)), from_odds(odds(q) / G)
        # monotone selection with ratio <= G: s(x) = 1 + (G-1) * increasing function in [0,1]
        inc = np.sort(rng.uniform(0, 1, x.size))
        sm = 1 + (G - 1) * inc
        pm = (f * sm)[ev].sum() / (f * sm).sum()
        if pm < q - 1e-12 or pm > up + 1e-12:
            worst["P1 violations"] += 1
        # arbitrary selection with values in [1, G]
        sa = 1 + (G - 1) * rng.uniform(0, 1, x.size)
        pa = (f * sa)[ev].sum() / (f * sa).sum()
        if pa < lo - 1e-12 or pa > up + 1e-12:
            worst["P2 violations"] += 1
        # sharpness: step selection at c attains the upper bound
        st = np.where(ev, G, 1.0)
        ps = (f * st)[ev].sum() / (f * st).sum()
        worst["max gap to sharp upper"] = max(worst["max gap to sharp upper"], abs(ps - up))
    say(f"  2000 random forecasts and selections: {worst}")
    say("  (P1: monotone selection gives q <= P(E|dark) <= upper; P2: any selection in G(Gamma) stays in [lower, upper];"
        " step selection attains the upper bound exactly)")
    say()


# ---------------- Part B ----------------
def rule_band(x0, c, mu, sig, G, alpha, beta, hmax=400):
    """Return per-lag decisions for a Gaussian random walk forecast under the monotone class M(G)."""
    out = []
    for h in range(1, hmax + 1):
        q = norm.sf((c - x0 - mu * h) / (sig * math.sqrt(h)))
        up = from_odds(G * odds(min(max(q, 1e-15), 1 - 1e-15)))
        lo = q
        out.append("no alert" if up <= alpha else ("alert" if lo >= beta else "abstain"))
    return out


def part_b():
    say("PART B: Gaussian random walk blackout, decision rule")
    c, x0, mu, sig, alpha, beta = 0.0, -1.0, 0.02, 0.10, 0.05, 0.5
    say(f"  stage threshold c={c}, last value x0={x0}, drift mu={mu}/step, sd sigma={sig}/step, alpha={alpha}, beta={beta}")
    say("  Gamma | first abstain lag | first alert lag | abstain steps | certified no-alert steps")
    for G in (1, 2, 3, 5, 10, 30):
        d = rule_band(x0, c, mu, sig, G, alpha, beta)
        fa = next((i + 1 for i, v in enumerate(d) if v == "abstain"), None)
        fl = next((i + 1 for i, v in enumerate(d) if v == "alert"), None)
        say(f"  {G:5} | {fa} | {fl} | {d.count('abstain')} | {d.index('abstain') if 'abstain' in d else len(d)}")
    # Monte Carlo: conditional miss among no-alert decisions under worst-case monotone selection (step at c, ratio G)
    say("  Monte Carlo check of the guarantee (200,000 paths, worst-case step selection):")
    n, hmax = 200_000, 200
    inc = mu + sig * rng.standard_normal((n, hmax))
    X = x0 + np.cumsum(inc, axis=1)
    for G in (1, 3, 10):
        d = rule_band(x0, c, mu, sig, G, alpha, beta, hmax)
        worst_rate = 0.0
        for h in range(hmax):
            if d[h] != "no alert":
                continue
            e = X[:, h] >= c
            w = np.where(e, G, 1.0)
            pe = (w * e).sum() / w.sum()
            worst_rate = max(worst_rate, pe)
        say(f"    Gamma={G}: largest P(E | dark) over all no-alert lags = {worst_rate:.4f} (target <= {alpha})")
    # P4: certified horizon with bounded increments (truncated at mu + 3 sigma)
    Lup = mu + 3 * sig
    hstar = math.ceil((c - x0) / Lup) - 1
    Xt = x0 + np.cumsum(np.clip(inc, None, Lup), axis=1)
    viol = int((Xt[:, :hstar] >= c).any())
    say(f"  P4: with increments bounded by L_up={Lup:.2f}, certified horizon h*={hstar} steps regardless of the blackout mechanism;"
        f" paths crossing c within h*: {viol}")
    say()


# ---------------- Part C ----------------
def build(K, A, lam, rho, a01, a10):
    states = [(s, b, a) for s in (0, 1) for b in range(K + 1) for a in range(1, A + 1)]
    idx = {st: i for i, st in enumerate(states)}
    P = {}  # (state, u) -> list of (next state, prob)
    for (s, b, a) in states:
        for u in ((0, 1) if b >= 1 else (0,)):
            nxt = {}
            for deliver, pd in (((1, rho[s]), (0, 1 - rho[s])) if u else ((0, 1.0),)):
                a2 = 1 if deliver else min(a + 1, A)
                for hv, ph in ((1, lam[s]), (0, 1 - lam[s])):
                    b2 = min(b - u + hv, K)
                    for s2, ps in ((1 - s, a01 if s == 0 else a10), (s, 1 - (a01 if s == 0 else a10))):
                        key = idx[(s2, b2, a2)]
                        nxt[key] = nxt.get(key, 0) + pd * ph * ps
            P[(idx[(s, b, a)], u)] = list(nxt.items())
    return states, idx, P


def evaluate(states, idx, P, policy):
    n = len(states)
    T = np.zeros((n, n))
    for i, st in enumerate(states):
        u = policy(*st)
        if (i, u) not in P:
            u = 0
        for j, p in P[(i, u)]:
            T[i, j] += p
    w, v = np.linalg.eig(T.T)
    pi = np.real(v[:, np.argmin(np.abs(w - 1))])
    return pi / pi.sum()


def summarize(states, pi):
    s = np.array([st[0] for st in states])
    b = np.array([st[1] for st in states])
    a = np.array([st[2] for st in states])
    p1 = pi[s == 1].sum()
    d1 = pi[(s == 1) & (b == 0)].sum() / p1
    d0 = pi[(s == 0) & (b == 0)].sum() / (1 - p1)
    return {"avg age": (pi * a).sum(), "age | event": (pi * a)[s == 1].sum() / p1, "P(dark|event)": d1,
            "P(dark|calm)": d0, "Gamma_E": d1 / d0 if d0 > 0 else float("inf"),
            "P(event|dark)": pi[(s == 1) & (b == 0)].sum() / max(pi[b == 0].sum(), 1e-300)}


def cmdp(states, idx, P, gamma, p_event):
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
    A_ub, b_ub = None, None
    if gamma is not None:
        A_ub = np.zeros((1, m))
        for (i, u), j in col.items():
            s, b, a = states[i]
            if s == 1 and b == 0:
                A_ub[0, j] = 1.0
        b_ub = np.array([gamma * p_event])
    r = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=Aeq, b_eq=beq, bounds=(0, None), method="highs")
    if r.status != 0:
        return None, None
    y = r.x
    pi = np.zeros(n)
    rand_states = set()
    for (i, u), j in col.items():
        pi[i] += y[j]
    for i in range(n):
        acts = [y[col[(i, u)]] for u in (0, 1) if (i, u) in col]
        if len(acts) == 2 and pi[i] > 1e-9 and min(acts) / pi[i] > 1e-6:
            rand_states.add(i)
    return pi, len(rand_states)


def part_c():
    say("PART C: node model, harvest and delivery coupled to the event")
    K, A = 8, 60
    a01, a10 = 0.02, 0.10           # calm->event, event->calm (mean event 10 steps; P(event)=1/6)
    lam = {0: 0.60, 1: 0.10}        # harvest probability per step, calm vs event
    rho = {0: 0.95, 1: 0.70}        # delivery probability, calm vs event
    p_event = a01 / (a01 + a10)
    say(f"  K={K}, age cap {A}, P(calm->event)={a01}, P(event->calm)={a10}, harvest {lam}, delivery {rho}")
    states, idx, P = build(K, A, lam, rho, a01, a10)
    pols = {"greedy (send whenever battery >= 1)": lambda s, b, a: int(b >= 1)}
    for k in (2, 4, 6):
        pols[f"reserve {k} (calm: send only if battery > {k}; event: greedy)"] = (lambda k: lambda s, b, a: int(b > k) if s == 0 else int(b >= 1))(k)
    for name, pol in pols.items():
        r = summarize(states, evaluate(states, idx, P, pol))
        say(f"  {name}: " + ", ".join(f"{k} {v:.3f}" for k, v in r.items()))
    say("  Constrained MDP: minimise average age subject to P(dark | event) <= g (linear in the occupation measure):")
    for g in (None, 0.30, 0.20, 0.10, 0.05, 0.02):
        pi, nr = cmdp(states, idx, P, g, p_event)
        if pi is None:
            say(f"    g={g}: infeasible")
            continue
        r = summarize(states, pi)
        say(f"    g={g}: " + ", ".join(f"{k} {v:.3f}" for k, v in r.items()) + f", randomised states {nr}")
    say()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    part_a()
    part_b()
    part_c()
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/check_sketch.txt", "w", encoding="utf-8").write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
