import random

from lockon_memory.eval import clips, experiments


def test_recording_script_draws_both_the_places_and_the_moving_object():
    steps = [clips.plan("moved", random.Random(seed)) for seed in range(50)]
    assert {s[-1][2] for s in steps} == {"obj1", "obj2"}
    assert {s[1][3] for s in steps} == {"left", "center", "right"}
    assert all("A ko" in s[-1][1] if s[-1][2] == "obj1" else "B ko" in s[-1][1] for s in steps)


def test_shuffle_reorders_frames_but_not_times():
    observations = [{"t": t, "value": f"v{t}"} for t in range(20)]
    mixed = experiments.shuffled({"id": "x", "observations": observations})["observations"]
    assert [o["t"] for o in mixed] == list(range(20))
    assert sorted(o["value"] for o in mixed) == sorted(o["value"] for o in observations)
    assert [o["value"] for o in mixed] != [o["value"] for o in observations]


def test_error_types_are_told_apart():
    episode = {
        "world": {"a": {"location": ["left", "right"]}, "b": {"location": ["center"]}},
        "questions": [
            {"type": "location", "ask": {"entity": "a"}, "answer": "right"},
            {"type": "location", "ask": {"entity": "b"}, "answer": "center"},
            {"type": "unseen", "ask": {"entity": "w"}, "answer": None}]}
    got = experiments.errors(episode, ["left", "right", "shelf"])  # old place, a's place, invented
    assert (got["stale_memory"], got["false_memory"], got["swaps"], got["swap_asked"]) == (1, 2, 1, 2)
