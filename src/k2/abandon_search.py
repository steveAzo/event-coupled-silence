"""K2 Theorem 2(b): search for regimes where abandoning an unacknowledged alarm beats pi_A
(silent outside windows, send until acknowledged). For each regime: LP minimum of P(L) over all stationary policies
versus P(L) of pi_A. A gap above solver tolerance is a counterexample to the all-policies converse.
Output: results/k2/abandon_search.txt.  Usage (from Paper7): python -I src/k2/abandon_search.py
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence_theorem import lp  # noqa: E402
from silence_theorem_ack import build  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("K d lam_calm lam_event a01 a10 rho_event | LP min P(L) | pi_A P(L) | gap")
    worst = (0, None)
    for K, d, l0, l1, a01, a10, r1 in itertools.product((2, 4), (3, 6), (0.05, 0.2, 0.6), (0.0, 0.1), (0.05, 0.3),
                                                       (0.1, 0.5), (0.5, 0.9)):
        p = dict(A=8, K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1}, rho={0: 0.95, 1: r1}, eta=0.0)
        st, idx, T, loss = build(p)
        pon = a01 * (a10 / (a01 + a10))
        lf = {k: v / pon for k, v in loss.items()}
        cl = lambda s_, u, lf=lf, idx=idx: lf[(idx[s_], u)]
        vmin, _ = lp(st, T, cl)

        def allowed(i, u, st=st, d=d):
            s, b, a, c, w = st[i]
            if not (s == 1 and c <= d):
                return u == 0
            return u == (1 if (w == 0 and b >= 1) else 0)
        va, _ = lp(st, {k: v for k, v in T.items() if allowed(*k)}, cl)
        gap = va - vmin
        if gap > worst[0]:
            worst = (gap, (K, d, l0, l1, a01, a10, r1, vmin, va))
        if gap > 1e-6:
            say(f"{K} {d} {l0} {l1} {a01} {a10} {r1} | {vmin:.5f} | {va:.5f} | {gap:.2e}  <-- abandoning helps")
    say(f"regimes checked: {2*2*3*2*2*2*2}; largest gap {worst[0]:.3e} at {worst[1]}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/abandon_search.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
