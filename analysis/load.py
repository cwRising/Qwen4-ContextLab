"""Stream one JSONL ledger through in-memory SQLite and emit CSV."""

import csv
import json
import sqlite3
import sys
from pathlib import Path


def aggregate(stream, query):
    db = sqlite3.connect(":memory:")
    fields = (
        "id cell status answerable verified abstained elapsed_s language depth".split()
    )
    db.execute(
        "CREATE TABLE results (id TEXT PRIMARY KEY,cell,status,answerable,verified,abstained,elapsed_s,language,depth)"
    )
    with db:
        for line in stream:
            r = json.loads(line)
            db.execute(
                "INSERT INTO results VALUES(?,?,?,?,?,?,?,?,?)",
                tuple(r.get(k) for k in fields),
            )
    cur = db.execute(Path(__file__).with_name(query + ".sql").read_text())
    yield [v[0] for v in cur.description]
    yield from cur
    db.close()


if __name__ == "__main__":
    if sys.argv[1:] not in (["by_depth"], ["by_cell"]):
        sys.exit("Usage: load.py by_cell|by_depth < results.jsonl")
    csv.writer(sys.stdout).writerows(aggregate(sys.stdin, sys.argv[1]))
