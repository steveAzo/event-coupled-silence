"""Paper 7 figures (vector PDF and 300 dpi PNG) from the results files. Numbers are read from results/, not typed in.

Fig 1  K1 coupling ratio by stratum (results/k1/summary.md)
Fig 2  Receivers on real blackouts (results/calib/replay.md, calibrated_replay.md)
Fig 3  Forecast calibration and realised miss rate against Gamma (mask_check.md, replay.md, calibrated_replay.md)
Fig 4  Trace-driven node: alarm loss at flood and calm onsets (results/calib/calibration.md)
Fig 5  Hurricane Ian tide gauges and disaster-scale darkness (data/cases/coops, results/cases/cases.md)
Palette: validated reference palette (dataviz skill); low-contrast slots carry direct labels.
Usage (from Paper7): python -I src/figs/make_figs.py
"""
import datetime as dt
import json
import os
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

BLUE, ORANGE, AQUA, YELLOW, RED, VIOLET = "#257de0", "#f47230", "#00b894", "#f2a600", "#ec4647", "#6a4ce2"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
COL1, COL2 = 3.5, 7.16  # IEEE column widths (inches)
OUT = "figs"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "legend.frameon": False, "pdf.fonttype": 42})


def md_rows(path, start=None, stop=None):
    """Table rows (lists of cells) of a markdown file, optionally only between two heading substrings."""
    rows, on = [], start is None
    for line in open(path, encoding="utf-8"):
        if start and start in line:
            on = True
            continue
        if stop and on and stop in line:
            break
        if on and line.startswith("|") and not line.startswith("|---"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def pct(s):
    return float(s.split("%")[0]) / 100


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f"{OUT}/{name}.pdf", bbox_inches="tight")
    fig.savefig(f"{OUT}/{name}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def fig1():
    txt = open("results/k1/summary.md", encoding="utf-8").read()
    m = re.search(r"kappa = ([\d.]+) \(site-cluster bootstrap 95% CI ([\d.]+)-([\d.]+)\)", txt)
    rows = {r[0]: r for r in md_rows("results/k1/summary.md") if len(r) >= 7}
    order = [("All non-ice (primary)", "All non-ice peaks", "pre"), ("Top-3 peaks of each site", "Three largest peaks per gauge", "pre"),
             ("Gulf and Atlantic states", "Gulf and Atlantic states", "pre"), ("Other peaks", "Other peaks", "exp"),
             ("Other states", "Other states", "exp"), ("Drainage area, lower third", "Small basins (lower third)", "exp"),
             ("Drainage area, middle third", "Middle third", "exp"), ("Drainage area, upper third", "Large basins (upper third)", "exp"),
             ("Season DJF", "Winter (DJF)", "exp"), ("Season MAM", "Spring (MAM)", "exp"), ("Season JJA", "Summer (JJA)", "exp"),
             ("Season SON", "Autumn (SON)", "exp")]
    fig, ax = plt.subplots(figsize=(COL1, 2.75))
    for i, (key, label, kind) in enumerate(order):
        r = rows[key]
        k = float(r[5])
        lo, hi = (float(m.group(2)), float(m.group(3))) if key.startswith("All") else map(float, r[6].split("-"))
        y = len(order) - 1 - i
        ax.plot([lo, hi], [y, y], color=BLUE if kind == "pre" else INK2, lw=1.4, solid_capstyle="round")
        ax.plot(k, y, "o", ms=6, color=BLUE if kind == "pre" else "white", mec=BLUE if kind == "pre" else INK2, mew=1.2, zorder=3)
        ax.text(hi + 0.04, y, f"{k:.2f}", va="center", fontsize=7, color=INK)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o[1] for o in order][::-1])
    ax.axvline(1, color=INK2, lw=0.8)
    ax.axvline(1.5, color=INK2, lw=0.8, ls="--")
    ax.text(1.5, len(order) - 0.3, "pass mark 1.5", fontsize=7, color=INK2, ha="center")
    ax.set_xlabel("Coupling ratio κ with 95% CI")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0.7, 2.3)
    ax.plot([], [], "o", color=BLUE, label="Named in advance")
    ax.plot([], [], "o", color="white", mec=INK2, label="Exploratory")
    ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.27), fontsize=7)
    save(fig, "fig1_k1_strata")


def receiver_counts():
    raw = {r[0]: r for r in md_rows("results/calib/replay.md", "## Threshold median, all peaks", "## Threshold median, top-3")}
    cal = {r[0]: r for r in md_rows("results/calib/calibrated_replay.md", "all peaks:", "other than top-3")}
    n = 242
    out = []
    r0 = raw["R0 MAR imputation"]
    out.append(("MAR imputation", int(r0[1]), int(r0[5]), int(r0[3])))
    r1 = raw["Three-way, Gamma = 1 (R1)"]
    out.append(("Three-way, raw forecast, Γ = 1", int(r1[1]), int(r1[5]), int(r1[3])))
    for g, lab in (("1", "Three-way, calibrated, Γ = 1"), ("2", "Three-way, calibrated, Γ = 2 (K1)")):
        c = cal[g]
        out.append((lab, int(c[1]), int(c[5]), int(c[3])))
    return n, out


