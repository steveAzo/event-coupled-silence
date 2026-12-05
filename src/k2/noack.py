"""K2: certifiable silence without acknowledgments (docs/K2_THEORY_SKETCH.md Sec 10).

Without acknowledgments the node never learns whether an alarm got through. Its information is (S, B, window step c,
sends so far in this window k); every policy that uses only that information is a policy of the MDP below, which is
fully observed by the node. Given k sends in a window that closes, the alarm is lost with probability (1 - rho)^k,
so the long-run loss is a linear cost and the minimum over all node-implementable policies is an exact LP.

Reported per regime:
  v_ack     floor with acknowledgments (pi_A, from silence_theorem_ack)
  v_noack   floor without acknowledgments (LP over node-observable policies)
  v_greedy  'repeat at every window step while charged' without acknowledgments
  structure of the optimal no-ACK rule: mean number of alarm repeats per onset, by battery at onset
Output: results/k2/noack.txt.  Usage (from Paper7): python -I src/k2/noack.py
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence_theorem import lp  # noqa: E402
from silence_theorem_ack import build as build_ack  # noqa: E402

OUT = []


def say(s=""):
    OUT.append(s)
    print(s, flush=True)


def build(p):
    """States (s, b, c, k): calm c = k = 0; event window c = 1..d with k = sends so far (0..c-1); after the window c = d+1."""
    K, d = p["K"], p["d"]
    states = [(0, b, 0, 0) for b in range(K + 1)]
    states += [(1, b, c, k) for b in range(K + 1) for c in range(1, d + 1) for k in range(c)]
    states += [(1, b, d + 1, 0) for b in range(K + 1)]
    idx = {st: i for i, st in enumerate(states)}
    T, loss = {}, {}
    r1 = p["rho"][1]
    for (s, b, c, k) in states:
        for u in ((0, 1) if b >= 1 else (0,)):
            nxt, lc = {}, 0.0
            for hv, ph in ((1, p["lam"][s]), (0, 1 - p["lam"][s])):
                b2 = min(b - u + hv, K)
                sw = p["a01"] if s == 0 else p["a10"]
                for s2, ps in ((1 - s, sw), (s, 1 - sw)):
                    if s2 == 0:
                        st2 = (0, b2, 0, 0)
                    elif s == 0:
                        st2 = (1, b2, 1, 0)
                    elif c <= d - 1:
                        st2 = (1, b2, c + 1, k + u)
                    else:
                        st2 = (1, b2, d + 1, 0)
                    in_win = s == 1 and c <= d
                    if in_win and (s2 == 0 or c == d):
                        lc += ph * ps * (1 - r1) ** (k + u)
                    j = idx[st2]
                    nxt[j] = nxt.get(j, 0) + ph * ps
            T[(idx[(s, b, c, k)], u)] = list(nxt.items())
            loss[(idx[(s, b, c, k)], u)] = lc
    return states, idx, T, loss


def floors(p):
    pon = p["a01"] * (p["a10"] / (p["a01"] + p["a10"]))
    st, idx, T, loss = build(p)
    lf = {k: v / pon for k, v in loss.items()}
    cl = lambda s_, u: lf[(idx[s_], u)]
    v_no, y = lp(st, T, cl)
    greedy = {k: v for k, v in T.items() if not (st[k[0]][0] == 0 and k[1] == 1) and not (
        st[k[0]][0] == 1 and st[k[0]][2] <= p["d"] and st[k[0]][1] >= 1 and k[1] == 0) and not (
        st[k[0]][0] == 1 and st[k[0]][2] == p["d"] + 1 and k[1] == 1)}
    v_gr, _ = lp(st, greedy, cl)
    # mean repeats per onset by battery at onset, under the optimal no-ACK policy
    occ = {}
    for (i, u), q in y.items():
        occ[i] = occ.get(i, 0) + q
    sends_by_b, onsets_by_b = {}, {}
    # follow occupation: probability mass at window entry (c=1, k=0) by battery, and sends in the window by entry battery
    # (approximation for reporting only: average sends per window = total window sends / onsets, by entry battery class)
    for i, st_ in enumerate(st):
        s, b, c, k = st_
        if s == 1 and c == 1:
            onsets_by_b[b] = onsets_by_b.get(b, 0) + occ.get(i, 0)
    win_sends = sum(q for (i, u), q in y.items() if u == 1 and st[i][0] == 1 and st[i][2] <= p["d"])
    total_on = sum(onsets_by_b.values())
    st_a, idx_a, T_a, loss_a = build_ack(dict(p, A=8))
    lfa = {k: v / pon for k, v in loss_a.items()}
    v_ack, _ = lp(st_a, T_a, lambda s_, u: lfa[(idx_a[s_], u)])
    entry = {b: onsets_by_b[b] / total_on for b in sorted(onsets_by_b)}
    return v_ack, v_no, v_gr, win_sends / total_on, entry, (st, y)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    say("K d lam_calm lam_event a01 a10 rho_ev | ACK floor | no-ACK floor | no-ACK greedy | price of no feedback | "
        "greedy excess | mean repeats/onset (optimal) | battery at onset (optimal)")
    regimes = [(4, 3, 0.6, 0.1, 0.02, 0.1, 0.7), (8, 6, 0.6, 0.1, 0.02, 0.1, 0.9), (8, 10, 0.6, 0.1, 0.02, 0.1, 0.9),
               (2, 6, 0.6, 0.1, 0.02, 0.1, 0.7)]
    regimes += list(itertools.product((2, 4), (3, 6), (0.05, 0.6), (0.0, 0.1), (0.05, 0.3), (0.1, 0.5), (0.5, 0.9)))
    worst_greedy = (0, None)
    for K, d, l0, l1, a01, a10, r1 in regimes:
        p = dict(K=K, d=d, a01=a01, a10=a10, lam={0: l0, 1: l1}, rho={0: 0.95, 1: r1})
        v_ack, v_no, v_gr, reps, entry, _ = floors(p)
        ex = v_gr - v_no
        if ex > worst_greedy[0]:
            worst_greedy = (ex, (K, d, l0, l1, a01, a10, r1, v_no, v_gr))
        ent = " ".join(f"{b}:{q:.2f}" for b, q in entry.items() if q > 0.005)
        say(f"{K} {d} {l0} {l1} {a01} {a10} {r1} | {v_ack:.4f} | {v_no:.4f} | {v_gr:.4f} | {v_no - v_ack:+.4f} | "
            f"{ex:+.4f} | {reps:.2f} | {ent}")
    say(f"\nlargest excess loss of repeat-every-step over the optimal no-ACK rule: {worst_greedy[0]:.4f} at {worst_greedy[1]}")
    os.makedirs("results/k2", exist_ok=True)
    open("results/k2/noack.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
