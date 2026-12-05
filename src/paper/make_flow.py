"""Supplementary Fig. S1: flow of gauges and peaks from the frame to the analyses (measurement sample and held-out gauges).

Counts are computed from the data and result files, not typed in. Style as Paper 6 (src/paper/make_diagrams.py, PRISMA):
black boxes on white, thin black arrows, one sans font, drawn at the printed width (IEEE text width 7.16 in).
Writes figs/figS1_flow.tex, .pdf and a 300-dpi .png.
Usage (from Paper7): python -I src/paper/make_flow.py
"""
import collections
import csv
import os
import re
import subprocess

import pymupdf


def fmt(n):
    return f"{n:,}"


def counts():
    frame = list(csv.DictReader(open("data/k1/frame.csv", encoding="utf-8")))
    sample = list(csv.DictReader(open("data/k1/sample.csv", encoding="utf-8")))
    peaks = list(csv.DictReader(open("results/k1/peaks.csv", encoding="utf-8")))
    hold = list(csv.DictReader(open("frozen/holdout_c1_sample.csv", encoding="utf-8")))
    summ = open("results/k1/summary.md", encoding="utf-8").read()
    excl = {k: int(v) for k, v in re.findall(r"'([a-z >0-9]+)': (\d+)", summ.split("Exclusions:")[1].split("\n")[0])}
    c1 = open("results/confirm/c1/confirm.md", encoding="utf-8").read()
    hx = {k: int(v) for k, v in re.findall(r"'([a-z >0-9]+)': (\d+)", c1.split("exclusions:")[1].split("\n")[0])}
    h_an = int(re.search(r"analysed: (\d+)", c1).group(1))
    h_ni = int(re.search(r"non-ice: (\d+)", c1).group(1))
    h_dq, h_df = map(int, re.search(r"Dark windows without an observed exceedance: (\d+) \(floods (\d+)\)", c1).groups())
    prim = [r for r in peaks if r["ice"] == "0"]
    top = [r for r in prim if r["top3"] == "1"]
    comp = collections.defaultdict(list)
    for r in prim:
        if r["captured"] != "":
            comp[r["site"]].append(r)
    comp = {s: v for s, v in comp.items() if len(v) >= 5}
    rep = [r for r in csv.DictReader(open("results/calib/replay_windows.csv", encoding="utf-8")) if r["threshold"] == "median"]
    dq = [r for r in rep if r["dark"] == "1" and r["obs_exc"] == "0"]
    fc = collections.Counter(r["site"] for r in frame)
    f_sites = {s for s, n in fc.items() if n >= 5}
    lost = sorted({r["site"] for r in sample} - {r["site"] for r in peaks})
    lost_txt = (f"; {len(lost)} gauges lost all their peaks to the exclusions" if lost else "")
    few_g = len({r["site"] for r in prim if r["captured"] != ""}) - len(comp)
    return dict(lost_txt=lost_txt, lost=lost, few_g=few_g,
        frame=len(f_sites), s_g=len({r["site"] for r in sample}), s_p=len(sample),
        uniq=len({(r["site"], r["peak_date"]) for r in sample}), excl=excl,
        an_p=len(peaks), an_g=len({r["site"] for r in peaks}), ice=sum(r["ice"] == "1" for r in peaks),
        pr_p=len(prim), pr_g=len({r["site"] for r in prim}), top_p=len(top), top_g=len({r["site"] for r in top}),
        rp_w=sum(len(v) for v in comp.values()), rp_g=len(comp), nonc=sum(1 for r in prim if r["captured"] == ""),
        dq=len(dq), df=sum(r["E"] == "1" for r in dq), dark=sum(r["dark"] == "1" for r in rep),
        rest=len(f_sites - {r["site"] for r in sample}), h_g=len({r["site"] for r in hold}), h_p=len(hold), hx=hx,
        h_an=h_an, h_ni=h_ni, h_dq=h_dq, h_df=h_df)


PRE = r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{tgheros}
\renewcommand{\familydefault}{\sfdefault}
\usetikzlibrary{arrows.meta,positioning,calc}
\tikzset{
  b/.style={draw=black, line width=0.5pt, fill=white, align=left, inner xsep=3.5pt, inner ysep=3pt, text width=#1,
            font=\fontsize{6.6}{7.9}\selectfont},
  b/.default=6.0cm,
  xb/.style={b=4.6cm},
  hb/.style={b=5.0cm},
  a/.style={-{Triangle[length=3.6pt, width=3pt]}, line width=0.5pt, draw=black},
}
\begin{document}
\begin{tikzpicture}[node distance=7mm]
"""


def main():
    c = counts()
    e, hx = c["excl"], c["hx"]
    body = rf"""
