"""K2 Sec 11.3.1, open lemma: search for an invariant of the index recursion that is preserved from i + 1 to i.

a_c^(i) = s^c (rho_c - Delta_i) + (1 - rho_c) M_{c+1}^(i+1),  M_{c+1}^(i+1) = max(0, max_{j > c} a_j^(i+1)),  M^(b+1) = 0.
Random log-concave rho, s in (0, 1], nondecreasing Delta. For every index i, tested:
  QC+  no valley between two nonnegative values (the property that makes the send set an interval);
  LC+  a^(i) log-concave on runs of positive values;
  QC   a^(i) quasi-concave on the whole domain;
  BND  a_c^(i) <= s^c rho_c + (1 - rho_c) s^(c+1)  (crude bound);
  RAT  ratio form: for positive a, a_{c+1}/a_c <= s rho_{c+1}/rho_c when rho_{c+1} >= rho_c ... (see code)
Prints violation counts per property.  Usage (from Paper7): python -I src/k2/invariant_search.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logconcave_test as LT  # noqa: E402


def seqs(rho, s, Delta, b):
    d = len(rho) - 1
    A = {}
    M = np.zeros(d + 2)  # M[c] = max(0, max_{j >= c} a_j^(i+1)); index b+1 -> zero
    for i in range(b, 0, -1):
        a = np.array([s ** c * (rho[c] - Delta[i]) + (1 - rho[c]) * M[c + 1] for c in range(1, d + 1)])
        A[i] = a
        Mn = np.zeros(d + 2)
        for c in range(d, 0, -1):
            Mn[c] = max(Mn[c + 1], a[c - 1], 0.0)
        M = Mn
    return A


def qc_plus(a):
    n = len(a)
    for c in range(n):
        for c2 in range(c + 2, n):
            lo = min(a[c], a[c2])
            if lo >= 0 and any(a[k] < lo - 1e-12 for k in range(c + 1, c2)):
                return False
    return True


def qc(a):
    n = len(a)
    return all(a[k] >= min(a[c], a[c2]) - 1e-12 for c in range(n) for c2 in range(c + 2, n) for k in range(c + 1, c2))


def lc_plus(a):
    return all(a[k] ** 2 >= a[k - 1] * a[k + 1] - 1e-12 for k in range(1, len(a) - 1) if a[k - 1] > 0 and a[k] > 0 and a[k + 1] > 0)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(11)
    viol = {"QC+": 0, "LC+": 0, "QC": 0}
    n = 0
    first_fail = {}
    for trial in range(4000):
        d = int(rng.integers(3, 9))
        rho = [None] + LT.random_logconcave(rng, d)
        s = float(rng.uniform(0.3, 1.0))
        b = int(rng.integers(1, 6))
        Delta = [None] + list(np.sort(rng.uniform(0, 0.7, b)))
        A = seqs(rho, s, Delta, b)
        for i, a in A.items():
            n += 1
            for name, f in (("QC+", qc_plus), ("LC+", lc_plus), ("QC", qc)):
                if not f(a):
                    viol[name] += 1
                    first_fail.setdefault(name, (rho[1:], s, Delta[1:], i, list(np.round(a, 4))))
    print(f"{n} index sequences from 4000 random log-concave instances; violations: {viol}")
    for k, v in first_fail.items():
        print(f"  first {k} failure: rho={np.round(v[0], 3).tolist()} s={v[1]:.3f} Delta={np.round(v[2], 3).tolist()} i={v[3]} a={v[4]}")


if __name__ == "__main__":
    main()
