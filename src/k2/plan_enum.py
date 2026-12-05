"""K2 Sec 11.3: open-loop plans for unacknowledged alarms without harvest during events, any rho profile.

Without acknowledgments and without harvest during events, the node learns nothing inside the window except that the
event is still on, so a policy is a plan S (the window steps at which it transmits), cut short when the event ends.
Onset-embedded relative value iteration over m = 0..K with plans enumerated:
   V(m) + g = min_{S, |S| <= m} E_T[ prod_{c in S, c <= T} (1 - rho_c) + H(m - |S n [1, T]|) ],  H = M_calm V.
Checks: g equals the full no-ACK LP floor (varying_rho.build_noack); shape of the optimal plans S*(m): an interval?
nested in m (S*(m) contained in S*(m+1))?
Output: results/k2/plan_enum.txt.  Usage (from Paper7): python -I src/k2/plan_enum.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import improving_link as I  # noqa: E402
import varying_rho as V  # noqa: E402
from reserve_table import harvest_kernel  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def solve(K, d, rw, a10, lam0, a01):
    Mc = harvest_kernel(K, lam0, a01)
    pT = np.array([a10 * (1 - a10) ** (t - 1) for t in range(1, d)] + [(1 - a10) ** (d - 1)])  # T = d means 'reaches step d'
    plans = [S for r in range(0, d + 1) for S in itertools.combinations(range(1, d + 1), r)]
    # for each plan and T: sends made and loss factor
    made = {S: [sum(1 for c in S if c <= t) for t in range(1, d + 1)] for S in plans}
    fail = {S: [float(np.prod([1 - rw[c] for c in S if c <= t])) for t in range(1, d + 1)] for S in plans}
    V_ = np.zeros(K + 1)
    best = {}
    for _ in range(100000):
        H = Mc @ V_
        newV = np.zeros(K + 1)
        for m in range(K + 1):
            vals = []
            for S in plans:
                if len(S) > m:
                    continue
                vals.append((sum(pT[t] * (fail[S][t] + H[m - made[S][t]]) for t in range(d)), S))
            v, S = min(vals)
            newV[m] = v
            best[m] = S
        g = newV[0] - V_[0]
        newV -= newV[0]
        if np.max(np.abs(newV - V_)) < 1e-12:
            break
        V_ = newV
    return g, best


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("profile K d lam_calm a01 a10 | plan value g | LP floor | gap | interval? nested? | optimal plans by battery m")
    stats = {}
    for pname, K, d, l0, a01, a10 in itertools.product(("improve", "improve_steep", "pass", "degrade", "constant"), (2, 4),
                                                       (4, 6), (0.05, 0.6), (0.05, 0.3), (0.1, 0.3, 0.5)):
        rw = I.prof(pname, d) if pname in ("improve", "improve_steep", "pass") else V.profile(pname, d)
        g, best = solve(K, d, rw, a10, l0, a01)
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: 0.0})
        pon = a01 * (a10 / (a01 + a10))
        st, idx, T, loss = V.build_noack(p, rw)
        vn, _ = V.floor(st, idx, T, loss, pon)
        interval = all((not S) or (list(S) == list(range(S[0], S[-1] + 1))) for S in best.values())
        nested = all(set(best[m]) <= set(best[m + 1]) for m in range(K))
        s = stats.setdefault(pname, [0, 0, 0, 0.0])
        s[0] += 1
        s[1] += interval
        s[2] += nested
        s[3] = max(s[3], abs(g - vn))
        say(f"{pname} {K} {d} {l0} {a01} {a10} | {g:.6f} | {vn:.6f} | {g - vn:+.1e} | {interval} {nested} | " +
            " ".join(f"{m}:{list(best[m])}" for m in range(K + 1)))
    say("\nSUMMARY")
    for pname, (n, iv, ne, mg) in stats.items():
        say(f"  {pname:13s}: {n} regimes; plan value = LP floor within {mg:.1e}; optimal plans are intervals in {iv}; nested in battery in {ne}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/plan_enum.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
