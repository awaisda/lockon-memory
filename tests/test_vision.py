"""Vision adapter on rendered scenes, where the right answer is known."""

import random
from types import SimpleNamespace
import cv2
import numpy as np
import pytest

from lockon_memory.adapters import vision
from lockon_memory.eval import clips
from lockon_memory.memory.store import Memory

RED, BLUE, GREEN = (30, 30, 210), (210, 90, 30), (40, 170, 40)  # BGR
TABLE = np.random.default_rng(0).integers(150, 165, (480, 640, 3), np.uint8)


def scene(*things, seed=1):
    """things: (kind, x, colour), kind is square, circle or triangle; drawn at height 240."""
    frame = TABLE.copy()
    for kind, x, colour in things:
        if kind == "square":
            cv2.rectangle(frame, (x - 35, 205), (x + 35, 275), colour, -1)
        elif kind == "circle":
            cv2.circle(frame, (x, 240), 40, colour, -1)
        else:
            points = np.array([[x, 195], [x - 48, 278], [x + 48, 278]])
            cv2.fillPoly(frame, [points], colour)
    noise = np.random.default_rng(seed).integers(-4, 5, frame.shape)
    return np.clip(frame.astype(int) + noise, 0, 255).astype(np.uint8)


class Run:
    def __init__(self):
        self.adapter = vision.VisionAdapter(TABLE)
        self.t = 0
        self.seen = []

    def show(self, *things, frames=6):
        batch = []
        for _ in range(frames):
            batch += self.adapter.step(scene(*things, seed=int(self.t * 2)), self.t)
            self.t += 0.5
        self.seen += batch
        return batch


def values(observations, attribute, entity="obj1"):
    return [o["value"] for o in observations
            if o["attribute"] == attribute and o["entity"] == entity]


@pytest.mark.parametrize("thing, colour, shape", [
    (("square", 120, RED), "red", "square"),
    (("circle", 320, BLUE), "blue", "round"),
    (("triangle", 520, GREEN), "green", "triangle"),
])
def test_colour_shape_place_and_coordinates(thing, colour, shape):
    seen = Run().show(thing)
    assert set(values(seen, "color")) == {colour}
    assert set(values(seen, "shape")) == {shape}
    place = {120: "left", 320: "center", 520: "right"}[thing[1]]
    assert set(values(seen, "location")) == {place}
    assert "#x=" in seen[0]["evidence"] and ",kp=" in seen[0]["evidence"]


def test_empty_table_gives_nothing():
    assert Run().show() == []


def test_new_thing_is_locked_only_after_it_stays_still():
    run = Run()
    for x in (100, 170, 240, 310, 380):  # a hand carrying something
        assert run.show(("square", x, RED), frames=1) == []
    assert run.show(("square", 380, RED), frames=1) == []
    assert run.show(("square", 380, RED), frames=2) != []


def test_thing_touching_the_border_is_not_locked():
    assert Run().show(("square", 20, RED)) == []


def test_moved_thing_keeps_its_id():
    run = Run()
    run.show(("square", 120, RED))
    after = run.show(("square", 500, RED))
    assert set(values(after, "location")) == {"right"}
    assert {o["entity"] for o in after} == {"obj1"}


def test_removed_then_returned_elsewhere():
    run = Run()
    run.show(("square", 120, RED))
    gone = run.show()
    assert set(values(gone, "presence")) == {"absent"}
    back = run.show(("square", 500, RED))
    assert {o["entity"] for o in back} == {"obj1"}
    assert set(values(back, "presence")) == {"present"}


def test_different_thing_gets_a_new_id():
    run = Run()
    run.show(("square", 120, RED))
    run.show()
    other = run.show(("circle", 500, BLUE))
    assert "obj2" in {o["entity"] for o in other}
    assert "present" not in values(other, "presence", "obj1")


def test_twins_stay_two_things_and_the_moved_one_keeps_its_id():
    run = Run()
    run.show(("square", 120, RED))
    run.show(("square", 120, RED), ("square", 500, RED))
    after = run.show(("square", 320, RED), ("square", 500, RED))
    assert set(values(after, "location", "obj1")) == {"center"}
    assert set(values(after, "location", "obj2")) == {"right"}


def test_unclear_identity_is_given_low_confidence():
    run = Run()
    run.show(("square", 120, RED))
    run.show(("square", 120, RED), ("square", 500, RED))
    run.show()
    one_back = run.show(("square", 320, RED))  # which of the two?
    present = [o for o in one_back if o["attribute"] == "presence" and o["value"] == "present"]
    assert present and all(o["confidence"] < 0.5 for o in present)


def test_covered_thing_is_not_reported_missing():
    run = Run()
    run.show(("square", 120, RED))
    covered = run.show(("circle", 125, BLUE), frames=2)
    assert "absent" not in values(covered, "presence")


def test_sudden_light_change_is_ignored():
    run = Run()
    run.show(("square", 120, RED))
    bright = np.clip(scene(("square", 120, RED)).astype(int) + 80, 0, 255).astype(np.uint8)
    assert run.adapter.step(bright, run.t) == []


