"""Phase 0 check: libraries, OCR, SQLite, camera, mic. Nothing is written to disk.

    uv run python scripts/check_env.py
"""

import argparse
import importlib
import sqlite3
import sys
from importlib.metadata import version

PACKAGES = {  # import name -> distribution name
    "numpy": "numpy",
    "cv2": "opencv-python",
    "sounddevice": "sounddevice",
    "rapidocr": "rapidocr",
    "onnxruntime": "onnxruntime",
    "vosk": "vosk",
}


def check_imports():
    found = []
    for module, dist in PACKAGES.items():
        importlib.import_module(module)
        found.append(f"{dist} {version(dist)}")
    return ", ".join(found)


def check_ocr():
    import cv2
    import numpy as np
    from rapidocr import RapidOCR

    image = np.full((120, 520, 3), 255, np.uint8)
    cv2.putText(image, "LOCKON 123", (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 0, 0), 5)
    text = "".join(RapidOCR()(image).txts or ())
    assert "LOCKON123" in text.replace(" ", "").upper(), f"read {text!r}"
    return f"read {text!r}"


def check_sqlite():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE t (x TEXT)")
    db.execute("INSERT INTO t VALUES ('ok')")
    assert db.execute("SELECT x FROM t").fetchone() == ("ok",)
    db.close()
    return f"SQLite {sqlite3.sqlite_version}"


def check_camera(index):
    import cv2

    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    try:
        assert camera.isOpened(), f"camera {index} did not open"
        frame = None
        for _ in range(30):  # first frames are often dark while exposure settles
            ok, latest = camera.read()
            if ok:
                frame = latest
        assert frame is not None, "no frame received"
        brightness = float(frame.mean())
        assert brightness > 5, f"frame is black (brightness {brightness:.1f}); lens covered?"
        height, width = frame.shape[:2]
        return f"{width}x{height}, brightness {brightness:.0f}/255"
    finally:
        camera.release()


def check_mic(device, seconds=2, rate=16000):
    import numpy as np
    import sounddevice as sd

    name = sd.query_devices(device, "input")["name"]
    audio = sd.rec(seconds * rate, samplerate=rate, channels=1, dtype="int16", device=device)
    sd.wait()
    peak = int(np.abs(audio.astype(np.int32)).max())
    assert peak > 0, f"{name}: only silence (muted or blocked in Windows privacy settings?)"
    rms = float(np.sqrt(np.mean(audio.astype(np.float64) ** 2)))
    return f"{name}: {seconds}s, peak {peak}/32767, rms {rms:.0f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--camera", type=int, default=0, help="camera index")
    parser.add_argument("--mic", type=int, default=None, help="input device number")
    args = parser.parse_args()

    checks = [
        ("python", lambda: sys.version.split()[0]),
        ("imports", check_imports),
        ("ocr", check_ocr),
        ("sqlite", check_sqlite),
        ("camera", lambda: check_camera(args.camera)),
        ("mic", lambda: check_mic(args.mic)),
    ]
    failed = []
    for label, check in checks:
        try:
            print(f"PASS  {label:8} {check()}", flush=True)
        except Exception as error:  # report every check, not just the first failure
            failed.append(label)
            print(f"FAIL  {label:8} {type(error).__name__}: {error}", flush=True)

    print("\nSab theek." if not failed else f"\nFail: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
