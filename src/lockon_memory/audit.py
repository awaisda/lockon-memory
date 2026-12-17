"""Recompute the review's tables from its own appendices and list what does not match.

    uv run python -m lockon_memory.audit REVIEW_PAPER_v24.docx

Writes reports/audit.md, reports/tables_6_7_draft.md and audit/*.csv. The paper is only read, and
the CSVs are copies of its appendices: regenerate them, do not edit them.
"""

import csv
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from math import sqrt
from pathlib import Path
from statistics import median

from .eval.run import ROOT

Z = 1.96
PERIPHERAL = ("SkillMemo", "EvoVLA")  # the two studies Table 7 leaves out
TESTS = {
    "Three or more seeds, any type": lambda c: c["C2a"] == "Y",
    "Variance measure": lambda c: c["C2b"] == "Y",
    "Seeds and variance, same evaluation": lambda c: c["C2"] == "Y",
    "Trial count stated": lambda c: c["C3"] == "Y",
    "Copies at least one baseline": lambda c: c["C4"] in ("A", "Mixed"),
    "Longer-history control": lambda c: c["C5"] == "Y",
    "Own failures described": lambda c: c["C6"] == "Y",
    "Memory test with success reported": lambda c: c["MT"] == "Y",
    "Code or project link": lambda c: c["C7"] in ("repo", "page"),  # Appendix C: anon is not a link
}
TABLE_6 = {"Papers": None, "Trial count stated": "Trial count stated",
           "Three or more seeds": "Three or more seeds, any type",
           "Variance measure": "Variance measure",
           "Seeds and variance, same evaluation": "Seeds and variance, same evaluation",
           "Code or project link": "Code or project link"}


def wilson(k, n):
    p = k / n
    half = Z * sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    low, high = p + Z * Z / (2 * n) - half, p + Z * Z / (2 * n) + half
    return low / (1 + Z * Z / n), high / (1 + Z * Z / n)


def newcombe(p1, n1, p2, n2):
    """95% interval of p1 - p2 (Newcombe's hybrid score method)."""
    l1, u1 = wilson(p1 * n1, n1)
    l2, u2 = wilson(p2 * n2, n2)
    d = p1 - p2
    return d - sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def mdd(baseline, n1, n2):
    return Z * sqrt(baseline * (1 - baseline) * (1 / n1 + 1 / n2))


def table(text, start):
    """Rows (header first) of the first markdown table after the line starting with `start`."""
    rows = []
    for line in text[re.search("^" + re.escape(start), text, re.M).start():].splitlines()[1:]:
        if line.startswith("|"):
            cells = [c.strip().strip("*").strip() for c in line.strip("|").split("|")]
            if set("".join(cells)) - set("- "):
                rows.append(cells)
        elif rows:
            break
    return rows


def name(cell):
    return re.sub(r"\s*\[\d+\]", "", cell).strip()


def proportion(k, n):
    low, high = wilson(k, n)
    return f"{k} of {n} ({100 * k / n:.1f}%, {100 * low:.1f} to {100 * high:.1f})"


