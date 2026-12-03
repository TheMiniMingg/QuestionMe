"""Database schema, as an ordered list of migrations.

Rules (see docs/contracts.md):

* Never edit or reorder a migration that has been merged; add a new one at the end.
* Each migration is a tuple of single SQL statements and runs in one transaction.
* ``PRAGMA user_version`` holds the number of the last migration applied.

Each record table stores the full record as JSON in ``body`` plus a few columns copied out of
it for lookups. The JSON is the source of truth; the columns are an index.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    statements: tuple[str, ...]


def _immutable(table: str) -> str:
    return (
        f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{table} are append-only'); END"
    )


_M1 = Migration(
    version=1,
    name="initial records",
    statements=(
        """CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""",
        """CREATE TABLE targets (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            kind TEXT NOT NULL,
            locator TEXT NOT NULL,
            gate_state TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX targets_kind ON targets(kind)",
        """CREATE TABLE snapshots (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            taken_at TEXT NOT NULL,
            parent_id TEXT,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX snapshots_target ON snapshots(target_id, taken_at)",
        """CREATE TABLE decisions (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT REFERENCES targets(id),
            kind TEXT NOT NULL,
            decided_at TEXT NOT NULL,
            instrument TEXT,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX decisions_target ON decisions(target_id, decided_at)",
        "CREATE INDEX decisions_instrument ON decisions(instrument)",
        """CREATE TABLE reviews (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            status TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX reviews_target ON reviews(target_id, created_at)",
        "CREATE INDEX reviews_status ON reviews(status)",
        """CREATE TABLE review_iterations (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            review_id TEXT NOT NULL REFERENCES reviews(id),
            number INTEGER NOT NULL,
            material_change INTEGER NOT NULL,
            body TEXT NOT NULL,
            UNIQUE (review_id, number)
        )""",
        """CREATE TABLE claims (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            snapshot_id TEXT,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX claims_target ON claims(target_id, status)",
        """CREATE TABLE evidence (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            question_id TEXT,
            status TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX evidence_target ON evidence(target_id, status)",
        "CREATE INDEX evidence_question ON evidence(question_id)",
        """CREATE TABLE hypotheses (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            review_id TEXT,
            iteration INTEGER NOT NULL,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            stake_severity TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX hypotheses_target ON hypotheses(target_id, status)",
        "CREATE INDEX hypotheses_review ON hypotheses(review_id, iteration)",
        """CREATE TABLE findings (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            review_id TEXT,
            hypothesis_id TEXT NOT NULL REFERENCES hypotheses(id),
            outcome TEXT NOT NULL,
            severity TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX findings_target ON findings(target_id, created_at)",
        "CREATE INDEX findings_review ON findings(review_id)",
        """CREATE TABLE questions (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT NOT NULL REFERENCES targets(id),
            review_id TEXT,
            hypothesis_id TEXT REFERENCES hypotheses(id),
            status TEXT NOT NULL,
            severity TEXT NOT NULL,
            follow_up_of TEXT,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX questions_target ON questions(target_id, status)",
        "CREATE INDEX questions_review ON questions(review_id)",
        "CREATE INDEX questions_hypothesis ON questions(hypothesis_id)",
        "CREATE INDEX questions_status ON questions(status, severity)",
        """CREATE TABLE responses (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            question_id TEXT NOT NULL REFERENCES questions(id),
            kind TEXT NOT NULL,
            responder_kind TEXT NOT NULL,
            revision_of TEXT,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX responses_question ON responses(question_id, created_at)",
        _immutable("responses"),
        """CREATE TABLE exam_results (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            domain TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            pack_ref TEXT NOT NULL,
            passed INTEGER NOT NULL,
            held_out INTEGER NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX exam_results_model ON exam_results(model, domain, created_at)",
        _immutable("exam_results"),
        """CREATE TABLE cost_records (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            purpose TEXT NOT NULL,
            review_id TEXT,
            cost_micros INTEGER NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX cost_records_review ON cost_records(review_id)",
        "CREATE INDEX cost_records_created ON cost_records(created_at)",
        _immutable("cost_records"),
    ),
)

_M2 = Migration(
    version=2,
    name="problems and memory lookups",
    statements=(
        """CREATE TABLE problems (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            target_id TEXT REFERENCES targets(id),
            earlier_question_id TEXT REFERENCES questions(id),
            occurred_at TEXT NOT NULL,
            severity TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX problems_target ON problems(target_id, occurred_at)",
        "CREATE INDEX problems_question ON problems(earlier_question_id)",
        "CREATE INDEX problems_occurred ON problems(occurred_at)",
        "ALTER TABLE questions ADD COLUMN fingerprint TEXT",
        "CREATE INDEX questions_fingerprint ON questions(target_id, fingerprint)",
        "CREATE INDEX questions_follow_up ON questions(follow_up_of)",
    ),
)

_M3 = Migration(
    version=3,
    name="scheduled runs, deliveries, learning proposals and job state",
    statements=(
        """CREATE TABLE job_runs (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            job TEXT NOT NULL,
            slot TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX job_runs_slot ON job_runs(job, slot)",
        "CREATE INDEX job_runs_status ON job_runs(status, slot)",
        """CREATE TABLE deliveries (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            kind TEXT NOT NULL,
            status TEXT NOT NULL,
            job_run_id TEXT REFERENCES job_runs(id),
            sent_at TEXT,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX deliveries_status ON deliveries(status, kind)",
        "CREATE INDEX deliveries_run ON deliveries(job_run_id)",
        "CREATE INDEX deliveries_sent ON deliveries(kind, sent_at)",
        """CREATE TABLE proposals (
            id TEXT PRIMARY KEY,
            version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            report_month TEXT NOT NULL,
            kind TEXT NOT NULL,
            subject TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            body TEXT NOT NULL
        )""",
        "CREATE INDEX proposals_status ON proposals(status, report_month)",
        "CREATE INDEX proposals_subject ON proposals(subject, status)",
        # Small per-job state kept between runs (a cursor, a fingerprint). Not a record:
        # keyed by job name and key, value is JSON. Written only by questionme.schedule.
        """CREATE TABLE job_state (
            job TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (job, key)
        )""",
    ),
)

#: All migrations, in order. Append only.
MIGRATIONS: tuple[Migration, ...] = (_M1, _M2, _M3)

LATEST_VERSION: int = MIGRATIONS[-1].version


def _check_sequence() -> None:
    for expected, migration in enumerate(MIGRATIONS, start=1):
        if migration.version != expected:
            raise AssertionError(f"migration {migration.name!r} should be version {expected}")


_check_sequence()
