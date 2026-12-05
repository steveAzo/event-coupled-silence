"""K2 Sec 11.3: is log-concavity of the link profile the condition for the start/stop (interval) structure of the
acknowledged alarm policy?

Random profiles rho_c, c = 1..d, in two classes:
  log-concave: rho_c = exp(phi_c) with phi concave (random concave increments), clipped to [0.02, 0.98];
  not log-concave: random positive profiles that violate rho_c^2 >= rho_{c-1} rho_{c+1} at some c.
For each profile and regime: full model (energy coupled across events, src/k2/varying_rho.build_ack), LP optimum,
and the share of regimes whose optimum has a real (non-tie) gap in the send set over steps at some battery level.
Output: results/k2/logconcave_test.txt.  Usage (from Paper7): python -I src/k2/logconcave_test.py
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import improving_link as I  # noqa: E402
import varying_rho as V  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def is_logconcave(r):
    return all(r[c] ** 2 >= r[c - 1] * r[c + 1] - 1e-12 for c in range(1, len(r) - 1))


def random_logconcave(rng, d):
    while True:
        start = np.log(rng.uniform(0.03, 0.6))
        inc = np.sort(rng.uniform(-0.6, 1.2, d - 1))[::-1]  # nonincreasing increments -> concave log profile
        phi = start + np.concatenate([[0.0], np.cumsum(inc)])
        r = np.clip(np.exp(phi), 0.02, 0.98)
        if is_logconcave(list(r)):
            return list(r)


def random_nonlogconcave(rng, d):
    while True:
        r = list(rng.uniform(0.02, 0.98, d))
        if not is_logconcave(r):
            return r


def gaps(p, rw, d, K):
    pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))
    st, idx, T, loss = V.build_ack(p, [None] + rw)
    va, ya = V.floor(st, idx, T, loss, pon)
    pm = I.policy_map(st, ya, lambda s_: s_[0] == 1 and s_[2] <= d and s_[3] == 0 and s_[1] >= 1)
    for b in range(1, K + 1):
        on = [c for c in range(1, d + 1) if (1, b, c, 0) in pm and pm[(1, b, c, 0)][0] > 0.5]
        if not on:
            continue
        for c in range(on[0] + 1, on[-1]):
            if (1, b, c, 0) in pm and pm[(1, b, c, 0)][0] < 0.5:
                if not I.tie_test(st, idx, T, loss, pon, va, {(1, b, c, 0)}):
                    return True
    return False


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(20261126)
    res = {"log-concave": [0, 0], "not log-concave": [0, 0]}
    examples = []
    regimes = list(itertools.product((2, 4), (5,), (0.05, 0.6), (0.0, 0.1), (0.05, 0.3), (0.1, 0.4)))
    for trial in range(40):
        for cls, gen in (("log-concave", random_logconcave), ("not log-concave", random_nonlogconcave)):
            d = 5
            rw = gen(rng, d)
            for K, _, l0, l1, a01, a10 in regimes[trial % 4::4]:  # 8 regimes per profile, rotating through the grid
                p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1})
                g = gaps(p, rw, d, K)
                res[cls][0] += 1
                res[cls][1] += g
                if g and len(examples) < 4:
                    examples.append((cls, [round(x, 3) for x in rw], K, l0, l1, a01, a10))
    for cls, (n, g) in res.items():
        say(f"{cls:16s}: {n} profile-regime pairs; optimum with a real gap (not an interval) in {g}")
    say("examples with gaps:")
    for e in examples:
        say(f"  {e}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/logconcave_test.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