def test_crops_are_saved_as_evidence(tmp_path):
    adapter = vision.VisionAdapter(TABLE, crop_dir=tmp_path)
    seen = [o for i in range(4) for o in adapter.step(scene(("square", 120, RED)), i / 2)]
    assert (tmp_path / seen[0]["evidence"].split("#")[0]).is_file()


def test_memory_events_from_pictures():
    run = Run()
    run.show(("square", 120, RED))
    run.show(("square", 500, RED))
    run.show()
    run.show(("square", 500, RED))
    memory = Memory()
    for observation in run.seen:
        memory.observe(**observation)
    kinds = [e.kind for e in memory.events(entity="obj1") if e.kind != "learned"]
    assert kinds == ["new", "moved", "disappeared", "returned"]
    assert memory.ask("obj1", "location").value == "right"
    memory.close()


def test_recorded_clip_becomes_an_episode_and_a_report(tmp_path, monkeypatch):
    """Runs the real recorder with a rendered camera and a fake clock."""
    now = [0.0]
    fixed = SimpleNamespace(sample=lambda places, k: ["left", "right", "center"],
                            choice=lambda pairs: pairs[0])  # A is the one that moves
    monkeypatch.setattr(clips, "plan", lambda scenario, real=clips.plan: real(scenario, fixed))

    def read():
        now[0] += 1 / clips.FPS
        a = None if now[0] < 5 else "left" if now[0] < 23 else "center"
        things = [("square", {"left": 120, "center": 320}[a], RED)] if a else []
        if now[0] >= 13:
            things.append(("circle", 520, BLUE))
        return True, scene(*things, seed=int(now[0] * 10))

    clips.record(read, tmp_path, "moved", ["red", "blue"], tag="test", clock=lambda: now[0])
    (episode,) = clips.load_clips(tmp_path)
    assert episode["scenario"] == "moved/test"
    text = clips.report([episode])
    assert "| full | 1.000" in text, text
    assert "| no_verification |" in text and "## Wrong answers" in text


def fake_camera(frame):
    now = [0.0]

    def read():
        now[0] += 1 / clips.FPS
        return True, frame.copy()

    return read, lambda: now[0]


def test_dark_camera_is_not_recorded(tmp_path):
    read, clock = fake_camera(np.zeros_like(TABLE))
    with pytest.raises(RuntimeError, match="andhera"):
        clips.record(read, tmp_path, "stays", ["red", "blue"], clock=clock)
    assert list(tmp_path.iterdir()) == []


def test_unusable_clip_is_skipped_not_fatal(tmp_path, capsys):
    read, clock = fake_camera(scene())  # empty table all along: nothing to detect
    clips.record(read, tmp_path, "stays", ["red", "blue"], clock=clock)
    assert clips.load_clips(tmp_path) == []
    assert "chhori gayi" in capsys.readouterr().out


def test_only_one_recorder_at_a_time(tmp_path):
    lock = clips.camera_lock(tmp_path)
    with pytest.raises(RuntimeError, match="pehle se"):
        clips.camera_lock(tmp_path)
    lock.close()
    clips.camera_lock(tmp_path).close()


def run_live(monkeypatch, tmp_path, frame_at):
    """Replay a rendered clip through scripts/live.py and return its log."""
    import runpy
    import sys

    path = tmp_path / "c.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), clips.FPS, (640, 480))
    for i in range(12 * clips.FPS):
        writer.write(frame_at(i / clips.FPS))
    writer.release()
    log = tmp_path / "live.log"
    monkeypatch.setattr(sys, "argv",
                        ["live.py", "--clip", str(path), "--no-window", "--log", str(log)])
    runpy.run_path("scripts/live.py", run_name="__main__")
    return log.read_text(encoding="utf-8")


def test_live_log_says_what_was_found(monkeypatch, tmp_path):
    log = run_live(monkeypatch, tmp_path, lambda t: scene(*([("square", 120, RED)] if t > 4 else [])))
    assert "khali table le li" in log
    assert "mil gaya obj1: rang red" in log
    assert "1 cheez" in log


def test_live_log_says_when_nothing_was_found(monkeypatch, tmp_path):
    log = run_live(monkeypatch, tmp_path, lambda t: scene())
    assert "0 cheez" in log


@pytest.mark.parametrize("pixels, name", [
    ([(178, 200, 150)] * 5 + [(2, 200, 150)] * 6, "red"),  # red sits on both ends of the hue circle
    ([(178, 200, 150)] * 6 + [(2, 200, 150)] * 6, "red"),
    ([(154, 47, 190)] * 9, "pink"),  # measured on a pale pink box
    ([(152, 120, 180)] * 9, "pink"),
    ([(20, 30, 220)] * 9, "white"),
    ([(20, 30, 120)] * 9, "gray"),
    ([(117, 110, 120)] * 9, "blue"),
])
def test_colour_names_on_measured_values(pixels, name):
    assert vision.color_name(np.array(pixels, np.uint8)) == name


