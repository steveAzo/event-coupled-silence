# Revision checks on the trace-driven node

Generated 2026-12-05 21:48 by src/revision/node_checks.py (post hoc). Flood onsets: 175; K = 24; harvest scale 1; onset 18:00 UTC on the day before the peak date.

## A. Alarm-window length (rho = 0.7)

| Policy | d = 3 h | d = 6 h | d = 12 h |
|---|---|---|---|
| Greedy routine | 28.96% | 27.22% | 27.18% |
| Reserve of 3 units | 2.70% | 0.79% | 0.74% |
| pi_A (alarms only) | 2.70% | 0.07% | 0.00% |

## B. Storm-correlated link (rho 0.5 on dark peak days, 0.75 otherwise)

Share of onsets with a dark peak day: 22.3%; mean rho 0.694.

| Policy | correlated rho | constant rho (same mean) |
|---|---|---|
| Greedy routine | 27.57% | 27.26% |
| Reserve of 3 units | 1.67% | 0.84% |
| pi_A (alarms only) | 0.37% | 0.08% |

## C. Dead-gateway window g hours before the onset (rho = 0.7 at the second onset)

| Policy | no dead window | g = 6 h | g = 12 h | g = 24 h |
|---|---|---|---|---|
| Greedy routine | 27.22% | 27.22% | 27.22% | 27.22% |
| Reserve of 3 units | 0.79% | 16.73% | 6.38% | 5.18% |
| pi_A (alarms only) | 0.07% | 0.07% | 0.07% | 0.07% |

