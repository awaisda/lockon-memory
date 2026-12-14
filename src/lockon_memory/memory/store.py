"""Writing side: the write gate that turns observations into memories."""

import math
import sqlite3

from .retriever import Retriever
from .schema import MUTABLE, SOURCES, TABLES


class Memory(Retriever):
    def __init__(self, path=":memory:", min_observations=3, window=10.0, min_confidence=0.5,
                 contradiction=True):
        self.min_observations = min_observations
        self.window = window
        self.min_confidence = min_confidence
        self.contradiction = contradiction  # off only for the ablation
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)

    def close(self):
        self.db.close()

    def observe(self, entity, attribute, value, t, source, confidence, evidence):
        """Record one observation and return its id. Observations must arrive in time order."""
        for name, text in (("entity", entity), ("attribute", attribute),
                           ("value", value), ("evidence", evidence)):
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if source not in SOURCES:
            raise ValueError(f"source must be one of {SOURCES}")
        if not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if attribute == "presence" and value not in ("present", "absent"):
            raise ValueError("presence must be 'present' or 'absent'")

        seen = self.db.execute(
            "SELECT id FROM observations WHERE evidence=? AND entity=? AND attribute=?",
            (evidence, entity, attribute)).fetchone()
        if seen:
            return seen[0]
        latest = self.db.execute("SELECT max(t) FROM observations").fetchone()[0]
        if not math.isfinite(t) or (latest is not None and t < latest):
            raise ValueError(f"t={t} is not a time at or after {latest}")

        with self.db:  # one transaction per observation
            observation_id = self.db.execute(
                "INSERT INTO observations (entity, attribute, value, t, source, confidence,"
                " evidence) VALUES (?,?,?,?,?,?,?)",
                (entity, attribute, value, t, source, confidence, evidence)).lastrowid
            if confidence >= self.min_confidence:
                self._gate(observation_id, entity, attribute, value, t, source)
        return observation_id

    def _gate(self, observation_id, entity, attribute, value, t, source):
        fixed = self.contradiction and attribute not in MUTABLE
        active = self.db.execute(
            "SELECT * FROM facts WHERE entity=? AND attribute=? AND status='active'",
            (entity, attribute)).fetchone()

        if active and active["value"] == value:  # confirmation
            self._link([observation_id], active["id"])
            return
        if fixed:  # more support for a value that lost an earlier conflict
            rejected = self.db.execute(
                "SELECT * FROM facts WHERE entity=? AND attribute=? AND value=?"
                " AND status='rejected'", (entity, attribute, value)).fetchone()
            if rejected:
                self._link([observation_id], rejected["id"])
                if self._wins(entity, attribute, value, active["value"]):
                    self._replace(active, rejected["id"], t)
                    self._event("changed", entity, attribute, value, t, source,
                                rejected["id"], observation_id)
                    self._conflict(rejected["id"], active["id"], t, observation_id)
                return

        # what was never verified as present cannot go missing
        if active is None and attribute == "presence" and value == "absent":
            return

        # A new value: believed only after enough recent observations.
        after_id = 0
        if active and not fixed:  # seeing the old state again restarts the count
            after_id = self._evidence(active["id"])[-1]
        candidates = self.db.execute(
            "SELECT id, t FROM observations WHERE entity=? AND attribute=? AND value=?"
            " AND fact_id IS NULL AND confidence>=? AND t>=? AND id>? ORDER BY id",
            (entity, attribute, value, self.min_confidence, t - self.window, after_id)).fetchall()
        # a person naming a thing says it once, on purpose; it is not a glimpse
        needed = 1 if (source, attribute) == ("speech", "name") else self.min_observations
        if len(candidates) < needed:
            return

        known_entity = self.db.execute(
            "SELECT 1 FROM facts WHERE entity=?", (entity,)).fetchone()
        first_seen = candidates[0]["t"]
        fact_id = self.db.execute(
            "INSERT INTO facts (entity, attribute, value, status, valid_from)"
            " VALUES (?,?,?,'rejected',?)", (entity, attribute, value, first_seen)).lastrowid
        self._link([c["id"] for c in candidates], fact_id)

        if active is None:
            self.db.execute("UPDATE facts SET status='active' WHERE id=?", (fact_id,))
            kind, since = "learned" if known_entity else "new", first_seen
        elif not fixed:
            self._replace(active, fact_id, first_seen)
            kind = {"absent": "disappeared", "present": "returned"}.get(value, "moved")
            since = first_seen
        elif self._wins(entity, attribute, value, active["value"]):
            self._replace(active, fact_id, t)
            kind, since = "changed", t
            self._conflict(fact_id, active["id"], t, observation_id)
        else:  # conflict lost: the new fact stays 'rejected', with its evidence
            self._conflict(active["id"], fact_id, t, observation_id)
            return
        self._event(kind, entity, attribute, value, since, source, fact_id, observation_id)

    def _wins(self, entity, attribute, value, current):
        # a tie goes to the newer value, so a spoken correction can take effect
        return self._support(entity, attribute, value) >= self._support(entity, attribute, current)

    def _link(self, observation_ids, fact_id):
        self.db.executemany("UPDATE observations SET fact_id=? WHERE id=?",
                            [(fact_id, i) for i in observation_ids])

    def _replace(self, old, new_fact_id, t):
        self.db.execute("UPDATE facts SET status='superseded', valid_to=? WHERE id=?",
                        (t, old["id"]))
        self.db.execute("UPDATE facts SET status='active', valid_from=? WHERE id=?",
                        (t, new_fact_id))

    def _event(self, kind, entity, attribute, value, t, source, fact_id, observation_id):
        self.db.execute(
            "INSERT INTO events (kind, entity, attribute, value, t, source, fact_id,"
            " observation_id) VALUES (?,?,?,?,?,?,?,?)",
            (kind, entity, attribute, value, t, source, fact_id, observation_id))

    def _conflict(self, kept_fact, other_fact, t, observation_id):
        fact = self.db.execute("SELECT * FROM facts WHERE id=?", (kept_fact,)).fetchone()
        other = self.db.execute("SELECT value FROM facts WHERE id=?", (other_fact,)).fetchone()
        entity, attribute = fact["entity"], fact["attribute"]
        self.db.execute(
            "INSERT INTO conflicts (entity, attribute, t, kept_fact, other_fact, kept_support,"
            " other_support, observation_id) VALUES (?,?,?,?,?,?,?,?)",
            (entity, attribute, t, kept_fact, other_fact,
             self._support(entity, attribute, fact["value"]),
             self._support(entity, attribute, other["value"]), observation_id))
