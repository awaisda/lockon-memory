"""Agreement and Cohen's kappa between a second coder's sheet and Appendix D (audit/codes.csv).

    uv run python -m lockon_memory.kappa sheet.csv --template
    uv run python -m lockon_memory.kappa sheet.csv --coder "name of the person who filled it"

It only prints. Report a figure only for codes the named person produced on their own.
"""

import argparse
import csv
from collections import Counter

from .eval.run import ROOT

ITEMS = ["C2a", "C2b", "C2", "C3", "C4", "C5", "C6", "FC", "MT", "C7"]


def kappa(a, b):
    """(observed agreement, kappa); kappa is None when both coders use one same category only."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    chance = sum(ca[v] * cb[v] for v in ca) / n / n
    return observed, None if chance == 1 else (observed - chance) / (1 - chance)


def compare(codes, sheet):
    """Per item (filled cells, agreement, kappa) and the list of disagreements."""
    unknown = sorted({r["method"] for r in sheet} - set(codes))
    if unknown:
        raise ValueError(f"not in Appendix D: {unknown}")
    results, differ = {}, []
    for item in ITEMS:
        pairs = [(r["method"], r[item].strip(), codes[r["method"]][item])
                 for r in sheet if (r.get(item) or "").strip()]
        if pairs:
            results[item] = (len(pairs), *kappa([p[1] for p in pairs], [p[2] for p in pairs]))
            differ += [(method, item, theirs, paper) for method, theirs, paper in pairs if theirs != paper]
    return results, differ


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet")
    parser.add_argument("--template", action="store_true", help="write an empty sheet instead")
    parser.add_argument("--coder")
    args = parser.parse_args()
    with open(ROOT / "audit" / "codes.csv", encoding="utf-8", newline="") as f:
        codes = {r["method"]: r for r in csv.DictReader(f)}
    if args.template:
        with open(args.sheet, "x", encoding="utf-8", newline="") as f:  # never overwrite a filled sheet
            writer = csv.writer(f)
            writer.writerow(["method", *ITEMS])
            writer.writerows([method] for method in codes)
        return
    if not args.coder:
        parser.error("--coder is required: say who filled the sheet")
    with open(args.sheet, encoding="utf-8-sig", newline="") as f:
        results, differ = compare(codes, list(csv.DictReader(f)))
    if not results:
        raise SystemExit("The sheet is empty: nothing to compare.")
    print(f"Second coder: {args.coder}")
    print(f"{'item':5} {'n':>3} {'agree':>7} {'kappa':>6}")
    for item, (n, observed, k) in results.items():
        print(f"{item:5} {n:3} {100 * observed:6.1f}% {'n/a' if k is None else format(k, '6.2f')}")
    print(f"{len(differ)} disagreements (method, item, second coder, paper):")
    for row in differ:
        print("  " + " | ".join(row))


if __name__ == "__main__":
    main()
