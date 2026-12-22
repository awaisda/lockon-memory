"""Record one guided test clip into data/clips (stays out of git).

A preview opens first: aim at the empty table, then press SPACE. q cancels.

    uv run python scripts/record_clip.py moved --colors red blue
"""

import argparse

import cv2

from lockon_memory.eval import clips, run

COLORS = ("red", "orange", "yellow", "green", "blue", "purple", "pink", "white", "gray", "black")


def show(frame, instruction, seconds_left):
    return show_text(frame, f"{instruction} ({seconds_left:.0f})")


def show_text(frame, text):
    """Draw the zones and one line of text. False when q is pressed."""
    view = frame.copy()
    height, width = view.shape[:2]
    for x in (width // 3, 2 * width // 3):  # LEFT | CENTER | RIGHT
        cv2.line(view, (x, 0), (x, height), (200, 200, 200), 1)
    for i, name in enumerate(("LEFT", "CENTER", "RIGHT")):  # on screen only, never saved
        cv2.putText(view, name, (i * width // 3 + 20, height - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
    cv2.rectangle(view, (0, 0), (width, 40), (0, 0, 0), -1)
    cv2.putText(view, text, (8, 26),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1)
    cv2.imshow("record", view)
    show_text.key = cv2.waitKey(1) & 0xFF
    return show_text.key != ord("q")


def preview(camera):
    """Let the person aim the camera; nothing is saved. True when SPACE is pressed."""
    while True:
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError("camera stopped giving frames")
        dark = frame.mean() < clips.DARK
        text = "ANDHERA: lens kholein" if dark else "KHALI table dikhayein, haath bahar, phir SPACE"
        if not show_text(frame, text):
            return False
        if cv2.getWindowProperty("record", cv2.WND_PROP_VISIBLE) < 1:
            return False
        if show_text.key == ord(" ") and not dark:
            return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", choices=clips.SCENARIOS)
    parser.add_argument("--colors", nargs=2, required=True, choices=COLORS,
                        metavar=("A", "B"), help=f"colour of A and of B: {', '.join(COLORS)}")
    parser.add_argument("--tag", default="", help="condition, e.g. dim or angle")
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    folder = run.ROOT / "data" / "clips"
    try:
        lock = clips.camera_lock(folder)
    except RuntimeError as problem:
        raise SystemExit(str(problem))
    camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    try:
        if not camera.isOpened():
            raise SystemExit(f"camera {args.camera} did not open")
        if not preview(camera):
            raise KeyboardInterrupt
        def guide(frame, instruction, seconds_left):  # name the colour next to A and B
            for letter, colour in zip("AB", args.colors):
                instruction = instruction.replace(f"{letter} ko", f"{letter} ({colour}) ko")
            return show(frame, instruction, seconds_left)

        path = clips.record(camera.read, folder, args.scenario, args.colors,
                            tag=args.tag, show=guide)
        print(f"Saved: {path}")
    except KeyboardInterrupt:
        print("Cancelled; nothing saved.")
    except RuntimeError as problem:
        raise SystemExit(f"Recording ruk gayi, kuch save nahi hua: {problem}")
    finally:
        camera.release()
        cv2.destroyAllWindows()
        lock.close()


if __name__ == "__main__":
    main()
