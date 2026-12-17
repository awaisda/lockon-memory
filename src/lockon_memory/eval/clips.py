"""Guided recording scripts, and the report on recorded clips.

    uv run python -m lockon_memory.eval.clips     # report on data/clips
"""

import json
import random
import msvcrt
import time

import cv2
import numpy as np

from ..adapters.vision import VisionAdapter
from . import run

FPS = 10  # recorded frames per second
STRIDE = 5  # the adapter looks at every 5th frame
BACKGROUND = (1.0, 3.0)  # seconds in which the table must be empty
SECONDS = 44
DARK = 15  # mean brightness below this: lens covered or camera not ready
MOVED_PIXELS, MOVED_CHECKS = 8, 4  # shift that counts, and checks in a row (2 s)

# (second, instruction shown on screen, object, new place or None for taken away)
SCENARIOS = ("stays", "moved", "returned", "removed", "twins")


def plan(scenario, rng=random):
    """(time, instruction, object, place). Places are drawn for every clip, so the right
    answers cannot be guessed from the script."""
    a, b, c = rng.sample(("left", "center", "right"), 3)
    mover, letter = rng.choice((("obj1", "A"), ("obj2", "B")))
    steps = [(0, "Table KHALI rakhein, haath bahar", None, None),
             (4, f"Cheez A ko {a.upper()} hisse mein rakhein, haath hatayein", "obj1", a),
             (12, f"Cheez B ko {b.upper()} hisse mein rakhein, haath hatayein", "obj2", b)]
    if scenario in ("moved", "twins"):
        steps.append((22, f"Sirf {letter} ko {c.upper()} mein le jayein", mover, c))
    if scenario in ("returned", "removed"):
        steps.append((22, f"{letter} ko table se hata dein", mover, None))
    if scenario == "returned":
        steps.append((32, f"{letter} ko {c.upper()} mein wapas rakhein", mover, c))
    return steps


def camera_lock(folder):
    """Held while recording; Windows frees it even if the program dies. Close to release."""
    folder.mkdir(parents=True, exist_ok=True)
    handle = open(folder / "camera.lock", "w")
    try:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        raise RuntimeError("ek recording pehle se chal rahi hai") from None
    return handle


def camera_shift(start, frame):
    """Pixels the whole picture has slid since the empty-table picture."""
    def grey(image):
        return np.float32(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))

    (dx, dy), _ = cv2.phaseCorrelate(grey(start), grey(frame))
    return float(np.hypot(dx, dy))