def check(text):
    """Returns (rows of (table, item, paper says, recomputed), codes, comparisons)."""
    header, *body = table(text, "# Appendix D:")
    codes = {name(r[0]): dict(zip(header[1:], r[1:])) for r in body}
    header, *body = table(text, "# Appendix E:")
    design = {name(r[0]): dict(zip(header[1:], r[1:])) for r in body}
    found = []

    def compare(where, item, paper, ours):
        found.append((where, item, str(paper), str(ours)))

    missing = sorted(set(codes) ^ set(design))
    compare("Appendix D/E", "methods present in only one", "[]", missing)

    for item, paper_all, paper_without in table(text, "**Table 7.**")[1:]:
        if item not in TESTS:
            compare("Table 7", item, paper_all, "cannot recompute: not coded in Appendix D")
            continue
        for label, paper, rows in (
                ("all", paper_all, list(codes.values())),
                ("without two", paper_without,
                 [c for n, c in codes.items() if n not in PERIPHERAL])):
            # the paper drops one method from the history control without marking it
            n = len(rows) - (item == "Longer-history control")
            compare("Table 7", f"{item} ({label})", paper, proportion(sum(map(TESTS[item], rows)), n))

    families = by_family(codes, design)
    for item, *cells in table(text, "**Table 6.**")[1:]:
        for family, paper in zip(("M1", "M2"), cells):
            rows = families[family]
            k = len(rows) if TABLE_6[item] is None else sum(map(TESTS[TABLE_6[item]], rows))
            ours = str(k) if TABLE_6[item] is None else f"{k} ({100 * k / len(rows):.0f}%)"
            compare("Table 6", f"{item} {family}", paper, ours)

    origin = Counter(c["C4"] for c in codes.values())
    labels = {"All produced by the authors": "R", "Mixed: some copied, some re-run": "Mixed",
              "All copied": "A", "Unclear": "Unclear", "Not stated": "Not-stated"}
    for item, paper in table(text, "**Table 5.**")[1:]:
        compare("Table 5", item, paper, origin[labels[item]])

    axes = {"Stored": ("Stored", {"raw observations or actions": "raw",
                                  "compressed features or states": "compressed",
                                  "language, text or code": "symbolic",
                                  "object or spatial structure": "structured"}),
            "Read": ("Read", {"whole history in context": "whole history",
                              "attention": "attention", "retrieval or selection": "retrieval",
                              "recurrent state": "recurrence", "injected as input text": "prompt",
                              "external planner or agent reasoning": "planner"}),
            "Updated": ("Updated", {"every step": "every step", "on events or keyframes": "event",
                                    "by consolidation or eviction": "consolidation",
                                    "recurrently": "recurrent",
                                    "written once, offline": "written once"})}
    for item, *cells in table(text, "**Table 3.**")[1:]:
        axis, option = item.split(": ", 1)
        column, words = axes[axis]
        counts = [sum(words[option] in [v.strip() for v in d[column].split(",")]
                      for d in design.values() if d["Family"] in family)
                  for family in (("M1",), ("M2",), ("M1", "M2"))]
        for family, paper, ours in zip(("M1", "M2", "All"), cells, counts):
            compare("Table 3", f"{item} {family}", paper, ours)

    header, *body = table(text, "# Appendix F:")
    comparisons = []
    for paper_name, bench, method, baseline, n, interval, printed_mdd in body:
        m, b = float(method) / 100, float(baseline.split()[0]) / 100
        n1, n2 = (int(x) for x in n.split("/"))
        low, high = newcombe(m, n1, b, n2)
        gain, limit = 100 * (m - b), 100 * mdd(b, n1, n2)
        shown = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", interval)]
        ours = [gain, 100 * low, 100 * high]
        label = f"{name(paper_name)} on {bench}"
        if max(abs(x - y) for x, y in zip(shown, ours)) > 0.15:
            compare("Appendix F", label + " interval", interval,
                    f"{ours[0]:.1f} ({ours[1]:.1f} to {ours[2]:.1f})")
        if abs(float(printed_mdd) - limit) > 0.15:
            compare("Appendix F", label + " MDD", printed_mdd, f"{limit:.1f}")
        comparisons.append({"paper": name(paper_name), "benchmark": bench, "method_pct": method,
                            "baseline": baseline, "n": n, "gain": round(gain, 1),
                            "smaller_n": min(n1, n2), "above_mdd": gain > limit, "above_zero": low > 0})

    def summary(rows):
        gains = [c["gain"] for c in rows]
        spread = f"{min(gains)}" if len(rows) == 1 else f"{min(gains)} to {max(gains)}"
        return [str(len(rows)), f"{median(gains):.1f}", spread,
                f"{sum(c['above_mdd'] for c in rows)} of {len(rows)}"]

    for bench, *paper in table(text, "**Table 4.**")[1:]:
        rows = [c for c in comparisons if bench == "All" or c["benchmark"] == bench
                or (bench == "Real robot" and c["benchmark"].lower().startswith("real"))]
        ours = summary(rows) if rows else ["0 rows"]
        for column, a, b in zip(("comparisons", "median", "range", "above MDD"), paper, ours):
            compare("Table 4", f"{bench} {column}", a, b)

    compare("Section 7", "intervals above zero", 56, sum(c["above_zero"] for c in comparisons))
    for row in claims(text, codes, design):
        compare(*row)
    return found, codes, comparisons


def by_family(codes, design):
    return {f: [codes[n] for n in codes if design.get(n, {}).get("Family") == f] for f in ("M1", "M2")}


