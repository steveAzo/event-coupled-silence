"""K2 Sec 11.3.2, remaining case: where the pair argument (D1 at x) fails, record the position of x, the peak of the
index after next (m''), the plan length behind a_(x+1), and the smallest k for which the shift-earlier bound holds.
Same generator and seed as burst_shift.py.
Usage (from Paper7): python -I src/k2/pair_fail_diag.py
"""
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lemma_search import build, last_argmax  # noqa: E402
from pass_adversarial import lc_pass, flatten_into_peak  # noqa: E402
from burst_shift import plan_from, value  # noqa: E402
import logconcave_test as LT  # noqa: E402

TOL = 1e-12


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(1127)
    n = 0
    tags = Counter()
    for trial in range(400000):
        d = int(rng.integers(4, 9))
        r, cs = lc_pass(rng, d)
        if rng.uniform() < 0.4:
            r2 = flatten_into_peak(r, cs, float(10 ** rng.uniform(-5, -1)))
            if LT.is_logconcave(r2) and int(np.argmax(r2)) + 1 == cs:
                r = r2
        s = float(rng.uniform(0.3, 1.0))
        b = int(rng.integers(2, 7))
        Delta = [None] + list(np.sort(rng.uniform(0, 0.8, b)))
        rho = [None] + list(r)
        A, M = build(rho, s, Delta, b)
        for i in range(1, b):
            a, ap = A[i], A[i + 1]
            if ap.max() <= TOL:
                continue
            m, mp = last_argmax(a), last_argmax(ap)
            if not (m <= mp < cs):
                continue
            for x in range(mp, cs):
                u0 = s ** x * (rho[x] - Delta[i])
                u1 = s ** (x + 1) * (rho[x + 1] - Delta[i])
                if not (u1 > u0 + TOL and a[x] >= 0):
                    continue
                n += 1
                D = a - ap
                if D[x - 1] - D[x] >= -TOL:
                    continue
                tags["pair fails"] += 1
                tags["x = c*-1" if x == cs - 1 else "x < c*-1"] += 1
                if i + 2 <= b:
                    app = A[i + 2]
                    # does the running max of a'' fall strictly at x+1 (a''_(x+1) > max(0, a''_t, t >= x+2))?
                    tail = max(0.0, app[x + 1:].max()) if x + 1 < d else 0.0
                    tags["M'' falls at x+1" if app[x] > tail + TOL else "M'' flat at x+1"] += 1
                    tags["m'' = x+1" if last_argmax(app) == x + 1 else "m'' != x+1"] += 1
                plan = plan_from(A, i, x + 1, b, d)
                tags[f"plan length {len(plan)}"] += 1
                v1 = value(plan, i, rho, s, Delta)
                ks = [k for k in range(1, len(plan) + 1)
                      if value([t - 1 for t in plan[:k]] + plan[k:], i, rho, s, Delta) - v1 >= -TOL]
                tags[f"smallest k {ks[0] if ks else None}"] += 1
                tags["plan within rising side" if plan[-1] <= cs else "plan reaches past c*"] += 1
        if n >= 40000:
            break
    print(f"cases: {n}")
    for k, v in sorted(tags.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