def record(read, folder, scenario, colors, tag="", clock=time.monotonic, show=None):
    """Record one guided clip. `read` is VideoCapture.read; `show(frame, text, left)` may stop."""
    folder.mkdir(parents=True, exist_ok=True)
    name = "_".join(filter(None, [scenario, tag, time.strftime("%Y%m%d-%H%M%S")]))
    writer = None
    written = 0
    empty, moved_for, checked = None, 0, 0.0
    start = clock()
    steps = plan(scenario)
    try:
        while written < SECONDS * FPS:
            ok, frame = read()
            if not ok:
                raise RuntimeError("camera stopped giving frames")
            now = clock() - start
            if now < BACKGROUND[1] and now >= BACKGROUND[0] and frame.mean() < DARK:
                raise RuntimeError("camera andhera de raha hai: lens kholein ya roshni karein")
            if empty is None and now >= BACKGROUND[0]:
                empty, checked = frame.copy(), now
            elif empty is not None and now - checked >= STRIDE / FPS:
                checked = now
                moved_for = moved_for + 1 if camera_shift(empty, frame) > MOVED_PIXELS else 0
                if moved_for >= MOVED_CHECKS:
                    raise RuntimeError("camera hil gaya: laptop ko na chherein aur dobara chalayein")
            if writer is None:
                size = (frame.shape[1], frame.shape[0])
                writer = cv2.VideoWriter(str(folder / f"{name}.mp4"),
                                         cv2.VideoWriter_fourcc(*"mp4v"), FPS, size)
                if not writer.isOpened():
                    raise RuntimeError("video file could not be opened for writing")
            while written <= now * FPS and written < SECONDS * FPS:  # keep real time
                writer.write(frame)
                written += 1
            done = [step for step in steps if step[0] <= now]
            upcoming = [step[0] for step in steps if step[0] > now] + [SECONDS]
            if show and show(frame, done[-1][1], upcoming[0] - now) is False:
                raise KeyboardInterrupt
    except BaseException:
        if writer:
            writer.release()
        (folder / f"{name}.mp4").unlink(missing_ok=True)  # no half clips
        raise
    writer.release()
    meta = {"scenario": scenario, "tag": tag,
            "colors": dict(zip(("obj1", "obj2"), colors)),
            "steps": [[t, who, place] for t, _, who, place in steps if who]}
    (folder / f"{name}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return folder / f"{name}.mp4"


def observations_from(path, spent=None):
    video = cv2.VideoCapture(str(path))
    background, adapter, observations, index = [], None, [], -1
    while True:
        ok, frame = video.read()
        if not ok:
            break
        index += 1
        t = index / FPS
        if BACKGROUND[0] <= t < BACKGROUND[1]:
            background.append(frame)
        elif t >= BACKGROUND[1] and index % STRIDE == 0:
            if adapter is None:
                adapter = VisionAdapter(np.median(background, axis=0).astype(np.uint8))
            start = time.perf_counter()
            observations += adapter.step(frame, t)
            if spent is not None:
                spent.append((time.perf_counter() - start) * 1000)
    video.release()
    if not background or np.mean(background) < DARK:
        raise ValueError(f"{path.name}: the empty-table seconds are dark")
    if not observations:
        raise ValueError(f"{path.name}: nothing was detected")
    return observations


def questions_for(meta):
    """Right answers come from the recording script, never from the memory."""
    plans = {}
    for t, who, place in meta["steps"]:
        plans.setdefault(who, []).append((t, place))
    questions = []

    def ask(kind, answer, **what):
        questions.append({"type": kind, "ask": what, "answer": answer})

    for who, plan in plans.items():
        ask("location", [p for _, p in plan if p][-1], entity=who)
        ask("presence", "present" if plan[-1][1] else "absent", entity=who)
    for who, plan in plans.items():  # both, so the question does not give away which one moved
        ask("order", [p for _, p in plan if p], entity=who)
    color = meta["colors"]["obj1"]
    ask("count", sum(meta["colors"][who] == color and plan[-1][1] is not None
                     for who, plan in plans.items()), color=color)
    since = 19  # both objects are placed, no change has been asked yet
    ask("changed", sorted(who for who, plan in plans.items()
                          if any(t >= since for t, _ in plan[1:])), since=since)
    ask("unseen", None, entity="wallet")

    world = {who: {"presence": ["present"] + (["absent"] if None in [p for _, p in plan] else []),
                   "location": [p for _, p in plan if p],
                   "color": [meta["colors"][who]],
                   "shape": None}  # not annotated
             for who, plan in plans.items()}
    return world, questions


def load_clips(folder, spent=None):
    episodes = []
    for meta_path in sorted(folder.glob("*.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        world, questions = questions_for(meta)
        try:
            observations = observations_from(meta_path.with_suffix(".mp4"), spent)
        except ValueError as problem:  # say which clip and why, keep the others
            print(f"Clip chhori gayi: {problem}")
            continue
        episodes.append({
            "id": meta_path.stem,
            "scenario": "/".join(filter(None, [meta["scenario"], meta["tag"]])),
            "observations": observations, "world": world, "questions": questions})
    return episodes


def report(episodes):
    text = run.report(episodes, "recorded clips",
                      about="recorded clips (development, few episodes: read as a first look)")
    wrong = ["## Wrong answers (full memory)", "",
             "| clip | question | asked | right answer | memory said |", "|---|---|---|---|---|"]
    for episode in episodes:
        given = run.run_episode(episode, "full").answers
        wrong += [f"| {episode['id']} | {q['type']} | {q['ask']} | {q['answer']} | {a} |"
                  for q, a in zip(episode["questions"], given) if a != q["answer"]]
    return text + "\n" + "\n".join(wrong) + "\n"


def main():
    folder = run.ROOT / "data" / "clips"
    spent = []
    episodes = load_clips(folder, spent)
    if not episodes:
        raise SystemExit(f"No usable clips in {folder}. Record one: "
                         "uv run python scripts/record_clip.py moved --colors red blue")
    text = report(episodes) + (f"\nVision adapter: {np.mean(spent):.1f} ms per processed frame "
                               f"(median {np.median(spent):.1f}, {len(spent)} frames).\n")
    out = run.ROOT / "reports" / "clips.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
