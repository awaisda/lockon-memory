"""Hand-written episodes for the memory core: no camera, no models."""

import pytest

from lockon_memory.memory.store import Memory


@pytest.fixture
def memory():
    m = Memory()
    yield m
    m.close()


def see(memory, entity, attribute, value, t, times=3, source="vision", confidence=0.9):
    """Feed `times` observations one second apart, starting at t."""
    ids = []
    for i in range(times):
        evidence = f"{source}:{entity}:{attribute}:{t + i}"
        ids.append(memory.observe(entity, attribute, value, t + i, source, confidence, evidence))
    return ids


def kinds(memory, entity):
    return [(e.kind, e.attribute, e.value) for e in memory.events(entity=entity)]


def test_one_glimpse_is_not_a_memory(memory):
    see(memory, "key", "location", "left", t=0, times=2)
    answer = memory.ask("key", "location")
    assert not answer.known and answer.value is None and answer.evidence == []


def test_never_seen_is_unknown(memory):
    assert not memory.ask("wallet", "location").known


def test_placed_object_is_remembered_with_evidence(memory):
    ids = see(memory, "key", "location", "left", t=0)
    answer = memory.ask("key", "location")
    assert (answer.known, answer.value, answer.evidence) == (True, "left", ids)
    assert memory.observation(ids[0]).evidence == "vision:key:location:0"
    assert kinds(memory, "key") == [("new", "location", "left")]


def test_move_keeps_history_and_answers_about_the_past(memory):
    see(memory, "key", "location", "left", t=0)
    see(memory, "key", "location", "right", t=60)
    assert memory.ask("key", "location").value == "right"
    assert memory.ask("key", "location", at=30).value == "left"
    assert [(f.value, f.status) for f in memory.history("key", "location")] == [
        ("left", "superseded"),
        ("right", "active"),
    ]
    assert kinds(memory, "key")[-1] == ("moved", "location", "right")
    assert all(e.evidence for e in memory.events(entity="key"))


def test_removed_then_returned(memory):
    see(memory, "key", "presence", "present", t=0)
    see(memory, "key", "location", "left", t=3)
    see(memory, "key", "presence", "absent", t=10)
    assert memory.ask("key", "presence").value == "absent"
    assert memory.ask("key", "location").value == "left"  # last known place
    see(memory, "key", "presence", "present", t=20)
    presence_events = [k for k, attribute, _ in kinds(memory, "key") if attribute == "presence"]
    assert presence_events == ["new", "disappeared", "returned"]


def test_similar_object_stays_separate(memory):
    for entity, place, t in (("cup-1", "left", 0), ("cup-2", "right", 20)):
        see(memory, entity, "color", "red", t=t)
        see(memory, entity, "shape", "cup", t=t + 3)
        see(memory, entity, "location", place, t=t + 6)
    assert memory.find(color="red", shape="cup") == ["cup-1", "cup-2"]  # both, no guessing
    assert memory.find(color="blue") == []
    assert memory.ask("cup-1", "location").value == "left"


def test_flicker_does_not_move_anything(memory):
    see(memory, "key", "location", "left", t=0)
    for t in range(3, 15, 2):
        see(memory, "key", "location", "right", t=t, times=1)
        see(memory, "key", "location", "left", t=t + 1, times=1)
    assert memory.ask("key", "location").value == "left"
    assert len(memory.history("key", "location")) == 1


def test_observations_outside_window_do_not_add_up(memory):
    for t in (0, 30, 60):
        see(memory, "key", "location", "left", t=t, times=1)
    assert not memory.ask("key", "location").known


def test_same_evidence_counts_once(memory):
    for _ in range(5):
        memory.observe("key", "location", "left", 0, "vision", 0.9, "frame-1")
    assert not memory.ask("key", "location").known


def test_weak_observations_are_kept_but_not_believed(memory):
    see(memory, "key", "location", "left", t=0, confidence=0.2)
    assert not memory.ask("key", "location").known
    assert len(memory.working(seconds=5)) == 3


def test_weaker_contradiction_is_recorded_and_rejected(memory):
    see(memory, "cup", "color", "red", t=0, times=6)
    before = memory.ask("cup", "color").confidence
    see(memory, "cup", "color", "orange", t=10)
    answer = memory.ask("cup", "color")
    assert answer.value == "red" and answer.confidence < before
    (conflict,) = memory.conflicts("cup")
    assert (conflict.kept, conflict.other) == ("red", "orange")
    assert conflict.kept_evidence and conflict.other_evidence


