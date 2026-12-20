#!/usr/bin/env python3
"""
scripts/reset.py
Drops all tables and re-runs Alembic migrations to head.
Usage:
    python scripts/reset.py
"""
import os
import sys

# Add backend directory
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from app.core.config import settings
from app.core.database import Base, engine
from alembic.config import Config
from alembic import command


def reset_database():
    print(f"[*] Resetting database at: {settings.db_url}")

    if settings.db_url.startswith("sqlite:///"):
        db_file = settings.db_url.replace("sqlite:///", "")
        if os.path.exists(db_file):
            try:
                engine.dispose()
                os.remove(db_file)
                print(f"[+] Removed existing SQLite file: {db_file}")
            except Exception as e:
                print(f"[!] Note on file removal: {e}")
                Base.metadata.drop_all(bind=engine)
    else:
        Base.metadata.drop_all(bind=engine)
        print("[+] Dropped all existing tables.")

    # Run alembic upgrade head
    alembic_cfg = Config(os.path.join(backend_dir, "alembic.ini"))
    alembic_cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
    command.upgrade(alembic_cfg, "head")
    print("[+] Successfully applied all Alembic migrations to HEAD!")


if __name__ == "__main__":
    reset_database()