def test_one_missed_frame_is_not_a_disappearance():
    run = Run()
    run.show(("square", 120, RED))
    assert "absent" not in values(run.show(frames=1), "presence")
    assert "absent" in values(run.show(frames=2), "presence")


def test_thing_whose_outline_wobbles_stays_the_same_thing():
    run = Run()
    run.show(("square", 320, RED))
    wobbly = []
    for i in range(6):  # a reflection bites a corner out of every second frame
        frame = scene(("square", 320, RED), seed=i)
        if i % 2:
            frame[205:235, 325:356] = TABLE[205:235, 325:356]
        wobbly.append(run.adapter.step(frame, run.t))
        run.t += 0.5
    assert all("present" in values(seen, "presence") for seen in wobbly)
    assert {o["entity"] for seen in wobbly for o in seen} == {"obj1"}


def test_new_id_says_why_it_is_not_the_old_thing():
    run = Run()
    run.show(("square", 120, RED))
    run.show()
    run.show(("circle", 500, BLUE))
    assert any("obj2" in note and "obj1" in note and "rang" in note for note in run.adapter.notes)


def place(run, *boxes, frames=6):
    """boxes: (x, width, height, colour) rectangles centred at height 240."""
    batch = []
    for _ in range(frames):
        frame = TABLE.copy()
        for x, w, h, colour in boxes:
            cv2.rectangle(frame, (x - w // 2, 240 - h // 2), (x + w // 2, 240 + h // 2), colour, -1)
        batch += run.adapter.step(frame, run.t)
        run.t += 0.5
    return batch


def test_same_colour_seen_from_another_side_keeps_its_id():
    run = Run()
    place(run, (120, 100, 100, RED))
    place(run)
    turned = []
    for _ in range(6):  # another side shows a different outline, and it is further away
        frame = TABLE.copy()
        cv2.fillPoly(frame, [np.array([[500, 190], [445, 290], [555, 290]])], RED)
        turned += run.adapter.step(frame, run.t)
        run.t += 0.5
    assert {o["entity"] for o in turned} == {"obj1"}


def test_very_different_size_is_a_new_thing():
    run = Run()
    place(run, (200, 150, 150, RED))
    place(run)
    small = place(run, (450, 60, 60, RED))
    assert "obj2" in {o["entity"] for o in small}


def test_shape_decides_between_two_things_of_one_colour():
    run = Run()
    run.show(("square", 120, RED))
    run.show(("square", 120, RED), ("triangle", 500, RED))
    run.show()
    back = run.show(("triangle", 320, RED))
    present = [o for o in back if o["attribute"] == "presence" and o["value"] == "present"]
    assert present and all(o["entity"] == "obj2" and o["confidence"] >= 0.5 for o in present)


@pytest.mark.parametrize("shift, stops", [(30, True), (2, False)])
def test_recording_stops_when_the_camera_moves(tmp_path, shift, stops):
    now = [0.0]

    def read():
        now[0] += 1 / clips.FPS
        frame = scene(("square", 120, RED)) if now[0] > 5 else scene()
        return True, np.roll(frame, shift, axis=0) if now[0] > 10 else frame

    record = lambda: clips.record(read, tmp_path, "stays", ["red", "blue"], clock=lambda: now[0])
    if stops:
        with pytest.raises(RuntimeError, match="hil"):
            record()
        assert list(tmp_path.iterdir()) == []
    else:
        assert record().is_file()


def test_a_hand_joined_to_a_thing_does_not_become_its_look():
    run = Run()
    place(run, (200, 60, 200, RED))
    for reach in (330, 640):  # an arm from the right edge grows the blob; it matches by colour
        for _ in range(5):
            frame = TABLE.copy()
            cv2.rectangle(frame, (170, 140), (230, 340), RED, -1)
            cv2.rectangle(frame, (230, 180), (reach, 300 if reach < 640 else 290), RED, -1)
            run.adapter.step(frame, run.t)
            run.t += 0.5
    place(run)
    back = place(run, (450, 60, 200, RED))
    assert {o["entity"] for o in back} == {"obj1"}


def test_recorded_positions_vary_and_answers_follow_them():
    seen = set()
    for seed in range(12):
        steps = clips.plan("returned", random.Random(seed))
        left, right, last = [s[3] for s in steps if s[2] and s[3]]
        assert len({left, right, last}) == 3  # two free spots at the start, a third to return to
        meta = {"colors": {"obj1": "red", "obj2": "blue"},
                "steps": [[t, who, place] for t, _, who, place in steps if who]}
        _, questions = clips.questions_for(meta)
        mover = steps[-1][2]
        first = left if mover == "obj1" else right
        assert {"type": "order", "ask": {"entity": mover}, "answer": [first, last]} in questions
        for t, text, who, place in steps:
            if place:
                assert place.upper() in text  # the person is told what will be scored
        seen.add(left)
    assert seen == {"left", "center", "right"}
