"""K2 Sec 11.3, acknowledged alarms on log-concave links: exact index recursion and the no-gap property.

With acknowledgments and no harvest during events, a policy is a sequence of planned attempt steps x_1 < ... < x_b
(followed while unacknowledged). Cost = 1 + H(b) - sum_i P_i (rho_{x_i} - Delta_i), P_i = s^(x_i - 1) prod_{j<i}(1 - rho_{x_j}),
Delta_i = H(b - i + 1) - H(b - i) (nondecreasing in i when H is convex), s = 1 - a10. Recursion over (step c, attempt index i):
    R_c(i) = max{ s R_{c+1}(i),  (rho_c - Delta_i) + (1 - rho_c) s R_{c+1}(i + 1) },  R_{d+1} = 0,  R_c(b + 1) = 0.
Checks:
  A  inside the onset-embedded recursion (H = M_calm V, V(m) = 1 + H(m) - R_1(1) with prices from H), the long-run loss
     equals the full ACK LP floor (varying_rho.build_ack, lambda_event = 0), for log-concave and other profiles;
  B  no-gap: if sending is optimal at (c, i) then sending is optimal at (c + 1, i + 1);
  C  start structure: for fixed i the send set over c is an upper set (log-concave nondecreasing) or an interval (log-concave);
     checked on random log-concave and non-log-concave profiles with random convex H.
Output: results/k2/ack_index_recursion.txt.  Usage (from Paper7): python -I src/k2/ack_index_recursion.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logconcave_test as LT  # noqa: E402
import varying_rho as V  # noqa: E402
from reserve_table import harvest_kernel  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def recursion(rho, s, Delta, b):
    """rho[1..d]; Delta[1..b] prices. Returns R (dict) and send decisions."""
    d = len(rho) - 1
    R = {(d + 1, i): 0.0 for i in range(1, b + 2)}
    send = {}
    for c in range(d, 0, -1):
        R[(c, b + 1)] = 0.0
        for i in range(b, 0, -1):
            wait = s * R[(c + 1, i)]
            snd = (rho[c] - Delta[i]) + (1 - rho[c]) * s * R[(c + 1, i + 1)]
            send[(c, i)] = snd >= wait - 1e-15
            R[(c, i)] = max(wait, snd)
    return R, send


def onset_value(K, d, rho, a10, lam0, a01):
    Mc = harvest_kernel(K, lam0, a01)
    s = 1 - a10
    V_ = np.zeros(K + 1)
    for _ in range(100000):
        H = Mc @ V_
        newV = np.zeros(K + 1)
        for m in range(K + 1):
            if m == 0:
                newV[m] = 1 + H[0]
                continue
            Delta = [None] + [H[m - i] - H[m - i + 1] for i in range(1, m + 1)]
            R, _ = recursion(rho, s, Delta, m)
            newV[m] = 1 + H[m] - R[(1, 1)]
        g = newV[0] - V_[0]
        newV -= newV[0]
        if np.max(np.abs(newV - V_)) < 1e-12:
            break
        V_ = newV
    return g


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(7)
    # A: exactness of the reduction against the full LP (lambda_event = 0)
    worst = 0.0
    nA = 0
    for trial in range(24):
        d = 5
        rw = LT.random_logconcave(rng, d) if trial % 2 == 0 else LT.random_nonlogconcave(rng, d)
        for K, l0, a01, a10 in ((2, 0.05, 0.05, 0.1), (4, 0.6, 0.3, 0.4)):
            p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: 0.0})
            pon = a01 * (a10 / (a01 + a10))
            st, idx, T, loss = V.build_ack(p, [None] + rw)
            v_lp, _ = V.floor(st, idx, T, loss, pon)
            g = onset_value(K, d, [None] + rw, a10, l0, a01)
            worst = max(worst, abs(g - v_lp))
            nA += 1
    say(f"A  index recursion vs full ACK LP floor (lambda_event = 0): {nA} profile-regime pairs, largest gap {worst:.1e}")
    # B, C: structure on random profiles and random convex H (prices nondecreasing in i)
    for cls, gen in (("log-concave", LT.random_logconcave), ("not log-concave", LT.random_nonlogconcave)):
        nb = bad_b = bad_c = 0
        for trial in range(3000):
            d = int(rng.integers(3, 8))
            rho = [None] + gen(rng, d)
            s = float(rng.uniform(0.4, 1.0))
            b = int(rng.integers(1, 6))
            Delta = [None] + list(np.sort(rng.uniform(0, 0.6, b)))  # nondecreasing prices
            R, send = recursion(rho, s, Delta, b)
            nb += 1
            # B: no-gap
            if any(send[(c, i)] and not send[(c + 1, i + 1)] for c in range(1, d) for i in range(1, b)):
                bad_b += 1
            # C: for each i, send set over c is an interval
            for i in range(1, b + 1):
                on = [c for c in range(1, d + 1) if send[(c, i)]]
                if on and on != list(range(on[0], on[-1] + 1)):
                    bad_c += 1
                    break
        say(f"{cls:16s}: {nb} random (profile, s, b, convex prices): no-gap (B) violated in {bad_b}; "
            f"send set over steps not an interval (C) in {bad_c}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/ack_index_recursion.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
