#!/usr/bin/env python3
"""Verify the SQLite database: tables, row counts, and key seeded data."""
import sqlite3
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.dirname(__file__), "..", "backend", "healthcare.db")
db = os.path.abspath(db)
print("db file:", db)
print("size:", os.path.getsize(db), "bytes")

con = sqlite3.connect(db)
cur = con.cursor()
tables = [
    r[0]
    for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
]
print("tables:", len(tables))
total = 0
for t in tables:
    n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    total += n
    if n > 0:
        print(f"  {t:40} {n:>6} rows")
empty = [t for t in tables if cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] == 0]
print("TOTAL rows:", total)
print("empty tables:", len(empty), empty[:10])

# Key seeded data checks
print("\n--- key data ---")
for table, col, needle in [
    ("facilities", "name", "%Chirayu%"),
    ("services", "code", "ORTHO-TKR"),
]:
    try:
        rows = cur.execute(
            f'SELECT * FROM "{table}" WHERE "{col}" LIKE ?', (needle,)
        ).fetchall()
        print(f"  {table} {col} LIKE {needle}: {len(rows)} rows")
    except Exception as e:
        print(f"  {table}: {e}")

# scheme / tariff tables
for t in tables:
    if any(k in t.lower() for k in ("tariff", "scheme", "rate", "source", "audit")):
        n = cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"  {t}: {n}")

con.close()
