"""Evaluation harness: statistics, episodes, answering, report."""

import hashlib
import json

import pytest

from lockon_memory.eval import episodes, run, stats
from lockon_memory.memory.store import Memory


def test_mcnemar_matches_hand_computed_values():
    assert stats.mcnemar_exact(0, 0) == 1.0
    assert stats.mcnemar_exact(5, 5) == 1.0
    assert stats.mcnemar_exact(1, 9) == pytest.approx(22 / 1024)  # 2*(C(10,0)+C(10,1))/2^10
    assert stats.mcnemar_exact(9, 1) == stats.mcnemar_exact(1, 9)
    assert stats.mcnemar_exact(0, 6) == pytest.approx(2 / 64)


def test_bootstrap_resamples_whole_episodes():
    assert stats.bootstrap_ci([[1, 1], [1]]) == (1.0, 1.0)
    low, high = stats.bootstrap_ci([[1] * 10, [0] * 10])
    assert (low, high) == (0.0, 1.0)  # two clusters: either one may be drawn twice


def test_generator_is_reproducible_and_complete():
    first, again = episodes.make_split("dev"), episodes.make_split("dev")
    assert first == again
    assert len(first) == 5 * len(episodes.SCENARIOS)
    assert first != episodes.make_split("test")[: len(first)]
    types = {q["type"] for e in first for q in e["questions"]}
    assert types == {"location", "presence", "order", "count", "changed",
                     "heard", "read", "unseen"}


def test_every_generated_episode_loads_into_memory():
    for episode in episodes.make_split("dev"):
        memory = Memory()
        for observation in episode["observations"]:
            memory.observe(**observation)  # raises if out of order or malformed
        memory.close()


def test_saved_episodes_read_back(tmp_path):
    made = episodes.make_split("dev")[:3]
    path = tmp_path / "e.jsonl"
    episodes.save(made, path)
    assert episodes.load(path) == made


def episode():
    """Clean hand-written episode with known answers."""
    observations = []

    def see(t, entity, attribute, value, source="vision"):
        observations.append(dict(entity=entity, attribute=attribute, value=value, t=t,
                                 source=source, confidence=0.9,
                                 evidence=f"{t}-{entity}-{attribute}"))

    for t in range(30):
        place = "left" if t < 15 else "right"
        see(t, "a", "presence", "present")
        see(t, "a", "location", place)
        see(t, "a", "color", "red")
        see(t, "a", "shape", "cup")
        if t < 3:
            see(t, "a", "name", "mine", source="speech")
            see(t, "a", "text", "B-12", source="ocr")
    questions = [
        {"type": "location", "ask": {"entity": "a"}, "answer": "right"},
        {"type": "presence", "ask": {"entity": "a"}, "answer": "present"},
        {"type": "order", "ask": {"entity": "a"}, "answer": ["left", "right"]},
        {"type": "count", "ask": {"color": "red", "shape": "cup"}, "answer": 1},
        {"type": "changed", "ask": {"since": 8}, "answer": ["a"]},
        {"type": "heard", "ask": {"entity": "a"}, "answer": "mine"},
        {"type": "read", "ask": {"entity": "a"}, "answer": "B-12"},
        {"type": "unseen", "ask": {"entity": "wallet"}, "answer": None},
    ]
    world = {"a": {"presence": ["present"], "location": ["left", "right"], "color": ["red"],
                   "shape": ["cup"], "name": ["mine"], "text": ["B-12"]}}
    return {"id": "hand-1", "scenario": "hand", "observations": observations,
            "world": world, "questions": questions}


def answers(variant):
    return run.run_episode(episode(), variant)


def test_full_memory_answers_every_question_type():
    result = answers("full")
    assert result.answers == [q["answer"] for q in episode()["questions"]]
    assert result.false_facts == 0 and result.facts > 0
    assert result.observe_ms > 0 and result.ask_ms > 0 and result.bytes > 0


def test_masked_memory_knows_nothing():
    assert set(answers("masked").answers) == {None}


def test_altered_memory_changes_the_answer():
    assert answers("altered").answers[0] not in ("right", None)


def test_current_frame_forgets_the_past():
    current = answers("current_frame").answers
    assert current[0] == "right"
    assert current[2] == ["right"] and current[5] is None


def test_no_retrieval_only_sees_recent_memories():
    # 7 memories, newest 5 kept: the name (spoken, so first) and the presence drop out
    seen = answers("no_retrieval").answers
    assert seen[1] is None and seen[2] == ["left", "right"] and seen[5] is None and seen[6] == "B-12"


def test_false_facts_are_counted():
    wrong = episode()
    wrong["world"]["a"]["color"] = ["blue"]
    assert run.run_episode(wrong, "full").false_facts == 1


def test_report_from_files(tmp_path):
    path = tmp_path / "dev.jsonl"
    episodes.save([episode()], path)
    text = run.report(episodes.load(path), "dev")
    for variant in run.VARIANTS:
        assert f"| {variant} |" in text
    assert "McNemar" in text and "unseen" in text


@pytest.mark.parametrize("split, digest", [("dev", "451064f376bfacae"), ("test", "ce89ceed453a9715")])
def test_splits_are_frozen(split, digest):
    """Episode files are not in git; a generator change must not silently move the test set."""
    text = json.dumps(episodes.make_split(split))
    assert hashlib.sha256(text.encode()).hexdigest()[:16] == digest


def test_raw_history_control_keeps_everything_and_has_no_memory_module():
    e = episode()
    noisy = dict(entity="ghost", attribute="presence", value="present", t=29.0,
                 source="vision", confidence=0.9, evidence="x")
    e = {**e, "observations": e["observations"] + [noisy], "questions": [
        {"type": "count", "ask": {}, "answer": 0},
        {"type": "location", "ask": {"entity": "ghost"}, "answer": None}]}
    reader = run.RawHistory(e["observations"])
    assert "ghost" in reader.find()  # one sighting is enough: nothing is checked
    assert run.run_episode(e, "raw_history").facts == 0


def test_blind_probe_guesses_from_other_episodes_only():
    def clip(name, answer):
        return {"id": name, "questions": [{"type": "count", "ask": {"color": "red"},
                                           "answer": answer}]}

    assert run.blind_probe([clip("a", 1), clip("b", 1), clip("c", 1)]) == (3, 3)
    assert run.blind_probe([clip("a", 1), clip("b", 2)]) == (0, 2)
    assert run.blind_probe([clip("a", 1)]) == (0, 1)
