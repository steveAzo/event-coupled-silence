"""K2 Sec 11.3.1, open lemma: test the candidate lemmas for the inductive step on random log-concave instances.

Notation as in invariant_search.py: a = a^(i), a' = a^(i+1), Delta = Delta_i <= Delta' = Delta_{i+1}, M_{x+1} = max(0, max_{t > x} a'_t),
h_w(x) = s^x (rho_x - Delta) + (1 - rho_x) w, so a_x = h_{M_{x+1}}(x).  Peak m = last argmax of a; m' = last argmax of a'.
  F    fixed-w: for w = A (peak of a') the function x -> h_A(x), x < m', has no valley between nonnegative values;
  P    ordering of peaks: m <= m' whenever a' has a positive peak;
  T    tail: on [m, d], a is nonincreasing while nonnegative and never returns to >= 0 after going negative;
  R2   on the region m' - 1 <= x <= q - 1 (M_{x+1} = a'_{x+1}), a is nonincreasing where nonnegative.
Usage (from Paper7): python -I src/k2/lemma_search.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logconcave_test as LT  # noqa: E402
from invariant_search import qc_plus  # noqa: E402

EPS = 1e-12


def build(rho, s, Delta, b):
    d = len(rho) - 1
    A, M = {}, {b + 1: np.zeros(d + 2)}
    for i in range(b, 0, -1):
        a = np.array([s ** c * (rho[c] - Delta[i]) + (1 - rho[c]) * M[i + 1][c + 1] for c in range(1, d + 1)])
        A[i] = a
        Mn = np.zeros(d + 2)
        for c in range(d, 0, -1):
            Mn[c] = max(Mn[c + 1], a[c - 1], 0.0)
        M[i] = Mn
    return A, M


def last_argmax(a):
    mx = a.max()
    return int(np.flatnonzero(a >= mx - EPS).max()) + 1  # 1-based step


def tail_ok(a, m):
    t = a[m - 1:]
    gone_negative = False
    for k in range(len(t) - 1):
        if t[k] < -EPS:
            gone_negative = True
        if gone_negative and t[k + 1] >= -EPS:
            return False
        if t[k] >= 0 and t[k + 1] > t[k] + EPS:
            return False
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(5)
    v = {"F": 0, "P": 0, "T": 0, "R2": 0}
    n = 0
    ex = {}
    for trial in range(6000):
        d = int(rng.integers(3, 9))
        rho = [None] + LT.random_logconcave(rng, d)
        s = float(rng.uniform(0.3, 1.0))
        b = int(rng.integers(2, 6))
        Delta = [None] + list(np.sort(rng.uniform(0, 0.7, b)))
        A, M = build(rho, s, Delta, b)
        for i in range(1, b):
            a, ap = A[i], A[i + 1]
            n += 1
            m = last_argmax(a)
            if not tail_ok(a, m):
                v["T"] += 1
                ex.setdefault("T", (np.round(rho[1:], 3).tolist(), round(s, 3), i, np.round(a, 4).tolist()))
            if ap.max() > EPS:
                mp = last_argmax(ap)
                Apk = ap.max()
                if m > mp:
                    v["P"] += 1
                    ex.setdefault("P", (np.round(rho[1:], 3).tolist(), round(s, 3), i, m, mp))
                hA = np.array([s ** x * (rho[x] - Delta[i]) + (1 - rho[x]) * Apk for x in range(1, mp)])
                if len(hA) >= 3 and not qc_plus(hA):
                    v["F"] += 1
                q = int(np.flatnonzero(ap >= -EPS).max()) + 1
                seg = [a[x - 1] for x in range(max(mp - 1, 1), q) if a[x - 1] >= 0]
                if any(seg[k + 1] > seg[k] + EPS for k in range(len(seg) - 1)):
                    v["R2"] += 1
    print(f"{n} (i, i+1) pairs from 6000 random log-concave instances; violations: {v}")
    for k, e in ex.items():
        print(f"  first {k} failure: {e}")


if __name__ == "__main__":
    main()
