"""Inside the sandbox. Execute the candidate query on fresh in-memory databases."""
import json
from pathlib import Path
import sqlite3
import sys

query = Path("winners.sql").read_text()
schema = Path("schema.sql").read_text()
results = []
for case in json.load(sys.stdin):
    db = sqlite3.connect(":memory:")
    db.executescript(schema)
    db.executemany("INSERT INTO events VALUES (:tenant,:job,:attempt,:start,:end,:status,:tokens)",
                   case["events"])
    db.execute("PRAGMA query_only=ON")
    results.append(db.execute(query, {"lo": case["lo"], "hi": case["hi"]}).fetchall())
    db.close()
json.dump(results, sys.stdout)
