"""The map: one SQLite file inside the folder with the books."""

import json
import sqlite3
from pathlib import Path

from pymarauder import MapError

FILE = "marauders-map.db"
VERSION = 1  # goes up when the tables change

TABLES = """
CREATE TABLE books (
    id    INTEGER PRIMARY KEY,
    file  TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    pages INTEGER NOT NULL
);
CREATE TABLE passages (
    id      INTEGER PRIMARY KEY,
    book_id INTEGER NOT NULL REFERENCES books (id),
    page    INTEGER NOT NULL,              -- where it starts, as a PDF viewer counts
    last    INTEGER NOT NULL,              -- where it ends
    section TEXT NOT NULL,                 -- chapter › section, or empty
    text    TEXT NOT NULL
);
CREATE TABLE ideas (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    also  TEXT NOT NULL,                   -- other names for it, as a JSON list
    found INTEGER NOT NULL,                -- in how many passages it comes up
    place REAL NOT NULL                    -- where books introduce it: 0 the start, 1 the end
);
CREATE TABLE readings (                    -- where to read about an idea
    idea_id    INTEGER NOT NULL REFERENCES ideas (id),
    passage_id INTEGER NOT NULL REFERENCES passages (id),
    explains   REAL NOT NULL,              -- Jev, 0 to 1: does it explain the idea?
    PRIMARY KEY (idea_id, passage_id)
) WITHOUT ROWID;
CREATE TABLE arrows (                      -- learn `first` before `second`
    first    INTEGER NOT NULL REFERENCES ideas (id),
    second   INTEGER NOT NULL REFERENCES ideas (id),
    strength REAL NOT NULL,                -- Jev, 0 to 1
    rounds   INTEGER NOT NULL,             -- how often it had to look
    evidence TEXT NOT NULL,                -- passage numbers, best first, as a JSON list
    PRIMARY KEY (first, second)
) WITHOUT ROWID;
CREATE TABLE answers (                     -- every answer from Jev, so nothing is paid for twice
    question TEXT PRIMARY KEY,             -- a fingerprint of all that Jev was given
    answer   TEXT NOT NULL,
    tokens   INTEGER NOT NULL
) WITHOUT ROWID;
"""
MADE = ("arrows", "readings", "ideas", "passages", "books")  # replaced by every build


def open_map(folder, create=False):
    path = Path(folder).expanduser() / FILE
    if not create and not path.exists():
        raise MapError(f"There is no map yet. Make one first: marauders-map build {folder}")
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version == 0:
        db.executescript(f"BEGIN; {TABLES} PRAGMA user_version = {VERSION}; COMMIT;")
    elif version != VERSION:
        db.close()
        raise MapError(f"This map was made by another version of Marauders-map: {path}")
    return db


def save_map(db, books, passages, ideas, readings, arrows):
    """Replace the whole map in one go, so a stopped build never leaves half a map."""
    with db:
        for table in MADE:
            db.execute(f"DELETE FROM {table}")
        db.executemany("INSERT INTO books VALUES (?, ?, ?, ?)", books)
        db.executemany("INSERT INTO passages VALUES (?, ?, ?, ?, ?, ?)", passages)
        db.executemany(
            "INSERT INTO ideas VALUES (?, ?, ?, ?, ?)",
            [(i, name, json.dumps(also), found, place) for i, name, also, found, place in ideas],
        )
        db.executemany("INSERT INTO readings VALUES (?, ?, ?)", readings)
        db.executemany(
            "INSERT INTO arrows VALUES (?, ?, ?, ?, ?)",
            [(a, b, strength, n, json.dumps(proof)) for a, b, strength, n, proof in arrows],
        )