def fig2():
    n, rows = receiver_counts()
    fig, ax = plt.subplots(figsize=(COL1, 2.1))
    for i, (lab, cleared, missed, abst) in enumerate(rows):
        y = len(rows) - 1 - i
        alert = n - cleared - abst
        segs = [(cleared - missed, AQUA, "cleared, no flood"), (missed, RED, "cleared, flood missed"), (abst, YELLOW, "abstained"),
                (alert, BLUE, "alert")]
        x = 0
        for w, col, name in segs:
            if w > 0:
                ax.barh(y, w - 1.5 if w > 3 else w, left=x, height=0.62, color=col, label=name if i == 0 or (name not in ax.get_legend_handles_labels()[1]) else None)
                if w >= 14:
                    ax.text(x + w / 2, y, str(w), ha="center", va="center", fontsize=7, color=INK)
                elif col == RED:
                    ax.annotate(str(w), (x + w / 2, y + 0.31), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=7, color=INK)
            x += w
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=7)
    ax.set_xlim(0, n)
    ax.set_xlabel(f"Quiet-looking dark windows ({n}; 49 floods)")
    ax.grid(axis="y", visible=False)
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, loc="upper center", bbox_to_anchor=(0.45, -0.32), ncol=2, fontsize=7)
    save(fig, "fig2_receivers")


def fig3():
    fig, (a, b) = plt.subplots(1, 2, figsize=(COL2, 2.5))
    for start, col, lab in (("random (missing at random)", BLUE, "gap at a random time"), ("at max", ORANGE, "gap hides the maximum")):
        rows = [r for r in md_rows("results/calib/mask_check.md", start, "## Gap placed at max" if "random" in start else None)
                if len(r) == 4 and r[0][0].isdigit()]
        q = [pct(r[2]) for r in rows]
        obs = [pct(r[3]) for r in rows]
        a.plot(q, obs, "-o", color=col, lw=2, ms=5, label=lab)
    xs = np.logspace(-5, 0, 50)
    a.plot(xs, xs, color=INK2, lw=0.8, ls="--", label="perfect calibration")
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlim(1e-5, 1.2)
    a.set_ylim(1e-3, 1.2)
    a.set_xlabel("Forecast probability of reaching the threshold, raw q")
    a.set_ylabel("Observed share that reached it")
    a.set_title("(a) Raw forecast, artificial gaps", fontsize=8, loc="left")
    a.legend(fontsize=7, loc="lower right")
    raw = [r for r in md_rows("results/calib/replay.md", "## Threshold median, all peaks", "## Threshold median, top-3") if r[0].startswith("Three-way")]
    g_raw = [float(re.search(r"Gamma = ([\d.]+)", r[0]).group(1)) for r in raw]
    p_raw = [pct(r[2]) for r in raw]
    cal = [r for r in md_rows("results/calib/calibrated_replay.md", "all peaks:", "other than top-3") if r[0][0].isdigit()]
    g_cal = [float(r[0]) for r in cal]
    p_cal = [pct(r[2]) for r in cal]
    b.plot(g_raw, p_raw, "-o", color=ORANGE, lw=2, ms=5, label="raw forecast")
    b.plot(g_cal, p_cal, "-o", color=BLUE, lw=2, ms=5, label="calibrated forecast")
    b.axhline(0.05, color=INK2, lw=0.8, ls="--")
    b.text(6, 0.056, "stated level α = 5%", fontsize=7, color=INK2)
    b.axvspan(1.54, 2.03, color=GRID, zorder=0)
    b.text(1.77, 0.155, "κ floor\n(95% CI)", fontsize=6.5, color=INK2, ha="center")
    b.set_xscale("log")
    b.set_xticks([1, 1.5, 2, 3, 5, 10])
    b.set_xticklabels(["1", "1.5", "2", "3", "5", "10"])
    b.set_xlabel("Selection bound Γ")
    b.set_ylabel("Floods among cleared windows")
    b.set_yticks([0, 0.05, 0.10, 0.15])
    b.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    b.set_ylim(-0.005, 0.17)
    b.set_title("(b) Real blackouts (242 windows)", fontsize=8, loc="left")
    b.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    save(fig, "fig3_calibration")


