"""Episode files and the seeded synthetic generator (design: docs/phase_2.md).

The noise levels below are assumptions, fixed before the first report. Do not tune
them to improve a result.
"""

import json
import random

SCENARIOS = ("stays", "moved", "returned", "removed", "twins", "misread", "labelled")
PER_SCENARIO = {"dev": 5, "test": 10}
FRAMES = 90  # one per second
MISS, WRONG = 0.10, 0.05

VOCABULARY = {
    "presence": ["present", "absent"],
    "location": ["left", "center", "right", "shelf"],
    "color": ["red", "orange", "blue", "green", "black"],
    "shape": ["cup", "box", "ball", "key"],
    "text": ["B-12", "B-13", "A-7", "R-12"],
}
NAMES = ["my key", "office cup", "tea box", "spare ball"]


def make_split(split):
    return [make_episode(scenario, f"{split}-{scenario}-{i}")
            for scenario in SCENARIOS for i in range(PER_SCENARIO[split])]


def make_episode(scenario, seed):
    rng = random.Random(seed)
    objects = _world(rng, scenario)
    observations = _perceive(rng, scenario, objects)
    world = {}
    for name, o in objects.items():
        places = [p for _, p in o["plan"]]
        world[name] = {
            "presence": ["present", "absent"] if None in places else ["present"],
            "location": sorted({p for p in places if p}),
            "color": [o["color"]], "shape": [o["shape"]],
            **{k: [o[k]] for k in ("name", "text") if k in o},
        }
    return {"id": seed, "scenario": scenario, "observations": observations,
            "world": world, "questions": _questions(rng, scenario, objects)}


def save(episodes, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for episode in episodes:
            f.write(json.dumps(episode) + "\n")


def load(path):
    with open(path, encoding="utf-8") as f:
        episodes = [json.loads(line) for line in f if line.strip()]
    for episode in episodes:
        missing = {"id", "scenario", "observations", "world", "questions"} - episode.keys()
        if missing:
            raise ValueError(f"{path}: episode is missing {sorted(missing)}")
    return episodes


def _world(rng, scenario):
    """True story: each object has a plan of (time, place); place None means taken away."""
    colors = rng.sample(VOCABULARY["color"], 2)
    shapes = rng.sample(VOCABULARY["shape"], 2)
    first, second, other = rng.sample(VOCABULARY["location"], 3)
    early, late = rng.randint(20, 45), rng.randint(55, 75)
    plan = [[0, first]]
    if scenario == "moved":
        plan.append([early, second])
        if rng.random() < 0.5:
            plan.append([late, rng.choice([first, other])])
    elif scenario == "returned":
        plan += [[early, None], [late, rng.choice([first, second])]]
    elif scenario == "removed":
        plan.append([early, None])
    elif scenario in ("twins", "labelled"):
        plan.append([late, second])
    objects = {
        "obj1": {"color": colors[0], "shape": shapes[0], "plan": plan},
        "obj2": {"color": colors[1], "shape": shapes[1], "plan": [[0, other]]},
    }
    if scenario == "twins":
        objects["obj2"].update(color=colors[0], shape=shapes[0])
    if scenario == "labelled":
        objects["obj1"].update(name=rng.choice(NAMES), text=rng.choice(VOCABULARY["text"]))
    return objects


def _place(plan, t):
    return [p for start, p in plan if start <= t][-1]


def _perceive(rng, scenario, objects):
    observations = []

    def emit(t, entity, attribute, value, source="vision", confidence=None):
        observations.append({
            "entity": entity, "attribute": attribute, "value": value, "t": t, "source": source,
            "confidence": round(confidence or rng.uniform(0.55, 0.95), 3),
            "evidence": f"{source}-{t}-{entity}-{attribute}"})

    def noisy(t, entity, attribute, value, source="vision", miss=MISS, wrong=WRONG):
        roll = rng.random()
        if roll < miss:
            return
        if roll < miss + wrong:
            other = rng.choice([v for v in VOCABULARY[attribute] if v != value])
            emit(t, entity, attribute, other, source, rng.uniform(0.3, 0.9))
        else:
            emit(t, entity, attribute, value, source)

    misread = {}
    if scenario == "misread":
        truth = objects["obj1"]["color"]
        wrong_color = rng.choice([c for c in VOCABULARY["color"] if c != truth])
        for _ in range(rng.randint(2, 3)):
            start = rng.randint(5, 80)
            for t in range(start, start + rng.randint(2, 5)):
                misread[t] = wrong_color
    spoken, read_from = rng.randint(5, 40), rng.randint(20, 45)
    ghost_from = rng.randint(5, 80)
    ghost = {"presence": "present", "location": rng.choice(VOCABULARY["location"]),
             "color": rng.choice(VOCABULARY["color"])}
    ghost_frames = range(ghost_from, ghost_from + rng.randint(1, 2))

    for t in range(FRAMES):
        for name, o in objects.items():
            place = _place(o["plan"], t)
            noisy(t, name, "presence", "present" if place else "absent")
            if not place:
                continue
            noisy(t, name, "location", place)
            if name == "obj1" and t in misread:
                emit(t, name, "color", misread[t])
            else:
                noisy(t, name, "color", o["color"])
            noisy(t, name, "shape", o["shape"])
            if "name" in o and t == spoken:  # a sentence is heard once, not every frame
                emit(t, name, "name", o["name"], "speech")
            if "text" in o and read_from <= t < read_from + 6:
                noisy(t, name, "text", o["text"], "ocr", miss=0.2, wrong=0.15)
        if t in ghost_frames:  # false detection
            for attribute, value in ghost.items():
                emit(t, "ghost", attribute, value, confidence=rng.uniform(0.4, 0.9))
    return observations


def _questions(rng, scenario, objects):
    questions = []

    def ask(kind, answer, **what):
        questions.append({"type": kind, "ask": what, "answer": answer})

    for name, o in objects.items():
        places = [p for _, p in o["plan"] if p]
        ask("location", places[-1], entity=name)
        ask("presence", "present" if o["plan"][-1][1] else "absent", entity=name)

    plan = objects["obj1"]["plan"]
    order = [p for _, p in plan if p]
    ask("order", [p for i, p in enumerate(order) if i == 0 or p != order[i - 1]], entity="obj1")

    color, shape = objects["obj1"]["color"], objects["obj1"]["shape"]
    ask("count", sum(1 for o in objects.values()
                     if (o["color"], o["shape"]) == (color, shape) and o["plan"][-1][1]),
        color=color, shape=shape)

    changes = [(t, name) for name, o in objects.items() for t, _ in o["plan"][1:]]
    since = rng.randint(10, 70)
    while any(abs(since - t) < 5 for t, _ in changes):
        since = rng.randint(10, 70)
    ask("changed", sorted({name for t, name in changes if t >= since}), since=since)

    if scenario == "labelled":
        ask("heard", objects["obj1"]["name"], entity="obj1")
        ask("read", objects["obj1"]["text"], entity="obj1")
        ask("heard", None, entity="obj2")
        ask("read", None, entity="obj2")
    ask("unseen", None, entity="wallet")
    ask("unseen", None, entity="ghost")
    return questions
