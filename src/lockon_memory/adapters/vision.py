"""Camera frames -> observations, with a fixed camera and an empty-table picture.

Settings are starting values, not tuned on real clips.
"""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

DIFFERENCE = 35  # per-channel change from the empty table that counts as an object
MIN_AREA, MAX_AREA = 0.005, 0.4  # of the frame
SCENE_CHANGED = 0.5  # more foreground than this: light or camera changed, skip the frame
MATCH = 0.6  # colour agreement needed to call it the same thing
MIN_SIZE = 0.3  # smaller/larger area ratio: turning a thing or moving it away changes size
JOINED = 1.3  # this much bigger and reaching the frame edge: an arm is holding it
MARGIN = 0.1  # closer rivals than this make the identity unclear
CLEAR = 0.25  # lead in outline + texture that settles it between two of one colour
LOCK_FRAMES, REJOIN_FRAMES = 3, 2  # still frames before a new / a returning thing counts
ABSENT_FRAMES = 2  # looks at an empty spot before saying "absent"; one miss is often noise


@dataclass
class Thing:
    box: tuple  # x, y, w, h in pixels
    area: float
    color: str
    shape: str
    histogram: np.ndarray
    outline: np.ndarray  # aspect, extent, solidity, circularity
    points: np.ndarray | None  # ORB descriptors
    at_edge: bool = False  # touches the frame border, where arms come from


def foreground(frame, background):
    difference = cv2.absdiff(cv2.GaussianBlur(frame, (5, 5), 0),
                             cv2.GaussianBlur(background, (5, 5), 0)).max(axis=2)
    mask = (difference > DIFFERENCE).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))


def color_name(hsv_pixels):
    hsv = np.asarray(hsv_pixels, float)
    _, saturation, value = np.median(hsv, axis=0)
    # hue is a circle (0 and 180 are both red): take the median around its mean direction
    angle = hsv[:, 0] * np.pi / 90
    centre = np.arctan2(np.sin(angle).mean(), np.cos(angle).mean()) * 90 / np.pi
    hue = (np.median((hsv[:, 0] - centre + 90) % 180) - 90 + centre) % 180
    if value < 50:
        return "black"
    if saturation < 50:
        if saturation >= 25 and value >= 100 and (hue >= 145 or hue < 5):
            return "pink"  # pale pink looks almost white to the camera
        return "white" if value > 180 else "gray"
    for limit, name in ((10, "red"), (22, "orange"), (35, "yellow"), (85, "green"),
                        (130, "blue"), (150, "purple"), (170, "pink")):
        if hue < limit:
            return name
    return "red"


def shape_name(contour, aspect, circularity):
    corners = len(cv2.approxPolyDP(contour, 0.03 * cv2.arcLength(contour, True), True))
    if corners == 3:
        return "triangle"
    if corners == 4:
        return "square" if aspect > 0.85 else "rectangle"
    return "round" if circularity > 0.8 else "other"