def claims(text, codes, design):
    """The same counts where the abstract and the running text state them: (where, item, paper, ours)."""
    rows, total = list(codes.values()), len(codes)

    def k(item):
        return sum(map(TESTS[item], rows))

    def shares(count):
        low, high = wilson(count, total)
        return [count, f"{100 * count / total:.1f}", f"{100 * low:.1f}", f"{100 * high:.1f}"]

    def full(item):
        return shares(k(item))

    families = by_family(codes, design)
    sizes = [total, len(families["M1"]), len(families["M2"])]
    joint = Counter((c["C2"] == "Y") + (c["C3"] == "Y") + (c["C4"] == "R") + (c["C5"] == "Y") for c in rows)
    n_history = total - 1  # the paper drops one method without marking it
    ci = r"(\d+) \((\d+\.\d)%, 95% CI (\d+\.\d) to (\d+\.\d)\)"
    in_ci = r"(\d+) methods \((\d+\.\d)%, 95% CI (\d+\.\d) to (\d+\.\d)\)"
    both = "Seeds and variance, same evaluation"
    wanted = [
        ("Abstract", "seeds with variance", ci + " report three or more seeds of any kind", full(both)),
        ("Abstract", "copied baselines, history control",
         r"(\d+) of (\d+) copy at least one baseline number from another paper, and a control that gives "
         r"the same backbone a longer raw history appears in (\d+) of (\d+)",
         [k("Copies at least one baseline"), total, k("Longer-history control"), n_history]),
        ("Section 5", "family sizes", r"all (\d+) methods, of which (\d+) are M1 and (\d+) M2", sizes),
        ("Section 8", "three or more seeds", r"Of \d+ methods, " + ci + " state at least three seeds",
         full("Three or more seeds, any type")),
        ("Section 8", "variance measure", "variance measure appears in " + in_ci, full("Variance measure")),
        ("Section 8", "seeds with variance", ci + " report seeds and variance", full(both)),
        ("Section 8", "trial count", "trial count is stated in " + in_ci, full("Trial count stated")),
        ("Section 8", "copied baselines", ci + " copy at least one baseline",
         full("Copies at least one baseline")),
        ("Section 8", "own failures", "described by " + in_ci, full("Own failures described")),
        ("Section 8", "five or more failures sorted", "but only " + ci + " sort five or more",
         shares(sum(c["FC"] == "Y" for c in rows))),
        ("Section 8", "code link", "link appears in " + in_ci + r", (\d+) of them a repository",
         full("Code or project link") + [sum(c["C7"] == "repo" for c in rows)]),
        ("Section 8", "joint reporting: three, two, one, none",
         r"(\d+) report three, (\d+) two, (\d+) one and (\d+) none", [joint[i] for i in (3, 2, 1, 0)]),
        ("Section 8", "RQ4 history control", r"run a matched control \((\d+) of (\d+)\)",
         [k("Longer-history control"), n_history]),
    ]
    out = []
    for where, item, pattern, ours in wanted:
        match = re.search(pattern, text)
        out.append((where, item, " ".join(match.groups()) if match else "sentence not found",
                    " ".join(str(x) for x in ours)))
    return out


def definitions(text, codes, design):
    """Places where Appendix A, D or E disagree with their own legend or with each other."""
    notes = [f"Appendix D {column} values present: {dict(Counter(c[column] for c in codes.values()))}"
             for column in ("C2a", "C5")]
    _, *body = table(text, "# Appendix A:")
    kinds = {name(r[1]): r[3] for r in body}
    notes.append(f"Appendix A types: {dict(Counter(kinds.values()))}, total {len(kinds)}")
    differ = sorted(n for n, d in design.items() if kinds.get(n) != d["Family"])
    notes.append(f"Appendix A type differs from Appendix E family (or name differs): {differ}")
    return notes


