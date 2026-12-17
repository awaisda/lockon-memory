"""LockOn experiments, written to CSV. Definitions: docs/protocol_lockon.md.

    uv run python -m lockon_memory.eval.experiments               # synthetic dev, length, clips
    uv run python -m lockon_memory.eval.experiments --tag p1      # only clips recorded with --tag p1

The synthetic test split is never used here.
"""

import argparse
import csv
import random
from statistics import median

from ..audit import mdd, newcombe, wilson
from ..memory.store import Memory
from . import clips, run
from . import episodes as episode_files
from .stats import mcnemar_exact

VARIANTS = ("full", "raw_history", "current_frame", "last_10", "masked", "altered",
            "no_verification", "shuffled", "shuffled_raw")
BASE = {"shuffled": "full", "shuffled_raw": "raw_history"}  # same variant, frames reordered
PROBED = ("full", "raw_history", "no_verification")
# shortcut: the store has no index on t, so writing grows with history; add one before going longer
LENGTHS = (90, 900, 3600)


def shuffled(episode, seed=24):
    """The same frames in a random order; the timestamps stay where they were."""
    frames = {}
    for o in episode["observations"]:
        frames.setdefault(o["t"], []).append(o)
    order = list(frames.values())
    random.Random(f"{seed}-{episode['id']}").shuffle(order)
    return {**episode, "observations": [{**o, "t": t} for t, frame in zip(frames, order) for o in frame]}


def errors(episode, answers):
    """Counts of the error types for one episode's answers."""
    final = {q["ask"]["entity"]: q["answer"] for q in episode["questions"] if q["type"] == "location"}
    n = dict.fromkeys(("unknown", "false_memory", "stale_memory", "other_wrong", "swaps", "swap_asked"), 0)
    for q, given in zip(episode["questions"], answers):
        kind, truth, entity = q["type"], q["answer"], q["ask"].get("entity")
        if kind == "location":
            others = {place for e, place in final.items() if e != entity and place != truth}
            n["swap_asked"] += bool(others)
            n["swaps"] += given in others
        if given == truth:
            continue
        if given is None:
            n["unknown"] += 1
        elif kind in ("location", "presence"):  # once true, or never true
            ever = episode["world"].get(entity, {}).get(kind, [])
            n["stale_memory" if given in ever else "false_memory"] += 1
        else:
            n["false_memory" if kind == "unseen" else "other_wrong"] += 1
    return n


def correction_probe(episode, variant):
    """After the episode, feed wrong then right readings of each present object's place.
    Returns (objects probed, right after one wrong glimpse, right after 3 wrong then 3 right)."""
    probed = resisted = recovered = 0
    for q in episode["questions"]:
        if q["type"] != "location":
            continue
        entity, truth = q["ask"]["entity"], q["answer"]
        if not any(p["type"] == "presence" and p["ask"] == q["ask"] and p["answer"] == "present"
                   for p in episode["questions"]):
            continue
        wrong = next(v for v in ("left", "center", "right") if v != truth)
        setup = run.VARIANTS[variant]
        memory = run.RawHistory() if setup.get("raw") else Memory(**setup.get("memory", {}))
        for o in episode["observations"]:
            memory.observe(**o)
        t = episode["observations"][-1]["t"]

        def see(value):
            nonlocal t
            t += 0.5
            memory.observe(entity=entity, attribute="location", value=value, t=t, source="vision",
                           confidence=0.9, evidence=f"probe-{t}-{entity}")

        see(wrong)
        resisted += memory.ask(entity, "location").value == truth
        see(wrong)
        see(wrong)
        for _ in range(3):
            see(truth)
        recovered += memory.ask(entity, "location").value == truth
        probed += 1
    return probed, resisted, recovered


