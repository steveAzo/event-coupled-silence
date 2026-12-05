"""K2: certifiable-silence theorem with acknowledged alarms (docs/K2_THEORY_SKETCH.md Sec 9).

Correction of silence_theorem.py: there the node kept sending through the whole alarm window even after delivery,
wasting energy that later onsets need, so "greedy in the window" could not be the right converse. Here alarms are
acknowledged (confirmed uplink): the node knows whether the alarm got through. State (s, b, a, c, w): w = 1 once the
alarm of the current window has been delivered. The per-onset loss L is a linear cost on the occupation measure, so
  (i)  min P(L) over ALL stationary policies (window actions free) is an LP;
  (ii) the candidate optimum "silent outside windows, send in the window until acknowledged" is evaluated exactly;
  (iii) the trade-off  min average age  s.t.  P(L) <= beta0 - eta  is an LP.
Output appended to results/k2/silence_theorem_ack.txt.  Usage (from Paper7): python -I src/k2/silence_theorem_ack.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence_theorem import lp  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def build(p):
    K, A, d = p["K"], p["A"], p["d"]
    states = []
    for s in (0, 1):
        for b in range(K + 1):
            for a in range(1, A + 1):
                if s == 0:
                    states.append((0, b, a, 0, 0))
                else:
                    for c in range(1, d + 2):
                        for w in ((0, 1) if c <= d else (0,)):
                            states.append((1, b, a, c, w))
    idx = {st: i for i, st in enumerate(states)}
    T, loss = {}, {}
    for (s, b, a, c, w) in states:
        in_win = s == 1 and c <= d
        for u in ((0, 1) if b >= 1 else (0,)):
            nxt, lc = {}, 0.0
            for dl, pd in (((1, p["rho"][s]), (0, 1 - p["rho"][s])) if u else ((0, 1.0),)):
                a2 = 1 if dl else min(a + 1, A)
                w_now = 1 if (in_win and (w == 1 or dl)) else 0
                for hv, ph in ((1, p["lam"][s]), (0, 1 - p["lam"][s])):
                    b2 = min(b - u + hv, K)
                    sw = p["a01"] if s == 0 else p["a10"]
                    for s2, ps in ((1 - s, sw), (s, 1 - sw)):
                        if s2 == 0:
                            c2, w2 = 0, 0
                        elif s == 0:
                            c2, w2 = 1, 0
                        else:
                            c2 = min(c + 1, d + 1)
                            w2 = w_now if c2 <= d else 0
                        closes = in_win and (s2 == 0 or c2 == d + 1)
                        if closes and w_now == 0:
                            lc += pd * ph * ps
                        k = idx[(s2, b2, a2, c2, w2)]
                        nxt[k] = nxt.get(k, 0) + pd * ph * ps
            T[(idx[(s, b, a, c, w)], u)] = list(nxt.items())
            loss[(idx[(s, b, a, c, w)], u)] = lc
    return states, idx, T, loss


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("C2' converse with acknowledged alarms: min P(L) over all policies versus 'silent outside, send until acknowledged'")
    say("K d rho_event | LP min P(L), all policies | candidate policy P(L) | gap | eta + floor | age-optimal P(L) | "
        "understatement factor at age optimum")
    base = dict(A=40, a01=0.02, a10=0.10, lam={0: 0.6, 1: 0.1}, eta=0.05)
    for K, d, r1 in ((4, 3, 0.7), (8, 6, 0.7), (8, 6, 0.9), (8, 10, 0.9), (2, 6, 0.7)):
        p = dict(base, K=K, d=d, rho={0: 0.95, 1: r1})
        st, idx, T, loss = build(p)
        pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))
        lossf = {k: v / pon for k, v in loss.items()}
        # all policies
        keys = sorted(T)
        cost_loss = lambda s_, u, st=st, idx=idx, lossf=lossf: lossf[(idx[s_], u)]
        vmin, _ = lp(st, T, cost_loss)
        # candidate: outside windows never send; in a window send iff not yet acknowledged
        def allowed(i, u, st=st, d=d):
            s, b, a, c, w = st[i]
            in_win = s == 1 and c <= d
            if not in_win:
                return u == 0
            return u == (1 if (w == 0 and b >= 1) else 0)
        Tc = {k: v for k, v in T.items() if allowed(*k)}
        vcand, _ = lp(st, Tc, cost_loss)
        vage, y = lp(st, T, lambda s_, u: s_[2])
        pl_age = sum(lossf[k] * v for k, v in y.items())
        e = p["eta"]
        say(f"{K} {d} {r1} | {vmin:.5f} | {vcand:.5f} | {vcand - vmin:.1e} | {e + vmin:.5f} | {pl_age:.5f} | {(pl_age + e) / pl_age:.1f}")
    # trade-off curve for the base regime
    p = dict(base, K=4, d=3, rho={0: 0.95, 1: 0.7})
    st, idx, T, loss = build(p)
    pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))
    lossf = {k: v / pon for k, v in loss.items()}
    cl = lambda s_, u: lossf[(idx[s_], u)]
    vmin, _ = lp(st, T, cl)
    vage, y = lp(st, T, lambda s_, u: s_[2])
    pl_age = sum(lossf[k] * v for k, v in y.items())
    say("\nC4' trade-off, K=4 d=3 rho_event=0.7: beta0 | min age | P(L) at the optimum")
    prev = None
    mono = True
    for beta0 in np.linspace(0.05 + vmin, 0.05 + pl_age, 8):
        v, yy = lp(st, T, lambda s_, u: s_[2], A_ub=[cl], b_ub=[beta0 - 0.05 + 1e-9])
        if v is None:
            say(f"  {beta0:.4f} | infeasible")
            continue
        if prev is not None and v > prev + 1e-7:
            mono = False
        prev = v
        say(f"  {beta0:.4f} | {v:.4f} | {sum(lossf[k] * q for k, q in yy.items()):.4f}")
    say(f"  nonincreasing: {mono}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/silence_theorem_ack.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
