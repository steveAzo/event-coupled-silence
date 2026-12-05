"""Flatten draft/main.tex (IEEEtran) for pandoc, so the Word copy is built from the same source as the PDF.
Paper 7 version, adapted from Paper2/src/paper/make_word.py:
  sections inlined; figures -> PNG copies in ../figs; every \\ref resolved to the number LaTeX printed (main.aux);
  headings numbered as in the PDF (I., A., Appendix A); theorem-like environments and proofs written out with
  their printed numbers; enumitem labels mapped to pandoc's enumerate syntax; \\pending{} made visible.
Layout the Word writer cannot express is passed to src/paper/fix_word.py as @@...@@ markers:
  @@TAB:<num>:<W|N>:<S|M>@@ / @@FIG:<num>:<W|N>@@ at the start of captions, @@NOIND@@ on text that continues a
  paragraph after a display equation, @@NONUM@@ before an unnumbered display, @@NOTE@@ on table notes, @@KW@@
  (index terms). Numbered display k gets number k (checked against main.aux).
Usage (from Paper7/draft): python -I ../src/paper/make_word.py . word_main.tex
"""
import json
import re
import sys

d, out = sys.argv[1], sys.argv[2]
s = open(f"{d}/main.tex", encoding="utf-8").read()
s = re.sub(r"\\markboth\{[^}]*\}\{\}", "", s)
s = re.sub(r"\\input\{(sec_[a-z]+)\}", lambda m: open(f"{d}/{m.group(1)}.tex", encoding="utf-8").read(), s)
s = re.sub(r"\\includegraphics(\[[^\]]*\])?\{(fig[a-z0-9_]+)\.pdf\}",
           lambda m: r"\includegraphics" + (m.group(1) or "") + "{../figs/" + m.group(2) + ".png}", s)
s = re.sub(r"\\graphicspath\{.*\}\n", "", s)
# preamble lines pandoc cannot use (the Word layout comes from fix_word.py)
s = re.sub(r"\\makeatletter\\patchcmd.*\n", "", s)
s = re.sub(r"\\newtheoremstyle.*\n|\\theoremstyle.*\n|\\newtheorem.*\n|\\renewenvironment\{proof\}.*\n", "", s)
s = re.sub(r"\\setlist\{.*\}\n", "", s)
s = re.sub(r"\\newcommand\{\\pending\}.*\n", "", s)

aux = {k: re.sub(r"\\mbox\s*\{([^}]*)\}", r"\1", v) for k, v in
       re.findall(r"\\newlabel\{([^}]+)\}\{\{((?:[^{}]|\{[^{}]*\})*)\}", open(f"{d}/main.aux", encoding="utf-8").read())}
# v0.2: references into the Supplementary Material (xr-hyper prefix S-) take the numbers printed in supp.aux
aux.update({"S-" + k: re.sub(r"\\mbox\s*\{([^}]*)\}", r"\1", v) for k, v in
            re.findall(r"\\newlabel\{([^}]+)\}\{\{((?:[^{}]|\{[^{}]*\})*)\}", open(f"{d}/supp.aux", encoding="utf-8").read())
            if not k.startswith("M-")})
s = re.sub(r"\\usepackage\{xr-hyper\}\n|\\externaldocument\[[^\]]*\]\{[^}]*\}\n", "", s)

s = s.replace(r"\IEEEPARstart{A}{}", "A")
assert r"\IEEEPARstart" not in s
s = s.replace(r"\textdegree", "°")
s = re.sub(r"\\pending\{([^{}]*)\}", r"[PENDING: \1]", s)
s = re.sub(r"\\begin\{IEEEkeywords\}\s*(.*?)\s*\\end\{IEEEkeywords\}", r"@@KW@@\1", s, flags=re.S)
s = s.replace(r"\begin{enumerate}[label=(\alph*)]", r"\begin{enumerate}[(a)]")

# equation references first (equations are renumbered below and checked), then every other \ref
s = re.sub(r"\\eqref\{([^}]+)\}", lambda m: "(" + aux[m.group(1)] + ")", s)


# theorem-like environments: printed numbers, in order of appearance; checked against main.aux where labelled
count = {}


def thm(m):
    env, name, rest = m.group(1), m.group(2), m.group(3)
    count[env] = count.get(env, 0) + 1
    lab = re.match(r"\s*\\label\{([^}]+)\}", rest)
    num = str(count[env])
    if lab:
        assert aux[lab.group(1)] == num, (env, lab.group(1), aux[lab.group(1)], num)
        rest = rest[lab.end():]
    head = env.capitalize() + " " + num + (f" ({name})" if name else "") + ":"
    return "\n\n\\noindent\\textbf{" + head + "} " + rest.lstrip()


