"""Reading side of the memory. Every known answer carries observation ids."""

from .schema import MUTABLE, Answer, Conflict, Event, Fact, Observation

OBSERVATION_COLUMNS = "id, entity, attribute, value, t, source, confidence, evidence"
FOREVER = float("inf")


class Retriever:
    db = None  # sqlite3 connection, set by Memory

    def ask(self, entity, attribute, at=None):
        """What is (or was, at time `at`) the value? Unknown if nothing was verified."""
        if at is None:
            row = self.db.execute(
                "SELECT * FROM facts WHERE entity=? AND attribute=? AND status='active'",
                (entity, attribute),
            ).fetchone()
        else:
            row = self.db.execute(
                "SELECT * FROM facts WHERE entity=? AND attribute=? AND status!='rejected'"
                " AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)",
                (entity, attribute, at, at),
            ).fetchone()
        if row is None:
            return Answer()
        upto = FOREVER if at is None else at
        evidence = self._evidence(row["id"], upto_t=upto)
        last_seen = self.observation(evidence[-1]).t
        return Answer(True, row["value"], self._confidence(row, upto), evidence,
                      row["valid_from"], last_seen)

    def find(self, **attributes):
        """Entities whose current facts match all given values. Several matches stay several."""
        found = {r[0] for r in self.db.execute("SELECT entity FROM facts WHERE status='active'")}
        for attribute, value in attributes.items():
            found &= {r[0] for r in self.db.execute(
                "SELECT entity FROM facts WHERE status='active' AND attribute=? AND value=?",
                (attribute, value))}
        return sorted(found)

    def history(self, entity, attribute):
        rows = self.db.execute(
            "SELECT * FROM facts WHERE entity=? AND attribute=? ORDER BY valid_from, id",
            (entity, attribute),
        ).fetchall()
        return [Fact(r["value"], r["status"], r["valid_from"], r["valid_to"],
                     self._confidence(r), self._evidence(r["id"])) for r in rows]

    def events(self, entity=None, kind=None, source=None, since=None, until=None):
        filters = [("entity=?", entity), ("kind=?", kind), ("source=?", source),
                   ("t>=?", since), ("t<=?", until)]
        used = [(sql, v) for sql, v in filters if v is not None]
        where = " WHERE " + " AND ".join(sql for sql, _ in used) if used else ""
        rows = self.db.execute(
            f"SELECT * FROM events{where} ORDER BY t, id", [v for _, v in used]
        ).fetchall()
        return [Event(r["kind"], r["entity"], r["attribute"], r["value"], r["t"], r["source"],
                      self._evidence(r["fact_id"], upto_id=r["observation_id"])) for r in rows]

    def conflicts(self, entity=None):
        rows = self.db.execute(
            "SELECT c.*, k.value AS kept, o.value AS other FROM conflicts c"
            " JOIN facts k ON k.id=c.kept_fact JOIN facts o ON o.id=c.other_fact"
            " WHERE ?1 IS NULL OR c.entity=?1 ORDER BY c.id",
            (entity,),
        ).fetchall()
        return [Conflict(r["entity"], r["attribute"], r["t"], r["kept"], r["other"],
                         r["kept_support"], r["other_support"],
                         self._evidence(r["kept_fact"], upto_id=r["observation_id"]),
                         self._evidence(r["other_fact"], upto_id=r["observation_id"]))
                for r in rows]

    def working(self, seconds=5.0, now=None):
        """The last few seconds, verified or not."""
        if now is None:
            now = self.db.execute("SELECT max(t) FROM observations").fetchone()[0]
        if now is None:
            return []
        rows = self.db.execute(
            f"SELECT {OBSERVATION_COLUMNS} FROM observations WHERE t>=? AND t<=? ORDER BY id",
            (now - seconds, now))
        return [Observation(*r) for r in rows]

    def observation(self, observation_id):
        row = self.db.execute(
            f"SELECT {OBSERVATION_COLUMNS} FROM observations WHERE id=?", (observation_id,)
        ).fetchone()
        return Observation(*row) if row else None

    def _evidence(self, fact_id, upto_t=FOREVER, upto_id=FOREVER):
        rows = self.db.execute(
            "SELECT id FROM observations WHERE fact_id=? AND t<=? AND id<=? ORDER BY id",
            (fact_id, upto_t, upto_id))
        return [r[0] for r in rows]

    def _support(self, entity, attribute, value, upto=FOREVER):
        """Summed confidence of all believed observations of one value."""
        return self.db.execute(
            "SELECT total(confidence) FROM observations WHERE entity=? AND attribute=?"
            " AND value=? AND fact_id IS NOT NULL AND t<=?",
            (entity, attribute, value, upto)).fetchone()[0]

    def _confidence(self, fact, upto=FOREVER):
        """own / (own + against + 1). Only fixed attributes have evidence against."""
        if fact["attribute"] in MUTABLE:
            own = self.db.execute(
                "SELECT total(confidence) FROM observations WHERE fact_id=? AND t<=?",
                (fact["id"], upto)).fetchone()[0]
            return own / (own + 1)
        own = self._support(fact["entity"], fact["attribute"], fact["value"], upto)
        total = self.db.execute(
            "SELECT total(confidence) FROM observations WHERE entity=? AND attribute=?"
            " AND fact_id IS NOT NULL AND t<=?",
            (fact["entity"], fact["attribute"], upto)).fetchone()[0]
        return own / (total + 1)
