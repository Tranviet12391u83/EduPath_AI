"""K14.5: SQLite schema. Initialization is explicit."""

import argparse
import sqlite3
from pathlib import Path

DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "08_Database"
    / "edupath_k14.sqlite3"
)

EXPECTED_TABLES = {
    "accounts",
    "advisors",
    "students",
    "advisor_student_assignments",
    "student_progress",
    "consultation_history",
}

SCHEMA = """
CREATE TABLE accounts (
    user_id TEXT PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('student', 'advisor')),
    password_hash TEXT NOT NULL CHECK (length(password_hash) >= 20),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (
        (role = 'student' AND length(user_id) = 8
         AND user_id NOT GLOB '*[^0-9]*')
        OR
        (role = 'advisor' AND length(user_id) = 10
         AND substr(user_id, 1, 2) = 'gv'
         AND substr(user_id, 3) NOT GLOB '*[^0-9]*')
    )
);

CREATE TABLE advisors (
    advisor_id TEXT PRIMARY KEY REFERENCES accounts(user_id),
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE students (
    student_id TEXT PRIMARY KEY REFERENCES accounts(user_id),
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    major TEXT NOT NULL CHECK (length(trim(major)) > 0),
    cohort INTEGER NOT NULL
        CHECK (typeof(cohort) = 'integer' AND cohort >= 13),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_students_cohort ON students(cohort);

CREATE TABLE advisor_student_assignments (
    advisor_id TEXT NOT NULL REFERENCES advisors(advisor_id),
    student_id TEXT NOT NULL REFERENCES students(student_id),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (advisor_id, student_id)
);

CREATE INDEX idx_assignments_student
    ON advisor_student_assignments(student_id);

CREATE TABLE student_progress (
    student_id TEXT PRIMARY KEY REFERENCES students(student_id),
    progress_percent REAL NOT NULL DEFAULT 0
        CHECK (
            typeof(progress_percent) IN ('integer', 'real')
            AND progress_percent >= 0
            AND progress_percent <= 100
        ),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE consultation_history (
    note_id INTEGER PRIMARY KEY AUTOINCREMENT,
    advisor_id TEXT NOT NULL,
    student_id TEXT NOT NULL,
    note TEXT NOT NULL CHECK (length(trim(note)) > 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (advisor_id, student_id)
        REFERENCES advisor_student_assignments(
            advisor_id, student_id
        )
);

CREATE INDEX idx_consultation_student_date
    ON consultation_history(student_id, created_at);

CREATE TRIGGER consultation_requires_active_assignment
BEFORE INSERT ON consultation_history
FOR EACH ROW
WHEN NOT EXISTS (
    SELECT 1 FROM advisor_student_assignments
    WHERE advisor_id = NEW.advisor_id
      AND student_id = NEW.student_id
      AND is_active = 1
)
BEGIN
    SELECT RAISE(
        ABORT,
        'active advisor assignment required'
    );
END;

PRAGMA user_version = 1;
"""


def inspect_database():
    """Read-only validation. Does not create a database."""
    if not DB_PATH.is_file():
        return False

    try:
        with sqlite3.connect(
            DB_PATH.as_uri() + "?mode=ro",
            uri=True
        ) as db:
            tables = {
                row[0]
                for row in db.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table'"
                )
            }

            version = db.execute(
                "PRAGMA user_version"
            ).fetchone()[0]

            integrity = db.execute(
                "PRAGMA quick_check"
            ).fetchone()[0]

            fk_errors = db.execute(
                "PRAGMA foreign_key_check"
            ).fetchone()

            return (
                EXPECTED_TABLES.issubset(tables)
                and version == 1
                and integrity == "ok"
                and fk_errors is None
            )

    except (sqlite3.Error, OSError, ValueError):
        return False


def initialize_database():
    """Only creates a new database; never overwrites one."""
    if DB_PATH.exists():
        if inspect_database():
            print("K14.5 DATABASE: ALREADY READY")
            return
        raise RuntimeError(
            "Existing database has an unexpected schema. "
            "No changes made."
        )

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)

    if not inspect_database():
        raise RuntimeError("Database verification failed")

    print("K14.5 DATABASE: CREATED AND READY")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["init", "check"])
    args = parser.parse_args()

    if args.action == "init":
        initialize_database()
    else:
        ready = inspect_database()
        print(
            "K14.5 DATABASE:",
            "PASS" if ready else "FAIL"
        )
        raise SystemExit(0 if ready else 1)