def draft(text, codes, design):
    """Tables 6 and 7 recomputed, as a separate file for the author to approve."""
    rows = list(codes.values())
    kept = [c for n, c in codes.items() if n not in PERIPHERAL]
    out = ["# DRAFT: Tables 6 and 7 recomputed from Appendix D (the paper is not changed)", "",
           "Generated by lockon_memory.audit. A cell marked * differs from the paper.",
           "Numbers follow Appendix D; whether each code is right was not checked here.", "",
           "**Table 6.** Reporting by design family.", "",
           "| Item | M1, memory inside the policy | M2, memory around the policy | M2 minus M1, 95% interval |",
           "| --- | --- | --- | --- |"]
    families = by_family(codes, design)
    for item, *paper in table(text, "**Table 6.**")[1:]:
        cells, shares = [], []
        for family, old in zip(("M1", "M2"), paper):
            group = families[family]
            k = len(group) if TABLE_6[item] is None else sum(map(TESTS[TABLE_6[item]], group))
            new = str(k) if TABLE_6[item] is None else f"{k} ({100 * k / len(group):.0f}%)"
            cells.append(new + ("" if same(old, new) else " *"))
            shares.append((k / len(group), len(group)))
        interval = ""
        if TABLE_6[item] is not None:
            low, high = newcombe(*shares[1], *shares[0])
            interval = f"{100 * low:.1f} to {100 * high:.1f}"
        out.append(f"| {item} | {cells[0]} | {cells[1]} | {interval} |")
    out += ["", "The last column is a check for the sentence under Table 6; it is not part of the table.", "",
            "**Table 7.** Sensitivity of the main proportions to two peripheral studies "
            "(Wilson 95% intervals).", "",
            "| Item | All methods | Without the two studies |", "| --- | --- | --- |"]
    for item, *paper in table(text, "**Table 7.**")[1:]:
        if item not in TESTS:
            out.append(f"| {item} [FAISLA 1] | {paper[0]} | {paper[1]} |")
            continue
        cells = []
        for old, group in zip(paper, (rows, kept)):
            new = proportion(sum(map(TESTS[item], group)), len(group) - (item == "Longer-history control"))
            cells.append(new + ("" if same(old, new) else " *"))
        mark = " [FAISLA 2]" if item == "Longer-history control" else ""
        out.append(f"| {item}{mark} | {cells[0]} | {cells[1]} |")
    out += ["", "## Faislay (author ke)", "",
            "**FAISLA 1, C2a.** Appendix D's legend gives T / U / eval / N, but the column holds only Y and N, "
            "so the training-seeds row cannot be recomputed. The row is copied unchanged from the paper "
            "(Section 8 names ActMem-VLA and EvoVLA). Either recode C2a as T / U / eval / N from the source "
            "papers, or change the legend to Y / N and keep the two training-seed papers as a stated note.", "",
            "**FAISLA 2, C5.** The paper uses 78 as the denominator (abstract, Section 8, Figure 2), but no "
            "method in Appendix D is coded NA. Either mark the not-applicable method NA and give the reason, "
            "or use 79. The draft keeps 78.", ""]
    history = [sum(map(TESTS["Longer-history control"], g)) for g in (rows, kept)]
    out += ["If FAISLA 2 is 79: the history control becomes " + proportion(history[0], len(rows))
            + " (all) and " + proportion(history[1], len(kept)) + " (without the two); the abstract, Section 8 "
            "(twice) and Figure 2 change with it.", ""]
    bad = [r for r in claims(text, codes, design) if not same(r[2], r[3])]
    out += ["## Sentences in the text that differ", ""]
    out += [f"- {where}, {item}: the paper says {paper}; recomputed {ours}." for where, item, paper, ours in bad]
    out += ["- none" if not bad else "", ""]
    return "\n".join(out)


def read(path):
    """The paper as markdown; a .docx is converted with the installed markitdown."""
    if not path.lower().endswith(".docx"):
        return Path(path).read_text(encoding="utf-8")
    tool = shutil.which("markitdown") or str(Path.home() / ".local/mdenv/Scripts/markitdown.exe")
    done = subprocess.run([tool, path], capture_output=True, check=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return done.stdout.replace("\r\n", "\n")


def same(paper, ours):
    """Compare numbers only: the paper writes 24.7 to 45.2 where we print the same figures."""
    def numbers(value):
        return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", value)]

    return numbers(paper) == numbers(ours) and ("cannot" not in ours)


def main():
    text = read(sys.argv[1])
    found, codes, comparisons = check(text)
    bad = [f for f in found if not same(f[2], f[3])]
    lines = ["# Audit of the review's numbers", "",
             f"{len(found)} values checked against Appendices D, E and F; {len(bad)} do not match.",
             "This checks arithmetic and consistency only, not whether each code is right.", "",
             "| table | item | paper says | recomputed |", "|---|---|---|---|",
             *("| " + " | ".join(f) + " |" for f in bad)]
    header, *body = table(text, "# Appendix E:")
    design = {name(r[0]): dict(zip(header[1:], r[1:])) for r in body}
    matched = Counter(f[0] for f in found if same(f[2], f[3]))
    lines += ["", "## Matching values, by place", "", "| place | matching |", "|---|---|",
              *(f"| {where} | {count} |" for where, count in sorted(matched.items())),
              "", "## Definitions", "", *(f"- {n}" for n in definitions(text, codes, design)),
              "", "## Figure 2, recomputed", "",
              "Figure 2 is an image, so the script cannot read it: compare these by eye.", "",
              "| item | recomputed |", "|---|---|",
              *(f"| {item} | {proportion(sum(map(test, codes.values())), len(codes) - (item == 'Longer-history control'))} |"
                for item, test in TESTS.items())]
    (ROOT / "audit").mkdir(exist_ok=True)
    (ROOT / "reports" / "tables_6_7_draft.md").write_text(draft(text, codes, design), encoding="utf-8")
    (ROOT / "reports" / "audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    header_a, *body_a = table(text, "# Appendix A:")
    for file, rows in (("papers.csv", [dict(zip(header_a, r)) for r in body_a]),
                       ("codes.csv", [{"method": n, **c} for n, c in codes.items()]),
                       ("design.csv", [{"method": n, **d} for n, d in design.items()]),
                       ("comparisons.csv", comparisons)):
        with open(ROOT / "audit" / file, "w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
