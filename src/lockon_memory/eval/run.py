"""Run every memory variant on a split and write the report.

    uv run python -m lockon_memory.eval.run              # dev
    uv run python -m lockon_memory.eval.run --split test # once, at the end
"""

import argparse
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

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

class RawHistory:
    """Control: the whole observation history and no memory module. Nothing is verified,
    weighed or retired; every question is answered by reading the raw list."""

    def __init__(self, observations=()):
        self.seen = list(observations)

    def observe(self, **observation):
        self.seen.append(observation)

    def ask(self, entity, attribute):
        values = [f.value for f in self.history(entity, attribute)]
        return SimpleNamespace(value=values[-1] if values else None)

    def history(self, entity, attribute):
        return [SimpleNamespace(value=o["value"], status="raw") for o in self.seen
                if o["entity"] == entity and o["attribute"] == attribute]

    def find(self, **attributes):
        return sorted(e for e in {o["entity"] for o in self.seen}
                      if all(self.ask(e, a).value == v for a, v in attributes.items()))

    def events(self, since):
        last, changes = {}, []
        for o in self.seen:
            if o["attribute"] not in ("location", "presence"):
                continue
            key = (o["entity"], o["attribute"])
            if o["t"] >= since and key in last and last[key] != o["value"]:
                changes.append(SimpleNamespace(entity=o["entity"], kind="moved"))
            last[key] = o["value"]
        return changes


# memory: Memory() arguments; last: only the final N seconds are seen;
# flat: all confidences 1; after: SQL applied to the finished memory.
VARIANTS = {
    "full": {},
    "raw_history": {"raw": True},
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

    memory = RawHistory() if setup.get("raw") else Memory(**setup.get("memory", {}))
    start = perf_counter()
    for observation in observations:
        memory.observe(**observation)
    observe_ms = (perf_counter() - start) * 1000 / len(observations)

    if setup.get("raw"):
        size, believed = len(json.dumps(memory.seen)), []
    else:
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
    if not setup.get("raw"):
        memory.close()

    correct = [int(g == q["answer"]) for g, q in zip(given, episode["questions"])]
    return Result(given, correct, len(believed), false_facts, observe_ms, ask_ms, size)


def blind_probe(episodes):
    """Shortcut probe: answer without looking, with the commonest answer of the OTHER episodes
    to the same question. Returns (right, asked)."""
    def key(q):
        return json.dumps([q["type"], q["ask"]], sort_keys=True)

    right = asked = 0
    for i, episode in enumerate(episodes):
        others = [q for j, e in enumerate(episodes) if j != i for q in e["questions"]]
        for q in episode["questions"]:
            seen = Counter(json.dumps(o["answer"]) for o in others if key(o) == key(q))
            right += bool(seen) and seen.most_common(1)[0][0] == json.dumps(q["answer"])
            asked += 1
    return right, asked


def seed_spread(sets=3):
    """Accuracy over fresh evaluation seeds (nothing is trained, so there are no training seeds)."""
    rows = ["## Evaluation seeds", "",
            f"| variant | mean accuracy | lowest | highest | ({sets} seed sets of dev size) |",
            "|---|---|---|---|---|"]
    made = [[episode_files.make_episode(s, f"seed{k}-{s}-{i}")
             for s in episode_files.SCENARIOS for i in range(episode_files.PER_SCENARIO["dev"])]
            for k in range(sets)]
    for variant in VARIANTS:
        scores = []
        for episodes in made:
            correct = [c for e in episodes for c in run_episode(e, variant).correct]
            scores.append(sum(correct) / len(correct))
        rows.append(f"| {variant} | {sum(scores) / sets:.3f} | {min(scores):.3f} "
                    f"| {max(scores):.3f} | |")
    return "\n".join(rows) + "\n"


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
        false = "-" if {"after", "raw"} & set(VARIANTS[variant]) else \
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

    right, asked = blind_probe(episodes)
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
        f"Shortcut probe (guessing from the other episodes' answers, without looking): "
        f"{right}/{asked} = {right / asked:.3f}.",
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
    if split == "dev":
        text += "\n" + seed_spread()
    out = ROOT / "reports" / f"{split}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
