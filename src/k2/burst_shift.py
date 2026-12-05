"""K2 Sec 11.3.2, remaining case of the pass profile (m <= m' < c*, x in [m', c* - 1], u rising at x).
Exchange test: take the optimal plan behind a_{x+1} (attempt i at x+1, then the greedy optimal continuation), shift its
first k attempts one step earlier (a feasible plan for a_x), and record whether the resulting lower bound on
a_x - a_{x+1} is >= 0 for k = 1, for k = length of the leading burst of consecutive attempts, for k = all attempts
before the link peak, and for the best k.
Usage (from Paper7): python -I src/k2/burst_shift.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lemma_search import build, last_argmax  # noqa: E402
from pass_adversarial import lc_pass, flatten_into_peak  # noqa: E402
import logconcave_test as LT  # noqa: E402

TOL = 1e-12


def plan_from(A, i, t0, b, d):
    """Optimal plan given attempt i at t0: later attempt j at the last argmax of a^(j) on (t_prev, d] if positive."""
    plan = [t0]
    for j in range(i + 1, b + 1):
        seg = A[j][plan[-1]:]  # steps plan[-1]+1 .. d (0-based slice)
        if len(seg) == 0 or seg.max() < 0:
            break
        # first argmax is the earliest optimal step; any argmax gives the same value
        plan.append(plan[-1] + 1 + int(np.argmax(seg)))
    return plan


def value(plan, i, rho, s, Delta):
    v, surv = 0.0, 1.0
    for j, t in enumerate(plan):
        v += s ** t * surv * (rho[t] - Delta[i + j])
        surv *= 1 - rho[t]
    return v


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(1127)
    n_case = 0
    fail = {"k1": 0, "burst": 0, "pre_peak": 0, "all": 0, "best": 0}
    ex = []
    fail_kind = {}
    for trial in range(200000):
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
                n_case += 1
                plan = plan_from(A, i, x + 1, b, d)
                v1 = value(plan, i, rho, s, Delta)
                assert abs(v1 - a[x]) < 1e-9, (v1, a[x])  # a is 0-based: a[x] = a_{x+1}
                burst = 1
                while burst < len(plan) and plan[burst] == plan[burst - 1] + 1:
                    burst += 1
                pre = sum(1 for t in plan if t <= cs)
                bounds = {}
                for k in range(1, len(plan) + 1):
                    sp = [t - 1 for t in plan[:k]] + plan[k:]
                    bounds[k] = value(sp, i, rho, s, Delta) - v1
                gap_true = a[x - 1] - a[x]
                if bounds[1] < -TOL:
                    fail["k1"] += 1
                if bounds[burst] < -TOL:
                    fail["burst"] += 1
                if bounds[max(pre, 1)] < -TOL:
                    fail["pre_peak"] += 1
                if bounds[len(plan)] < -TOL:
                    fail["all"] += 1
                if max(bounds.values()) < -TOL:
                    fail["best"] += 1
                    key = (len(plan), "a'(x+1)>=0" if ap[x] >= 0 else "a'(x+1)<0")
                    fail_kind[key] = fail_kind.get(key, 0) + 1
                    at_peak = "x = c*-1" if x == cs - 1 else "x < c*-1"
                    fail_kind[at_peak] = fail_kind.get(at_peak, 0) + 1
                    D = a - ap
                    pair_ok = D[x - 1] - D[x] >= -TOL  # D1 at x (pair argument with T for a')
                    k2 = "pair argument also fails" if not pair_ok else "pair argument holds"
                    fail_kind[k2] = fail_kind.get(k2, 0) + 1
                    if len(ex) < 3:
                        ex.append((np.round(r, 4).tolist(), round(s, 3), np.round(Delta[1:], 3).tolist(), i, x, plan,
                                   {k: round(v, 6) for k, v in bounds.items()}, round(gap_true, 6)))
        if n_case >= 20000:
            break
    print(f"cases (m <= m' < c*, x in [m', c*-1], u rising at x, a_(x+1) >= 0): {n_case}")
    print(f"shift-earlier lower bound negative: {fail}")
    print(f"failures of the best k by (plan length, sign of a'_(x+1)): {fail_kind}")
    for e in ex:
        print("  example:", e)


if __name__ == "__main__":
    main()
