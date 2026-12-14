"""Run every memory variant on a split and write the report.

    uv run python -m lockon_memory.eval.run              # dev
    uv run python -m lockon_memory.eval.run --split test # once, at the end
"""

import argparse
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from ..memory.store import Memory
from . import episodes as episode_files
from .stats import bootstrap_ci, mcnemar_exact

ROOT = Path(__file__).resolve().parents[3]

MASK = "DELETE FROM facts; DELETE FROM events;"
ALTER = """UPDATE facts SET value = CASE attribute
    WHEN 'location' THEN CASE value WHEN 'left' THEN 'center' WHEN 'center' THEN 'right'
                                    WHEN 'right' THEN 'shelf' ELSE 'left' END
    WHEN 'presence' THEN CASE value WHEN 'present' THEN 'absent' ELSE 'present' END
    ELSE value || '-x' END;"""
NEWEST_ONLY = """DELETE FROM facts WHERE id NOT IN (SELECT id FROM facts ORDER BY id DESC LIMIT 5);
    DELETE FROM events WHERE fact_id NOT IN (SELECT id FROM facts);"""

# memory: Memory() arguments; last: only the final N seconds are seen;
# flat: all confidences 1; after: SQL applied to the finished memory.
VARIANTS = {
    "full": {},
    "current_frame": {"last": 1, "memory": {"min_observations": 1}},
    "last_10": {"last": 10},
    "masked": {"after": MASK},
    "altered": {"after": ALTER},
    "no_verification": {"memory": {"min_observations": 1}},
    "no_confidence": {"flat": True},
    "no_contradiction": {"memory": {"contradiction": False}},
    "no_retrieval": {"after": NEWEST_ONLY},
}


@dataclass
class Result:
    answers: list
    correct: list
    facts: int  # memories that were believed at some point
    false_facts: int  # of those, never true in the world
    observe_ms: float
    ask_ms: float
    bytes: int


def answer(memory, kind, ask):
    """Rule-based reader of the memory. None means "nahi pata"."""
    if not memory.find():
        return None
    if kind == "count":
        return sum(memory.ask(e, "presence").value == "present" for e in memory.find(**ask))
    if kind == "changed":
        return sorted({e.entity for e in memory.events(since=ask["since"])
                       if e.kind in ("moved", "disappeared", "returned")})
    if kind == "order":
        values = [f.value for f in memory.history(ask["entity"], "location")
                  if f.status != "rejected"]
        return [v for i, v in enumerate(values) if i == 0 or v != values[i - 1]] or None
    attribute = {"heard": "name", "read": "text", "unseen": "location"}.get(kind, kind)
    return memory.ask(ask["entity"], attribute).value


def run_episode(episode, variant):
    setup = VARIANTS[variant]
    observations = episode["observations"]
    if "last" in setup:
        end = observations[-1]["t"]
        observations = [o for o in observations if o["t"] > end - setup["last"]]
    if setup.get("flat"):
        observations = [{**o, "confidence": 1.0} for o in observations]

    memory = Memory(**setup.get("memory", {}))
    start = perf_counter()
    for observation in observations:
        memory.observe(**observation)
    observe_ms = (perf_counter() - start) * 1000 / len(observations)

    size = memory.db.execute("PRAGMA page_count").fetchone()[0] \
        * memory.db.execute("PRAGMA page_size").fetchone()[0]
    believed = memory.db.execute(
        "SELECT entity, attribute, value FROM facts WHERE status!='rejected'").fetchall()
    # unknown entity: every fact is false; an attribute set to None was not annotated
    truths = [(v, episode["world"].get(e, {}).get(a, [])) for e, a, v in believed]
    false_facts = sum(t is not None and v not in t for v, t in truths)

    if "after" in setup:
        memory.db.executescript(setup["after"])
    start = perf_counter()
    given = [answer(memory, q["type"], q["ask"]) for q in episode["questions"]]
    ask_ms = (perf_counter() - start) * 1000 / len(given)
    memory.close()

    correct = [int(g == q["answer"]) for g, q in zip(given, episode["questions"])]
    return Result(given, correct, len(believed), false_facts, observe_ms, ask_ms, size)


def report(episodes, split, about="synthetic episodes, not evidence about real perception"):
    results = {v: [run_episode(e, v) for e in episodes] for v in VARIANTS}
    types = [q["type"] for e in episodes for q in e["questions"]]
    truth = [q["answer"] for e in episodes for q in e["questions"]]

    def flat(variant, field):
        return [x for r in results[variant] for x in getattr(r, field)]

    def mean(values):
        values = list(values)
        return sum(values) / len(values)

    full_answers, full_correct = flat("full", "answers"), flat("full", "correct")
    main, paired = [], []
    for variant, rs in results.items():
        given, correct = flat(variant, "answers"), flat(variant, "correct")
        low, high = bootstrap_ci([r.correct for r in rs])
        answered = [g != f for g, f in zip(given, full_answers) if f is not None]
        facts = sum(r.facts for r in rs)
        false = "-" if "after" in VARIANTS[variant] else \
            f"{sum(r.false_facts for r in rs)}/{facts}"
        main.append(
            f"| {variant} | {mean(correct):.3f} [{low:.3f}, {high:.3f}] "
            f"| {mean(g is not None and not c for g, c in zip(given, correct)):.3f} "
            f"| {mean(g is None for g in given):.3f} | {false} "
            f"| {mean(answered) if answered else 0:.3f} "
            f"| {mean(r.observe_ms for r in rs):.2f} | {mean(r.ask_ms for r in rs):.2f} "
            f"| {mean(r.bytes for r in rs) / 1024:.0f} |")
        if variant != "full":
            only_full = sum(f and not c for f, c in zip(full_correct, correct))
            only_other = sum(c and not f for f, c in zip(full_correct, correct))
            differences = [[f - c for f, c in zip(a.correct, b.correct)]
                           for a, b in zip(results["full"], rs)]
            low, high = bootstrap_ci(differences)
            paired.append(
                f"| {variant} | {mean(full_correct) - mean(correct):+.3f} "
                f"[{low:+.3f}, {high:+.3f}] | {only_full} | {only_other} "
                f"| {mcnemar_exact(only_full, only_other):.2g} |")

    kinds = sorted(set(types))
    by_type = [
        f"| {v} | " + " | ".join(
            f"{mean(c for c, t in zip(flat(v, 'correct'), types) if t == kind):.2f}"
            for kind in kinds) + " |"
        for v in results]

    return "\n".join([
        f"# Memory evaluation: {split} split",
        "",
        f"{len(episodes)} {about}; {len(truth)} questions. Definitions: docs/phase_2.md.",
        f"Questions whose true answer is \"unknown\": {sum(a is None for a in truth)}.",
        "",
        "| variant | accuracy [95% CI] | wrong | unknown | false facts | differs from full "
        "| ms/observation | ms/question | KB |",
        "|---|---|---|---|---|---|---|---|---|",
        *main,
        "",
        "## Full memory minus each variant (paired)",
        "",
        "| variant | accuracy difference [95% CI] | only full right | only variant right "
        "| McNemar p |",
        "|---|---|---|---|---|",
        *paired,
        "",
        "## Accuracy by question type",
        "",
        "| variant | " + " | ".join(f"{k} ({types.count(k)})" for k in kinds) + " |",
        "|---" * (len(kinds) + 1) + "|",
        *by_type,
        "",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    split = parser.parse_args().split
    path = ROOT / "episodes" / f"{split}.jsonl"
    if not path.exists():
        episode_files.save(episode_files.make_split(split), path)
    text = report(episode_files.load(path), split)
    out = ROOT / "reports" / f"{split}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
