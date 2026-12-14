"""Live demo: boxes, object ids and what the memory believes.

    uv run python scripts/live.py                 # camera; empty table, then b; q quits
    uv run python scripts/live.py --clip X.mp4    # replay a recorded clip

What happens is written in words (no pictures) to data/live.log. Evidence crops go
to data/crops. Both stay out of git. The memory lasts for one run.
"""

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

from lockon_memory.adapters.vision import SCENE_CHANGED, VisionAdapter, foreground
from lockon_memory.eval import clips, run
from lockon_memory.memory.store import Memory


def draw(frame, adapter, memory, hint):
    view = frame.copy()
    if adapter:
        for thing, _ in adapter.waiting:  # seen, but not held still long enough yet
            x, y, w, h = thing.box
            cv2.rectangle(view, (x, y), (x + w, y + h), (160, 160, 160), 1)
        for name, thing in adapter.visible.items():
            x, y, w, h = thing.box
            cv2.rectangle(view, (x, y), (x + w, y + h), (0, 255, 255), 2)
            believed = [memory.ask(name, a).value or "?" for a in ("color", "shape", "location")]
            cv2.putText(view, f"{name}: {' '.join(believed)}", (x, max(15, y - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    lines = [f"{e.t:6.1f}s {e.entity} {e.kind} {e.value}"
             for e in memory.events() if e.kind != "learned"][-5:]
    for i, line in enumerate([hint] + lines):
        cv2.putText(view, line, (8, 20 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (255, 255, 255), 1)
    return view


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--clip", help="replay this file instead of the camera")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--no-window", action="store_true", help="print events only")
    parser.add_argument("--log", type=Path, default=run.ROOT / "data" / "live.log")
    args = parser.parse_args()
    if args.no_window and not args.clip:
        parser.error("--no-window needs --clip")
    args.log.parent.mkdir(parents=True, exist_ok=True)

    def log(message):
        print(message, flush=True)
        with open(args.log, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')}  {message}\n")

    video = cv2.VideoCapture(args.clip) if args.clip else \
        cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not video.isOpened():
        log("camera nahi khula")
        raise SystemExit(1)
    log("live shuru")
    memory, adapter, background = Memory(), None, []
    crops = args.log.parent / "crops" / time.strftime("%Y%m%d-%H%M%S")
    start, last_look, index = time.monotonic(), -1.0, -1
    found, status, shown = set(), None, False

    def take_table(frames):
        table = np.median(frames, axis=0).astype(np.uint8)
        log(f"khali table le li (roshni {table.mean():.0f}/255)")
        return VisionAdapter(table, crops)

    try:
        while True:
            ok, frame = video.read()
            if not ok:
                break
            index += 1
            t = index / clips.FPS if args.clip else time.monotonic() - start
            if args.clip:  # same background seconds as the report
                if clips.BACKGROUND[0] <= t < clips.BACKGROUND[1]:
                    background.append(frame)
                elif t >= clips.BACKGROUND[1] and adapter is None:
                    adapter = take_table(background)
            if adapter and t - last_look >= clips.STRIDE / clips.FPS:
                last_look = t
                for observation in adapter.step(frame, round(t, 2)):
                    memory.observe(**observation)
                for name, thing in adapter.visible.items():
                    if name in found:
                        continue
                    found.add(name)
                    x, _, w, _ = thing.box
                    place = ("left", "center", "right")[int(3 * (x + w / 2) / frame.shape[1])]
                    log(f"mil gaya {name}: rang {thing.color}, shakal {thing.shape}, {place}")
                while adapter.notes:
                    log(adapter.notes.pop(0))
                changed = np.count_nonzero(foreground(frame, adapter.background))
                if changed > SCENE_CHANGED * frame.shape[0] * frame.shape[1]:
                    now = "poori tasveer badal gayi (camera hila ya roshni badli?), b dobara dabayein"
                else:
                    now = f"nazar mein {len(adapter.visible)}, intezar mein {len(adapter.waiting)}"
                if now != status:
                    status = now
                    log(status)
            if args.no_window:
                continue
            dark = frame.mean() < clips.DARK
            hint = "ANDHERA: lens kholein" if dark else \
                "q band" if adapter else "khali table dikhayein, phir b"
            cv2.imshow("LockOn Memory", draw(frame, adapter, memory, hint))
            key = cv2.waitKey(100 if args.clip else 1) & 0xFF
            if key == ord("q") or \
                    (shown and cv2.getWindowProperty("LockOn Memory", cv2.WND_PROP_VISIBLE) < 1):
                break
            shown = True
            if key in (ord("b"), ord("B"), ord(" ")) and not args.clip:
                frames = [video.read()[1] for _ in range(15)]
                if np.mean(frames) < clips.DARK:
                    log("andhera hai, khali table nahi li")
                    continue
                adapter = take_table(frames)
                memory.close()
                memory = Memory()
                found, status = set(), None
                start, last_look = time.monotonic(), -1.0
    finally:
        video.release()
        cv2.destroyAllWindows()
    for e in memory.events():
        print(f"{e.t:6.1f}s  {e.entity}  {e.kind:11} {e.attribute:8} {e.value}  "
              f"(saboot {e.evidence[:3]})")
    memory.close()
    if adapter is None:
        log("band hua: b nahi dabaya, is liye kuch nahi dhoonda")
    else:
        log(f"band hua: {len(found)} cheez mili")


if __name__ == "__main__":
    main()