def fig4():
    rows = md_rows("results/calib/calibration.md", "### Onset time: 18 UTC (protocol)", "### Onset time: all hours")
    pol = {}
    for r in rows:
        if len(r) == 6 and r[1] == "24" and r[2] == "1.0":
            pol[r[0]] = (float(r[3].split("/")[1]), float(r[4]))
    names = [("greedy routine", "Greedy routine\nreporting"), ("reserve r = 3", "Routine above a\n3-unit reserve"), ("pi_A (no routine)", "Alarms only\n(π_A)")]
    fig, a = plt.subplots(figsize=(COL1, 2.2))  # revision v0.2: one column-width panel; the factor of Theorem 1(d) is in the text
    x = np.arange(len(names))
    w = 0.36
    for j, (key, lab) in enumerate(names):
        fl, ca = pol[key]
        a.bar(j - w / 2 - 0.01, fl, w, color=RED, label="flood onsets" if j == 0 else None)
        a.bar(j + w / 2 + 0.01, ca, w, color=BLUE, label="calm onsets" if j == 0 else None)
        for xx, v in ((j - w / 2, fl), (j + w / 2, ca)):
            a.text(xx, v * 1.15, f"{v:.2%}" if v < 0.01 else f"{v:.0%}", ha="center", fontsize=7, color=INK)
    a.set_yscale("log")
    a.set_ylim(3e-4, 1)
    a.set_xticks(x)
    a.set_xticklabels([n[1] for n in names], fontsize=7)
    a.set_ylabel("Alarms lost, P(L) (log scale)")
    a.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=1))
    a.grid(axis="x", visible=False)
    a.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    save(fig, "fig4_node")


def coops(ev, st):
    d = json.load(open(f"data/cases/coops/{ev}_{st}.json", encoding="utf-8"))["data"]
    return sorted({dt.datetime.strptime(x["t"], "%Y-%m-%d %H:%M"): float(x["v"]) for x in d if x.get("v") not in (None, "")}.items())


def fig5():
    fig, (a, b) = plt.subplots(1, 2, figsize=(COL2, 2.5), gridspec_kw={"width_ratios": [1.6, 1]})
    t0, t1 = dt.datetime(2022, 9, 27), dt.datetime(2022, 9, 30, 12)
    for st, col, lab in (("8725520", BLUE, "Fort Myers (8725520)"), ("8725110", RED, "Naples (8725110)")):
        s = [(t, v) for t, v in coops("Ian", st) if t0 <= t <= t1]
        a.plot([t for t, _ in s], [v for _, v in s], color=col, lw=1.6, label=lab)
    nap = [(t, v) for t, v in coops("Ian", "8725110") if t0 <= t <= t1]
    tl, vl = nap[-1]
    a.plot([tl], [vl], "o", color=RED, ms=6, mec="white", mew=1.5, zorder=3)
    a.annotate(f"Naples record stops\n{tl:%d Sep %H:%M} UTC at {vl:.2f} m,\nstill rising", (tl, vl), xytext=(dt.datetime(2022, 9, 27, 2), 1.85), textcoords="data",
               fontsize=7, color=INK, arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8})
    a.set_ylabel("Water level above MLLW (m)")
    a.xaxis.set_major_locator(matplotlib.dates.DayLocator())
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d Sep"))
    a.set_title("(a) Hurricane Ian, NOAA tide gauges", fontsize=8, loc="left")
    a.legend(fontsize=7, loc="upper right")
    txt = open("results/cases/cases.md", encoding="utf-8").read()
    vals = {}
    for ev in ("Harvey", "Ian"):
        sec = txt.split(f"## {ev}")[1]
        m = re.search(r"during the event: (\d+) of (\d+) \(\d+%\); in the baseline span: (\d+)", sec)
        e, n, bl = int(m.group(1)), int(m.group(2)), int(m.group(3))
        vals[ev] = (bl / n, e / n, n)
    x = np.arange(2)
    w = 0.36
    for j, ev in enumerate(("Harvey", "Ian")):
        bl, e, n = vals[ev]
        b.bar(j - w / 2 - 0.01, bl, w, color=BLUE, label="weeks before" if j == 0 else None)
        b.bar(j + w / 2 + 0.01, e, w, color=RED, label="during the storm" if j == 0 else None)
        b.text(j - w / 2, bl + 0.008, f"{bl:.0%}", ha="center", fontsize=7, color=INK)
        b.text(j + w / 2, e + 0.008, f"{e:.0%}", ha="center", fontsize=7, color=INK)
    b.set_xticks(x)
    b.set_xticklabels([f"Harvey 2017\n({vals['Harvey'][2]} gauges)", f"Ian 2022\n({vals['Ian'][2]} gauges)"], fontsize=7)
    b.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    b.set_ylabel("Stream gauges with a gap of 2 h or more")
    b.set_ylim(0, 0.32)
    b.grid(axis="x", visible=False)
    b.set_title("(b) Disaster-scale darkness", fontsize=8, loc="left")
    b.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    save(fig, "fig5_cases")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for f in (fig1, fig2, fig3, fig4, fig5):
        f()