\node[b, anchor=north west] (s) at (0,0) {{\textbf{{Measurement sample}} (random, fixed seed): {fmt(c['s_g'])} gauges, {fmt(c['s_p'])} peak rows ({fmt(c['uniq'])} distinct gauge-dates)}};
\node[b, below=of s] (an) {{Analysed: {fmt(c['an_p'])} peaks at {fmt(c['an_g'])} gauges{c['lost_txt']}}};
\node[b, below=20mm of an] (pr) {{\textbf{{Primary set:}} {fmt(c['pr_p'])} non-ice peaks at {fmt(c['pr_g'])} gauges}};
\node[xb, anchor=west] (top) at ($(pr.center) + (3.55cm,0)$) {{\textbf{{Top-3 stratum:}} the three largest analysed peaks of each gauge by published stage, ice-season ones then removed: {fmt(c['top_p'])} peaks at {fmt(c['top_g'])} gauges}};
\node[b, below=20mm of pr] (rp) {{\textbf{{Receiver replay:}} comparable non-ice peaks at gauges with at least five: {fmt(c['rp_w'])} windows at {fmt(c['rp_g'])} gauges; {c['dark']} dark, of which {c['dq']} without an observed exceedance ({c['df']} floods)}};
\node[xb, anchor=west] (ex) at ($(s.south)!0.5!(an.north) + (3.55cm,0)$) {{Excluded peaks: empty record {e.get('empty', 0)}; no control data {e.get('no control data', 0)}; peak day unknown {e.get('peak date unknown', 0)}}};
\node[xb, anchor=west] (ice) at ($(an.south)!0.5!(pr.north) + (3.55cm,0)$) {{Ice season (December--March north of 40\textdegree\,N), own stratum: {fmt(c['ice'])} peaks}};
\node[xb, anchor=west] (nc) at ($(pr.south)!0.5!(rp.north) + (3.55cm,0)$) {{Not comparable with the record (not the maximum, or a datum change): {fmt(c['nonc'])} peaks; gauges with fewer than five left: {c['few_g']}}};
\node[hb, anchor=north west] (h) at (12.0,0) {{\textbf{{Held-out gauges:}} {fmt(c['h_g'])} drawn (seed fixed in the freeze) from the {fmt(c['rest'])} frame gauges outside the sample; {fmt(c['h_p'])} peaks}};
\node[hb, below=of h] (han) {{Analysed: {fmt(c['h_an'])} peaks (excluded: empty record {hx.get('empty', 0)}, no control data {hx.get('no control data', 0)}, peak day unknown {hx.get('peak date unknown', 0)}); non-ice: {fmt(c['h_ni'])}}};
\node[hb, below=of han] (hrp) {{\textbf{{Frozen confirmation:}} {c['h_dq']} dark windows without an observed exceedance ({c['h_df']} floods)}};
\node[b=16.95cm, align=center, anchor=south] (frame) at (8.75,0.7) {{\textbf{{Frame:}} {fmt(c['frame'])} USGS gauges with at least five annual peaks of gauge height in water years 2008--2025, each with a primary 15-minute stage series covering the peak date with 16 days to spare on each side}};
\draw[a] (s.north |- frame.south) -- (s.north);
\draw[a] (h.north |- frame.south) -- (h.north);
\draw[a] (s) -- (an);
\draw[a] (an) -- (pr);
\draw[a] (pr) -- (rp);
\draw[a] (pr.east) -- (top.west);
\draw[a] ($(s.south)!0.5!(an.north)$) -- (ex.west);
\draw[a] ($(an.south)!0.5!(pr.north)$) -- (ice.west);
\draw[a] ($(pr.south)!0.5!(rp.north)$) -- (nc.west);
\draw[a] (h) -- (han);
\draw[a] (han) -- (hrp);
"""
    tex = PRE + body + "\\end{tikzpicture}\n\\end{document}\n"
    os.makedirs("figs", exist_ok=True)
    open("figs/figS1_flow.tex", "w", encoding="utf-8").write(tex)
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", "figs", "figs/figS1_flow.tex"],
                   check=True, stdout=subprocess.DEVNULL)
    for ext in ("aux", "log"):
        p = f"figs/figS1_flow.{ext}"
        if os.path.exists(p):
            os.remove(p)
    doc = pymupdf.open("figs/figS1_flow.pdf")
    doc[0].get_pixmap(dpi=300).save("figs/figS1_flow.png")
    w = doc[0].rect.width / 72
    print(f"wrote figs/figS1_flow.pdf ({w:.2f} in wide)", c)


if __name__ == "__main__":
    main()