def rows_for(data, subset, episodes, kind=None):
    """One CSV row per variant; `kind` restricts the questions to one type."""
    done, rows = {}, []
    for variant in VARIANTS:
        used = [shuffled(e) for e in episodes] if variant in BASE else episodes
        results = [run.run_episode(e, BASE.get(variant, variant)) for e in used]
        counts, correct = {}, []
        for episode, result in zip(used, results):
            asked = [(q, a) for q, a in zip(episode["questions"], result.answers)
                     if kind in (None, q["type"])]
            picked = {**episode, "questions": [q for q, _ in asked]}
            for key, value in errors(picked, [a for _, a in asked]).items():
                counts[key] = counts.get(key, 0) + value
            correct += [int(a == q["answer"]) for q, a in asked]
        done[variant] = correct
        n, k = len(correct), sum(correct)
        low, high = wilson(k, n)
        row = {"data": data, "subset": subset, "variant": variant, "episodes": len(episodes),
               "questions": n, "correct": k, "accuracy": f"{k / n:.4f}",
               "wilson_low": f"{low:.4f}", "wilson_high": f"{high:.4f}",
               "mdd": f"{mdd(k / n, n, n):.4f}" if 0 < k < n else "", **counts}
        if variant != "full":
            full = done["full"]
            low, high = newcombe(sum(full) / n, n, k / n, n)
            only_full = sum(a and not b for a, b in zip(full, correct))
            only_other = sum(b and not a for a, b in zip(full, correct))
            row |= {"full_minus_this": f"{(sum(full) - k) / n:.4f}",
                    "newcombe_low": f"{low:.4f}", "newcombe_high": f"{high:.4f}",
                    "only_full_right": only_full, "only_this_right": only_other,
                    "mcnemar_p": f"{mcnemar_exact(only_full, only_other):.4g}"}
        if kind is None:  # cost and correction are properties of whole episodes
            row |= {"ms_per_observation": f"{median(r.observe_ms for r in results):.4f}",
                    "ms_per_question": f"{median(r.ask_ms for r in results):.4f}",
                    "memory_kb": f"{median(r.bytes for r in results) / 1024:.1f}"}
            if variant in PROBED:
                probes = [correction_probe(e, variant) for e in episodes]
                probed, resisted, recovered = map(sum, zip(*probes))
                row |= {"probed_objects": probed, "right_after_wrong_glimpse": resisted,
                        "recovered_after_correction": recovered}
        rows.append(row)
    if kind is None:
        right, asked = run.blind_probe(episodes)
        low, high = wilson(right, asked)
        rows.append({"data": data, "subset": subset, "variant": "blind_probe", "episodes": len(episodes),
                     "questions": asked, "correct": right, "accuracy": f"{right / asked:.4f}",
                     "wilson_low": f"{low:.4f}", "wilson_high": f"{high:.4f}"})
    return rows


def experiments(data, episodes):
    rows = rows_for(data, "all", episodes) + rows_for(data, "counting", episodes, kind="count")
    twins = [e for e in episodes if e["scenario"].split("/")[0] == "twins"]
    if twins:
        rows += rows_for(data, "twins", twins)
    return rows


def length_rows(lengths=LENGTHS, repeats=3):
    """Longer sequences of the same stories: accuracy, latency and memory size."""
    rows, usual = [], episode_files.FRAMES
    try:
        for frames in lengths:
            episode_files.FRAMES = frames
            made = [episode_files.make_episode(s, f"len-{s}") for s in episode_files.SCENARIOS]
            for variant in ("full", "raw_history"):
                times = repeats if frames <= 900 else 1
                runs = [run.run_episode(e, variant) for _ in range(times) for e in made]
                correct = [c for r in runs[:len(made)] for c in r.correct]
                rows.append({
                    "frames": frames, "variant": variant, "episodes": len(made),
                    "observations_median": median(len(e["observations"]) for e in made),
                    "accuracy": f"{sum(correct) / len(correct):.4f}",
                    "ms_per_observation": f"{median(r.observe_ms for r in runs):.4f}",
                    "ms_per_question": f"{median(r.ask_ms for r in runs):.4f}",
                    "memory_kb": f"{median(r.bytes for r in runs) / 1024:.1f}"})
    finally:
        episode_files.FRAMES = usual
    return rows


def write(name, rows):
    path = run.ROOT / "reports" / name
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved: {path} ({len(rows)} rows)")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", help="use only clips recorded with this --tag")
    tag = parser.parse_args().tag
    write("lockon_synthetic_dev.csv", experiments("synthetic_dev", episode_files.make_split("dev")))
    write("lockon_length.csv", length_rows())
    episodes = clips.load_clips(run.ROOT / "data" / "clips")
    if tag:
        episodes = [e for e in episodes if tag in e["scenario"].split("/")[1:]]
    if episodes:
        write(f"lockon_clips{'_' + tag if tag else ''}.csv", experiments("recorded_clips", episodes))
    else:
        print("No usable clips; clip CSV not written.")


if __name__ == "__main__":
    main()
