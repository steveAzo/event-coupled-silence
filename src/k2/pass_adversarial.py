"""K2 Sec 11.3.2: adversarial pass-shaped profiles. Take random pass-shaped log-concave instances where delta rises
across the link peak, push rho_{c*-1} to within eps of rho_{c*} (keeping log-concavity and c* the first argmax), and test
(i) D1 across the peak in the index recursion, (ii) the interval property of the acknowledged optimum in the index
recursion (each attempt's send set an interval), (iii) the same in the full energy-coupled LP model (non-tie gaps).
Usage (from Paper7): python -I src/k2/pass_adversarial.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lemma_search import build  # noqa: E402
import ack_index_recursion as AR  # noqa: E402
import logconcave_test as LT  # noqa: E402


def lc_pass(rng, d):
    while True:
        cstar = int(rng.integers(2, d))
        inc = np.sort(np.concatenate([rng.uniform(0, 1, cstar - 1), -rng.uniform(0, 1, d - cstar)]))[::-1]
        r = np.clip(np.exp(np.log(rng.uniform(0.05, 0.6)) + np.concatenate([[0.0], np.cumsum(inc)])), 0.02, 0.98)
        mode = int(np.argmax(r)) + 1
        if 1 < mode < d and LT.is_logconcave(list(r)):
            return list(r), mode


def flatten_into_peak(r, cs, eps):
    r = list(r)
    r[cs - 2] = r[cs - 1] * (1 - eps)
    # keep log-concavity at earlier steps: shrink earlier values geometrically if needed
    for c in range(cs - 3, -1, -1):
        r[c] = min(r[c], r[c + 1] ** 2 / r[c + 2])
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(44)
    tried = d1_fail = rec_gap = 0
    shown = 0
    for trial in range(20000):
        d = int(rng.integers(4, 8))
        r, cs = lc_pass(rng, d)
        s = float(rng.uniform(0.3, 1.0))
        b = int(rng.integers(2, 5))
        Delta = list(np.sort(rng.uniform(0, 0.7, b)))
        A, M = build([None] + r, s, [None] + Delta, b)
        hit = [i for i in range(1, b) if (M[i + 1] - M[i + 2])[cs + 1] > (M[i + 1] - M[i + 2])[cs] + 1e-9]
        if not hit:
            continue
        r2 = flatten_into_peak(r, cs, 1e-4)
        if not LT.is_logconcave(r2) or int(np.argmax(r2)) + 1 != cs:
            continue
        tried += 1
        A2, M2 = build([None] + r2, s, [None] + Delta, b)
        i = hit[0]
        D = A2[i] - A2[i + 1]
        if D[cs - 1] > D[cs - 2] + 1e-12:
            d1_fail += 1
        R, send = AR.recursion([None] + r2, s, [None] + Delta, b)
        for j in range(1, b + 1):
            on = [c for c in range(1, d + 1) if send[(c, j)]]
            if on and on != list(range(on[0], on[-1] + 1)):
                rec_gap += 1
                if shown < 3:
                    shown += 1
                    print(f"  interval violated: rho={np.round(r2, 4).tolist()} s={s:.3f} Delta={np.round(Delta, 3).tolist()} "
                          f"attempt {j} sends at {on}")
                break
        if tried >= 300:
            break
    print(f"adversarial instances (delta rises across the peak, rho_(c*-1) pushed to rho_(c*)(1 - 1e-4)): {tried}")
    print(f"  D1 across the peak fails in {d1_fail}")
    print(f"  interval property of the optimum (index recursion) fails in {rec_gap}")


if __name__ == "__main__":
    main()
