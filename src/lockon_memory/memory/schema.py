"""Records and SQLite tables of the memory core."""

from dataclasses import dataclass, field

SOURCES = ("vision", "ocr", "speech")
MUTABLE = ("presence", "location")  # a new value is a change of state; for the rest it is a conflict

TABLES = """
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY, entity TEXT, attribute TEXT, value TEXT,
    status TEXT, valid_from REAL, valid_to REAL);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY, entity TEXT, attribute TEXT, value TEXT, t REAL,
    source TEXT, confidence REAL, evidence TEXT, fact_id INTEGER REFERENCES facts(id),
    UNIQUE (evidence, entity, attribute));
CREATE INDEX IF NOT EXISTS observations_key ON observations (entity, attribute, value);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, kind TEXT, entity TEXT, attribute TEXT, value TEXT, t REAL,
    source TEXT, fact_id INTEGER, observation_id INTEGER);
CREATE TABLE IF NOT EXISTS conflicts (
    id INTEGER PRIMARY KEY, entity TEXT, attribute TEXT, t REAL, kept_fact INTEGER,
    other_fact INTEGER, kept_support REAL, other_support REAL, observation_id INTEGER);
"""


@dataclass
class Observation:
    id: int
    entity: str
    attribute: str
    value: str
    t: float
    source: str
    confidence: float
    evidence: str  # reference to the frame, crop or audio clip


@dataclass
class Answer:
    known: bool = False  # False means "nahi pata"
    value: str | None = None
    confidence: float = 0.0  # a score, not a probability
    evidence: list[int] = field(default_factory=list)  # observation ids
    since: float | None = None
    last_seen: float | None = None


@dataclass
class Fact:
    value: str
    status: str  # active, superseded, rejected
    valid_from: float
    valid_to: float | None
    confidence: float
    evidence: list[int]


@dataclass
class Event:
    kind: str  # new, learned, moved, disappeared, returned, changed
    entity: str
    attribute: str
    value: str
    t: float
    source: str
    evidence: list[int]


@dataclass
class Conflict:
    entity: str
    attribute: str
    t: float
    kept: str
    other: str
    kept_support: float
    other_support: float
    kept_evidence: list[int]
    other_evidence: list[int]
