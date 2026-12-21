#!/usr/bin/env python3
"""Full round-trip test: connect, write, read, delete in an explicit database."""
import sys
import io
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pymongo import MongoClient

URI = (
    "mongodb+srv://abhisingh12102007_db_user:DtyoPtaN8IF0jcfe@"
    "cluster0.bsgskfj.mongodb.net/healthcare_navigator"
)

client = MongoClient(URI, serverSelectionTimeoutMS=15000)
db = client["healthcare_navigator"]

print("server version:", client.server_info()["version"])

# WRITE
doc = {"_kind": "connectivity_test", "ts": time.time(), "ok": True}
res = db.connection_tests.insert_one(doc)
print("WRITE  -> inserted id:", res.inserted_id)

# READ
found = db.connection_tests.find_one({"_id": res.inserted_id})
print("READ   ->", found is not None, found and found["ok"])

# COUNT
print("COUNT  ->", db.connection_tests.estimated_document_count(), "docs")

# DELETE (cleanup)
db.connection_tests.delete_one({"_id": res.inserted_id})
print("DELETE ->", db.connection_tests.estimated_document_count(), "docs left")

print("collections:", db.list_collection_names())
client.close()
print("ROUND TRIP OK")
