"""K2: improving links inside the alarm window (docs/K2_THEORY_SKETCH.md Sec 11.3).

Profiles rho_c, c = 1..d: linear improvement 0.2 -> 0.9; steep (convex) improvement 0.05 + 0.9 ((c-1)/(d-1))^2;
satellite pass 0.9 sin(pi c / (d + 1)) (rises, then falls).
Hazard-adjusted delivery e_c = rho_c (1 - a10)^(c-1): the chance that an attempt at step c is made and succeeds.

For each regime:
  ACK:    LP optimum; 'send at once, never abandon'; structure of the optimum at unacknowledged charged window states:
          S1 send nondecreasing in c (a start time sigma(b)), S2 send nondecreasing in b (sigma nonincreasing in b).
  no-ACK: LP optimum; front-loaded (send at once while charged); 'start at argmax e_c, then send while charged';
          structure: send nondecreasing in b at each (c, q).
  Whether e_c is monotone, and its argmax.
Violations are tested for ties (force the monotone action; a tie if the loss changes by < 1e-6).
Output: results/k2/improving_link.txt.  Usage (from Paper7): python -I src/k2/improving_link.py
"""
import itertools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import varying_rho as V  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def prof(name, d):
    if name == "improve":
        return [None] + [0.2 + 0.7 * (c - 1) / (d - 1) for c in range(1, d + 1)]
    if name == "improve_steep":
        return [None] + [0.05 + 0.9 * ((c - 1) / (d - 1)) ** 2 for c in range(1, d + 1)]
    if name == "pass":
        return [None] + [0.9 * math.sin(math.pi * c / (d + 1)) for c in range(1, d + 1)]
    raise ValueError(name)


def policy_map(states, y, pred):
    occ, snd = {}, {}
    for (i, u), q in y.items():
        occ[i] = occ.get(i, 0) + q
        if u == 1:
            snd[i] = snd.get(i, 0) + q
    return {states[i]: (snd.get(i, 0) / occ[i], occ[i]) for i in occ if occ[i] > 1e-9 and pred(states[i])}


def tie_test(states, idx, T, loss, pon, vopt, force_send):
    v, _ = V.floor(states, idx, T, loss, pon, lambda s_, u: not (s_ in force_send and u == 0))
    return v is not None and abs(v - vopt) < 1e-6


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    agg = {}
    say("profile K d lam_calm lam_event a01 a10 | e_c monotone? argmax | ACK opt, at-once | no-ACK opt, at-once, start-at-argmax | "
        "ACK S1/S2 real violations | no-ACK battery real violations")
    for pname, K, d, l0, l1, a01, a10 in itertools.product(("improve", "improve_steep", "pass"), (2, 4), (4, 6), (0.05, 0.6),
                                                           (0.0, 0.1), (0.05, 0.3), (0.1, 0.3, 0.5)):
        rw = prof(pname, d)
        e = [rw[c] * (1 - a10) ** (c - 1) for c in range(1, d + 1)]
        e_dec = all(e[i + 1] <= e[i] + 1e-12 for i in range(d - 1))
        e_inc = all(e[i + 1] >= e[i] - 1e-12 for i in range(d - 1))
        star = int(np.argmax(e)) + 1
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1})
        pon = a01 * (a10 / (a01 + a10))
        # ACK
        st, idx, T, loss = V.build_ack(p, rw)
        va, ya = V.floor(st, idx, T, loss, pon)
        at_once = lambda s_, u, d=d: (u == 0) if not (s_[0] == 1 and s_[2] <= d) else (u == (1 if (s_[3] == 0 and s_[1] >= 1) else 0))
        va_once = V.eval_det(st, idx, T, loss, pon, at_once)
        pm = policy_map(st, ya, lambda s_, d=d: s_[0] == 1 and s_[2] <= d and s_[3] == 0 and s_[1] >= 1)
        viol1 = {(1, b, c + 1, 0) for (s, b, c, w), (v, o) in pm.items() if (1, b, c + 1, 0) in pm and pm[(1, b, c + 1, 0)][0] < v - 1e-6}
        viol2 = {(1, b + 1, c, 0) for (s, b, c, w), (v, o) in pm.items() if (1, b + 1, c, 0) in pm and pm[(1, b + 1, c, 0)][0] < v - 1e-6}
        real_ack = sum(not tie_test(st, idx, T, loss, pon, va, {x}) for x in viol1 | viol2)
        # no-ACK
        st2, idx2, T2, loss2 = V.build_noack(p, rw)
        vn, yn = V.floor(st2, idx2, T2, loss2, pon)
        once2 = lambda s_, u, d=d: (u == 0) if not (s_[0] == 1 and s_[2] <= d) else (u == (1 if s_[1] >= 1 else 0))
        vn_once = V.eval_det(st2, idx2, T2, loss2, pon, once2)
        start2 = lambda s_, u, d=d, star=star: (u == 0) if not (s_[0] == 1 and s_[2] <= d) else (u == (1 if (s_[1] >= 1 and s_[2] >= star) else 0))
        vn_star = V.eval_det(st2, idx2, T2, loss2, pon, start2)
        pm2 = policy_map(st2, yn, lambda s_, d=d: s_[0] == 1 and s_[2] <= d and s_[1] >= 1)
        viol3 = {(1, b + 1, c, q) for (s, b, c, q), (v, o) in pm2.items() if (1, b + 1, c, q) in pm2 and pm2[(1, b + 1, c, q)][0] < v - 1e-6}
        real_no = sum(not tie_test(st2, idx2, T2, loss2, pon, vn, {x}) for x in viol3)
        key = (pname, "inc" if e_inc and not e_dec else ("dec" if e_dec else "mixed"))
        a = agg.setdefault(key, dict(n=0, ack_once_excess=[], no_once_excess=[], no_star_excess=[], ack_real=0, no_real=0))
        a["n"] += 1
        a["ack_once_excess"].append(va_once - va)
        a["no_once_excess"].append(vn_once - vn)
        a["no_star_excess"].append(vn_star - vn)
        a["ack_real"] += real_ack > 0
        a["no_real"] += real_no > 0
        say(f"{pname} {K} {d} {l0} {l1} {a01} {a10} | {'dec' if e_dec else ('inc' if e_inc else 'mixed')} {star} | {va:.4f}, {va_once:.4f} | "
            f"{vn:.4f}, {vn_once:.4f}, {vn_star:.4f} | {real_ack} | {real_no}")
    say("\nSUMMARY by profile and shape of the hazard-adjusted delivery e_c")
    for (pname, shape), a in sorted(agg.items()):
        f = lambda x: f"max {max(x):.3f}, median {float(np.median(x)):.3f}"
        say(f"  {pname:13s} e_c {shape:5s} ({a['n']} regimes): ACK at-once excess {f(a['ack_once_excess'])}; "
            f"no-ACK at-once excess {f(a['no_once_excess'])}; no-ACK start-at-argmax excess {f(a['no_star_excess'])}; "
            f"regimes with real ACK start-time violations {a['ack_real']}; with real no-ACK battery-threshold violations {a['no_real']}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/improving_link.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
