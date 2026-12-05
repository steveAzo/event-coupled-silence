"""K2: certifiable silence when the delivery probability varies inside the alarm window (docs/K2_THEORY_SKETCH.md Sec 11).

rho_win[c] = delivery probability at window step c (c = 1..d), e.g. a link that degrades as the water rises.
Only the alarm loss matters here (age is not needed for the floors), so the states omit age.

  ACK:    states (s, b, c, w), w = acknowledged; LP min P(L) over all policies vs pi_A (never abandon).
  no-ACK: states (s, b, c, q), q = product of (1 - rho_win) over the alarm sends made so far in this window
          (the node's sufficient statistic); LP min P(L) over all node-implementable policies.
  no-ACK, lambda_event = 0: the front-loaded reserve table of Sec 10.5 with f(i) = prod_{c <= i} (1 - rho_win[c]).
Profiles: constant 0.7; linear degradation 0.9 -> 0.2; steep degradation 0.95 * 0.5^(c-1); improvement 0.2 -> 0.9.
Output: results/k2/varying_rho.txt.  Usage (from Paper7): python -I src/k2/varying_rho.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence_theorem import lp  # noqa: E402
from reserve_table import harvest_kernel  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def profile(name, d):
    if name == "constant":
        return [None] + [0.7] * d
    if name == "degrade":
        return [None] + [0.9 - 0.7 * (c - 1) / (d - 1) for c in range(1, d + 1)]
    if name == "steep":
        return [None] + [0.95 * 0.5 ** (c - 1) for c in range(1, d + 1)]
    if name == "improve":
        return [None] + [0.2 + 0.7 * (c - 1) / (d - 1) for c in range(1, d + 1)]
    raise ValueError(name)


def step_event(s, sw):
    return ((1 - s, sw), (s, 1 - sw))


def build_ack(p, rw):
    K, d = p["K"], p["d"]
    states = [(0, b, 0, 0) for b in range(K + 1)] + [(1, b, c, w) for b in range(K + 1) for c in range(1, d + 1) for w in (0, 1)]
    states += [(1, b, d + 1, 0) for b in range(K + 1)]
    idx = {st: i for i, st in enumerate(states)}
    T, loss = {}, {}
    for (s, b, c, w) in states:
        in_win = s == 1 and c <= d
        for u in ((0, 1) if b >= 1 else (0,)):
            nxt, lc = {}, 0.0
            pdel = rw[c] if in_win else (0.95 if s == 0 else 0.7)
            for dl, pd in (((1, pdel), (0, 1 - pdel)) if u else ((0, 1.0),)):
                w_now = 1 if in_win and (w or dl) else 0
                for hv, ph in ((1, p["lam"][s]), (0, 1 - p["lam"][s])):
                    b2 = min(b - u + hv, K)
                    for s2, ps in step_event(s, p["a01"] if s == 0 else p["a10"]):
                        if s2 == 0:
                            st2 = (0, b2, 0, 0)
                        elif s == 0:
                            st2 = (1, b2, 1, 0)
                        elif c < d:
                            st2 = (1, b2, c + 1, w_now)
                        else:
                            st2 = (1, b2, d + 1, 0)
                        if in_win and (s2 == 0 or c == d) and not w_now:
                            lc += pd * ph * ps
                        j = idx[st2]
                        nxt[j] = nxt.get(j, 0) + pd * ph * ps
            T[(idx[(s, b, c, w)], u)] = list(nxt.items())
            loss[(idx[(s, b, c, w)], u)] = lc
    return states, idx, T, loss


def build_noack(p, rw):
    K, d = p["K"], p["d"]
    qs = {1: {1.0}}
    for c in range(1, d):
        qs[c + 1] = {round(q, 12) for q in qs[c]} | {round(q * (1 - rw[c]), 12) for q in qs[c]}
    states = [(0, b, 0, 1.0) for b in range(K + 1)] + [(1, b, c, q) for b in range(K + 1) for c in range(1, d + 1) for q in sorted(qs[c])]
    states += [(1, b, d + 1, 1.0) for b in range(K + 1)]
    idx = {st: i for i, st in enumerate(states)}
    T, loss = {}, {}
    for (s, b, c, q) in states:
        in_win = s == 1 and c <= d
        for u in ((0, 1) if b >= 1 else (0,)):
            nxt, lc = {}, 0.0
            q2 = round(q * (1 - rw[c]), 12) if (in_win and u) else q
            for hv, ph in ((1, p["lam"][s]), (0, 1 - p["lam"][s])):
                b2 = min(b - u + hv, K)
                for s2, ps in step_event(s, p["a01"] if s == 0 else p["a10"]):
                    if s2 == 0:
                        st2 = (0, b2, 0, 1.0)
                    elif s == 0:
                        st2 = (1, b2, 1, 1.0)
                    elif c < d:
                        st2 = (1, b2, c + 1, q2)
                    else:
                        st2 = (1, b2, d + 1, 1.0)
                    if in_win and (s2 == 0 or c == d):
                        lc += ph * ps * q2
                    j = idx[st2]
                    nxt[j] = nxt.get(j, 0) + ph * ps
            T[(idx[(s, b, c, q)], u)] = list(nxt.items())
            loss[(idx[(s, b, c, q)], u)] = lc
    return states, idx, T, loss


def floor(states, idx, T, loss, pon, allowed=None):
    lf = {k: v / pon for k, v in loss.items()}
    TT = T if allowed is None else {k: v for k, v in T.items() if allowed(states[k[0]], k[1])}
    v, y = lp(states, TT, lambda s_, u: lf[(idx[s_], u)])
    return v, y


def eval_det(states, idx, T, loss, pon, allowed):
    """Exact long-run loss per onset of a deterministic policy (the unique allowed action in each state)."""
    n = len(states)
    P = np.zeros((n, n))
    c = np.zeros(n)
    for i, st in enumerate(states):
        acts = [u for u in (0, 1) if (i, u) in T and allowed(st, u)]
        u = acts[0]
        for j, pr in T[(i, u)]:
            P[i, j] += pr
        c[i] = loss[(i, u)]
    A = P.T - np.eye(n)
    A[-1, :] = 1.0
    rhs = np.zeros(n)
    rhs[-1] = 1.0
    pi = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return float(pi @ c) / pon


def table_value(K, d, rw, a10, lam0, a01):
    """Front-loaded reserve table with f(i) = prod (1 - rho_c), lambda_event = 0 (Sec 10.5 recursion)."""
    Mc = harvest_kernel(K, lam0, a01)
    f = np.cumprod([1.0] + [1 - rw[c] for c in range(1, d + 1)])
    tmax = 400
    pT = np.array([a10 * (1 - a10) ** (t - 1) for t in range(1, tmax + 1)])
    pT[-1] += 1 - pT.sum()
    V = np.zeros(K + 1)
    for _ in range(100000):
        H = Mc @ V
        newV = np.zeros(K + 1)
        for m in range(K + 1):
            psi = np.array([f[j] + H[m - j] for j in range(0, min(m, d) + 1)])
            pref = np.minimum.accumulate(psi)
            n_t = np.minimum(np.arange(1, tmax + 1), min(m, d))
            newV[m] = float(pT @ pref[n_t])
        g = newV[0] - V[0]
        newV -= newV[0]
        if np.max(np.abs(newV - V)) < 1e-12:
            break
        V = newV
    convex_f = bool(np.all(np.diff(f, 2) >= -1e-12))
    return g, convex_f


def ack_structure(states, y, d):
    """Optimal ACK policy at unacknowledged, charged window states: send probability by (b, c)."""
    occ, snd = {}, {}
    for (i, u), q in y.items():
        occ[i] = occ.get(i, 0) + q
        if u == 1:
            snd[i] = snd.get(i, 0) + q
    pol = {states[i]: snd.get(i, 0) / occ[i] for i in occ if occ[i] > 1e-9}
    return {(b, c): v for (s, b, c, w), v in pol.items() if s == 1 and c <= d and w == 0 and b >= 1}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    summary = {}
    say("profile K d lam_calm lam_event a01 a10 | ACK: LP min, never-abandon, gap | no-ACK: LP min | no-ACK table (lam_event=0): value, gap, f convex")
    examples = []
    for prof, K, d, l0, l1, a01, a10 in itertools.product(("constant", "degrade", "steep", "improve"), (2, 4), (4, 6),
                                                          (0.05, 0.3, 0.6), (0.0, 0.1), (0.05, 0.3), (0.1, 0.5)):
        rw = profile(prof, d)
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1})
        pon = a01 * (a10 / (a01 + a10))
        st, idx, T, loss = build_ack(p, rw)
        v_ack, y_ack = floor(st, idx, T, loss, pon)
        never = lambda s_, u, d=d: (u == 0) if not (s_[0] == 1 and s_[2] <= d) else (u == (1 if (s_[3] == 0 and s_[1] >= 1) else 0))
        v_never = eval_det(st, idx, T, loss, pon, never)
        st2, idx2, T2, loss2 = build_noack(p, rw)
        v_no, _ = floor(st2, idx2, T2, loss2, pon)
        tab = ""
        if l1 == 0.0:
            g, cf = table_value(K, d, rw, a10, l0, a01)
            tab = f"{g:.5f}, {g - v_no:+.1e}, {cf}"
            summary.setdefault((prof, "table_gap"), []).append(abs(g - v_no))
        summary.setdefault((prof, "ack_gap"), []).append(v_never - v_ack)
        if v_never - v_ack > 1e-4 and len(examples) < 4 and prof != "improve":
            examples.append((prof, K, d, l0, l1, a01, a10, ack_structure(st, y_ack, d), v_ack, v_never))
        say(f"{prof} {K} {d} {l0} {l1} {a01} {a10} | {v_ack:.4f}, {v_never:.4f}, {v_never - v_ack:+.1e} | {v_no:.4f} | {tab}")
    say("\nSUMMARY by profile")
    for prof in ("constant", "degrade", "steep", "improve"):
        ag = np.array(summary[(prof, "ack_gap")])
        tg = np.array(summary[(prof, "table_gap")])
        say(f"  {prof:8s}: ACK never-abandon excess over optimum: max {ag.max():.4f}, regimes > 1e-4: {int((ag > 1e-4).sum())}/{len(ag)} | "
            f"no-ACK front-loaded table vs LP (lambda_event = 0): max gap {tg.max():.1e}, regimes > 1e-6: {int((tg > 1e-6).sum())}/{len(tg)}")
    say("\nACK optimum where abandoning helps (send probability at unacknowledged window states, by battery b and step c):")
    for prof, K, d, l0, l1, a01, a10, pol, va, vn in examples:
        say(f"  {prof} K={K} d={d} lam_calm={l0} lam_event={l1} onset={a01} end={a10}: optimum {va:.4f} vs never-abandon {vn:.4f}")
        for b in range(1, K + 1):
            say("     b=%d: " % b + " ".join(f"c{c}:{pol[(b, c)]:.2f}" for c in range(1, d + 1) if (b, c) in pol))
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/varying_rho.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