def test_contradiction_flips_when_evidence_overtakes(memory):
    see(memory, "cup", "color", "red", t=0, times=4)
    see(memory, "cup", "color", "orange", t=10, times=3)
    assert memory.ask("cup", "color").value == "red"
    see(memory, "cup", "color", "orange", t=13, times=1)  # now 4 vs 4: newer wins
    assert memory.ask("cup", "color").value == "orange"
    assert kinds(memory, "cup")[-1] == ("changed", "color", "orange")
    assert memory.ask("cup", "color", at=5).value == "red"
    assert [c.kept for c in memory.conflicts("cup")] == ["red", "orange"]


def test_confidence_rises_with_confirmation(memory):
    see(memory, "key", "location", "left", t=0)
    first = memory.ask("key", "location")
    see(memory, "key", "location", "left", t=3)
    second = memory.ask("key", "location")
    assert first.confidence < second.confidence < 1
    assert len(second.evidence) == 6
    assert len(memory.events(entity="key")) == 1  # confirmation is not an event


def test_heard_name_and_read_text(memory):
    see(memory, "obj-1", "presence", "present", t=0)
    see(memory, "obj-1", "name", "my key", t=5, source="speech")
    see(memory, "obj-1", "text", "B-12", t=9, source="ocr")
    assert memory.find(name="my key") == ["obj-1"]
    heard = memory.events(source="speech")
    assert [(e.kind, e.value) for e in heard] == [("learned", "my key")]
    assert [e.value for e in memory.events(since=9)] == ["B-12"]


def test_gate_off_believes_first_observation():
    memory = Memory(min_observations=1)
    see(memory, "key", "location", "left", t=0, times=1)
    assert memory.ask("key", "location").value == "left"
    memory.close()


def test_memory_survives_reopening(tmp_path):
    path = tmp_path / "memory.db"
    first = Memory(path)
    see(first, "key", "location", "left", t=0)
    first.close()
    second = Memory(path)
    assert second.ask("key", "location").value == "left"
    second.close()


@pytest.mark.parametrize(
    "change",
    [{"confidence": 1.5}, {"evidence": ""}, {"entity": " "}, {"source": "guess"},
     {"attribute": "presence", "value": "maybe"}, {"t": 1}],
)
def test_bad_observation_is_refused(memory, change):
    good = dict(entity="key", attribute="location", value="left", t=5,
                source="vision", confidence=0.9, evidence="f1")
    memory.observe(**good)
    with pytest.raises(ValueError):
        memory.observe(**{**good, "evidence": "f2", **change})


def test_contradiction_handling_can_be_switched_off():
    memory = Memory(contradiction=False)
    see(memory, "cup", "color", "red", t=0, times=6)
    see(memory, "cup", "color", "orange", t=10)
    assert memory.ask("cup", "color").value == "orange"
    assert memory.conflicts("cup") == []
    memory.close()


def test_a_name_spoken_once_is_remembered(memory):
    (heard,) = see(memory, "obj-1", "name", "my key", t=0, times=1, source="speech")
    answer = memory.ask("obj-1", "name")
    assert (answer.value, answer.evidence) == ("my key", [heard])


@pytest.mark.parametrize("attribute, source, confidence", [
    ("name", "speech", 0.2),  # badly heard
    ("name", "vision", 0.9),  # only a person's words skip the gate
    ("color", "speech", 0.9),  # and only for names
])
def test_one_observation_is_not_enough_otherwise(memory, attribute, source, confidence):
    see(memory, "obj-1", attribute, "x", t=0, times=1, source=source, confidence=confidence)
    assert not memory.ask("obj-1", attribute).known


def test_never_seen_thing_cannot_be_missing(memory):
    see(memory, "obj-1", "presence", "present", t=0, times=2)  # a glimpse, not verified
    see(memory, "obj-1", "presence", "absent", t=5)
    assert not memory.ask("obj-1", "presence").known
    assert memory.events(entity="obj-1") == []
    see(memory, "obj-1", "presence", "present", t=20)
    assert kinds(memory, "obj-1") == [("new", "presence", "present")]