s = re.sub(r"\\begin\{(theorem|proposition|lemma|corollary|assumption)\}(?:\[([^\]]*)\])?(.*?)\\end\{\1\}",
           lambda m: thm(m) + "\n\n", s, flags=re.S)
s = re.sub(r"\\begin\{proof\}(?:\[([^\]]*)\])?", lambda m: "\n\n\\noindent " + (m.group(1) or "Proof") + ": ", s)
s = s.replace(r"\end{proof}", r" $\blacksquare$" + "\n\n")

s = re.sub(r"\\ref\{([^}]+)\}", lambda m: aux[m.group(1)], s)


def number_headings(s):
    sub = 0
    app = s.find(r"\appendices")
    app = len(s) if app < 0 else app  # v0.2: no appendices (proofs are in the Supplementary Material)

    def h(m):
        nonlocal sub
        kind, title = m.group(1), m.group(2)
        lab = re.search(r"\\label\{([^}]+)\}", s[m.end():m.end() + 80])
        if kind == "section":
            sub = 0
            num = aux[lab.group(1)]
            if m.start() > app:
                return rf"\section*{{Appendix {num}: {title}}}"
            return rf"\section*{{{num}. {title}}}"
        sub += 1
        return rf"\subsection*{{{chr(64 + sub)}. {title}}}"
    return re.sub(r"\\(section|subsection)\{([^{}]*)\}", h, s)


s = number_headings(s)
s = s.replace(r"\appendices", "")


def mark_float(m):
    env, body = m.group(1), m.group(3)
    label = re.search(r"\\label\{([^}]+)\}", body).group(1)
    wide = "W" if env.endswith("*") else "N"
    if env.startswith("table"):
        tag = f"@@TAB:{aux[label]}:{wide}:M@@"
    else:
        tag = f"@@FIG:{aux[label]}:{wide}@@"
    body = body.replace(r"\caption{", r"\caption{" + tag, 1)
    body = re.sub(r"\\cmidrule(\([lr]+\))?\{[^}]*\}", "", body)
    body = re.sub(r"\\setlength\{\\tabcolsep\}\{[^}]*\}|\\scriptsize|\\footnotesize|\\small|\\addlinespace", "", body)
    note = ""
    mm = re.search(r"\\\\\[2pt\]\\raggedright\s*(.*?)\s*$", body, flags=re.S)
    if mm:
        note = "\n\n@@NOTE@@" + mm.group(1).strip() + "\n\n"
        body = body[:mm.start()]
    return "\\begin{" + env.rstrip("*") + "}[t]" + body + "\\end{" + env.rstrip("*") + "}" + note


s = re.sub(r"\\begin\{(table\*?|figure\*?)\}\[([th])\](.*?)\\end\{\1\}", mark_float, s, flags=re.S)

# display equations: numbered ones get their number in fix_word.py (checked here); align* becomes one unnumbered display
numbers = []


def equations(m):
    env, body, after = m.group(1), m.group(2), m.group(3)
    lab = re.search(r"\\label\{([^}]+)\}", body).group(1)
    numbers.append(aux[lab])
    body = re.sub(r"\\label\{[^}]+\}", "", body).strip()
    cont = "" if re.match(r"[ \t]*\n[ \t]*\n", after) else "@@NOIND@@"
    return "\\[\n" + body + "\n\\]\n" + (cont + after.lstrip(" \t\n") if cont else after)


s = re.sub(r"\\begin\{(equation)\}(.*?)\\end\{\1\}([ \t]*\n(?:[ \t]*\n)?)", equations, s, flags=re.S)
assert numbers == [str(i) for i in range(1, len(numbers) + 1)], numbers
s = re.sub(r"\\begin\{align\*\}(.*?)\\end\{align\*\}\s*",
           lambda m: "\n\n@@NONUM@@\n\n\\[\n\\begin{aligned}" + m.group(1).strip() + "\\end{aligned}\n\\]\n@@NOIND@@", s, flags=re.S)

for bad in (r"\input{", r"\ref{", r"\eqref{", r"\cmidrule", r"\begin{equation}", r"\begin{align}", r"\begin{align*}", r"\pending",
            r"\begin{theorem}", r"\begin{proof}", r"\appendices", r"[label="):
    assert bad not in s, bad
open(out, "w", encoding="utf-8").write(s)
json.dump({"equations": len(numbers)}, open(out + ".json", "w"))
print("flattened", len(s), "numbered equations", len(numbers), "theorem-like", count)