def things_in(frame, mask):
    height, width = mask.shape
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    orb = cv2.ORB_create(nfeatures=200, edgeThreshold=8, patchSize=15)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    found = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if not MIN_AREA <= area / (height * width) <= MAX_AREA:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        inside = np.zeros_like(mask)
        cv2.drawContours(inside, [contour], -1, 255, -1)
        inside = cv2.erode(inside, np.ones((5, 5), np.uint8))  # leave out the mixed edge
        (_, (side_a, side_b), _) = cv2.minAreaRect(contour)
        aspect = min(side_a, side_b) / max(side_a, side_b)
        circularity = min(1.0, 4 * np.pi * area / cv2.arcLength(contour, True) ** 2)
        histogram = cv2.calcHist([hsv], [0, 1, 2], inside, [12, 4, 3], [0, 180, 0, 256, 0, 256])
        grey = cv2.cvtColor(frame[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY)
        found.append(Thing(
            box=(x, y, w, h), area=area,
            at_edge=x <= 1 or y <= 1 or x + w >= width - 1 or y + h >= height - 1,
            color=color_name(hsv[inside > 0]),
            shape=shape_name(contour, aspect, circularity),
            histogram=cv2.normalize(histogram, None).flatten(),
            outline=np.array([aspect, area / (side_a * side_b),
                              area / cv2.contourArea(cv2.convexHull(contour)), circularity]),
            points=orb.detectAndCompute(grey, None)[1]))
    return sorted(found, key=lambda thing: thing.box)


def cues(a, b):
    """(colour, outline, size), each 0..1."""
    color = max(0.0, cv2.compareHist(a.histogram, b.histogram, cv2.HISTCMP_CORREL))
    outline = max(0.0, 1 - 3 * float(np.abs(a.outline - b.outline).max()))
    return color, outline, min(a.area, b.area) / max(a.area, b.area)


def joined(seen, known):
    """Thing plus the arm holding it. Learning that as the thing's look loses the thing."""
    return seen.at_edge and seen.area > JOINED * known.area


def similarity(a, b):
    """Colour leads: a real thing shows a different outline from every side and distance.

    Limit: two different things of one colour and comparable size look alike here.
    """
    color, _, size = cues(a, b)
    if size < MIN_SIZE or joined(a, b):
        return 0.0
    if a.color == b.color and a.color not in ("white", "gray", "black") and color >= 0.3:
        return max(color, MATCH)  # same colour name under another light
    return color


def same_spot(a, b):
    """At the same place the position already speaks for it, and a reflection can
    spoil the outline, so only colour and size have to agree."""
    color, _, size = cues(a, b)
    return min(color, size) >= 0.4 and not joined(a, b)


def why(a, b):
    color, _, size = cues(a, b)
    return f"rang {color:.2f} (chahiye {MATCH}), size {size:.2f} (chahiye {MIN_SIZE})"


def texture(a, b):
    """Share of ORB points with a clear partner; 0 for plain objects."""
    if a.points is None or b.points is None or min(len(a.points), len(b.points)) < 10:
        return 0.0
    pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(a.points, b.points, k=2)
    good = sum(len(p) == 2 and p[0].distance < 0.75 * p[1].distance for p in pairs)
    return good / len(a.points)


def overlap(a, b):
    width = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    height = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    shared = width * height
    return shared / (a[2] * a[3] + b[2] * b[3] - shared)


class VisionAdapter:
    def __init__(self, background, crop_dir=None):
        self.background = background
        self.crop_dir = Path(crop_dir) if crop_dir else None
        self.known = {}  # id -> Thing as last seen
        self.waiting = []  # (Thing, still frames) not matched yet
        self.visible = {}  # id -> Thing in the latest frame
        self.missing = {}  # id -> looks in a row that found its spot empty
        self.notes = []  # why a new id was given, for the live log

    def step(self, frame, t):
        """Observations (Memory.observe arguments) for one frame."""
        mask = foreground(frame, self.background)
        if np.count_nonzero(mask) > SCENE_CHANGED * mask.size:
            return []
        things = things_in(frame, mask)
        matched = {}  # id -> (Thing, confidence)

        # 1. still where it was
        for name, last in self.known.items():
            for thing in things:
                if overlap(thing.box, last.box) > 0.5 and same_spot(thing, last) \
                        and not any(thing is m for m, _ in matched.values()):
                    matched[name] = (thing, max(similarity(thing, last), MATCH))
                    break

        # 2. everything else must hold still before it is matched or locked
        waiting = []
        for thing in things:
            if any(thing is m for m, _ in matched.values()):
                continue
            still = 1 + max((n for old, n in self.waiting if overlap(thing.box, old.box) > 0.7),
                            default=0)
            waiting.append((thing, still))
        self.waiting = []
        pending = set()  # may be in view again: say nothing about these yet
        for thing, still in waiting:
            scores = sorted(((similarity(thing, last), name) for name, last in self.known.items()
                             if name not in matched), reverse=True)
            if scores and scores[0][0] >= MATCH:  # moved or returned
                if still >= REJOIN_FRAMES:
                    matched[self._identify(thing, scores)] = (thing, self._certainty(thing, scores))
                else:
                    self.waiting.append((thing, still))
                    pending.add(scores[0][1])
            elif still >= LOCK_FRAMES and not thing.at_edge:
                new = f"obj{len(self.known) + 1}"
                self.notes += [f"nayi {new}; {name} jaisi nahi: {why(thing, last)}"
                               for name, last in self.known.items() if name not in matched]
                matched[new] = (thing, 0.9)
                self.known[new] = thing
            else:
                self.waiting.append((thing, still))

        observations = []
        self.visible = {}
        for name, (thing, confidence) in matched.items():
            self.visible[name] = thing
            if confidence >= 0.5:  # an unclear match must not move the remembered look
                self.known[name] = thing
            x, y, w, h = thing.box
            centre = x + w / 2
            place = "left" if centre < mask.shape[1] / 3 else \
                "center" if centre < 2 * mask.shape[1] / 3 else "right"
            reference = self._reference(frame, t, name, thing.box, len(
                thing.points) if thing.points is not None else 0)
            for attribute, value in (("presence", "present"), ("location", place),
                                     ("color", thing.color), ("shape", thing.shape)):
                observations.append(self._observation(name, attribute, value, t,
                                                      confidence, reference))
        for name, last in self.known.items():
            if name in matched or name in pending:
                self.missing[name] = 0
                continue
            x, y, w, h = last.box
            covered = np.count_nonzero(mask[y:y + h, x:x + w]) / (w * h)
            self.missing[name] = self.missing.get(name, 0) + 1 if covered < 0.2 else 0
            if self.missing[name] >= ABSENT_FRAMES:  # table visible where the thing was
                observations.append(self._observation(
                    name, "presence", "absent", t, 1 - covered,
                    self._reference(frame, t, name, last.box, 0)))
        return observations

    def _rank(self, thing, scores):
        """Rivals with about the same colour score, best shape and texture first."""
        return sorted(((cues(thing, self.known[name])[1] + texture(thing, self.known[name]), name)
                       for score, name in scores if scores[0][0] - score < MARGIN), reverse=True)

    def _identify(self, thing, scores):
        return self._rank(thing, scores)[0][1]

    def _certainty(self, thing, scores):
        ranked = self._rank(thing, scores)
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < CLEAR:
            return min(0.45, scores[0][0] / 2)  # below the memory's min_confidence
        return scores[0][0]

    def _reference(self, frame, t, name, box, points):
        x, y, w, h = box
        picture = f"{t:08.2f}_{name}.jpg"
        if self.crop_dir:
            self.crop_dir.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(self.crop_dir / picture), frame[y:y + h, x:x + w])
        return f"{picture}#x={x},y={y},w={w},h={h},kp={points}"

    @staticmethod
    def _observation(entity, attribute, value, t, confidence, evidence):
        return {"entity": entity, "attribute": attribute, "value": value, "t": t,
                "source": "vision", "confidence": round(float(min(confidence, 1.0)), 3),
                "evidence": evidence}
