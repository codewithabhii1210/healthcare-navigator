#!/usr/bin/env python3
"""
scripts/import_all.py
Reproducible, idempotent public data import pipeline for Bhopal healthcare facilities,
services, official scheme rules (PM-JAY / CGHS), and published provider tariffs.
Usage:
    python scripts/import_all.py [--force-snapshot]
"""
import os
import sys
import argparse

# Add backend directory
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal, Base, engine
from app.models.facility import Facility, Specialty, Service
from app.models.pricing import PriceRecord, Scheme
from app.models.source import SourceRegister
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs


def run_all_imports(force_snapshot: bool = False):
    print("=" * 65)
    print("  HEALTHCARE NAVIGATOR — PUBLIC DATA IMPORT PIPELINE")
    print("=" * 65)

    # Ensure tables exist (idempotent — skip if Alembic already created them)
    try:
        Base.metadata.create_all(bind=engine, checkfirst=True)
    except Exception:
        pass  # Tables already exist from Alembic migration
    db = SessionLocal()

    try:
        # Step 1: Specialties and Services
        print("[1/4] Seeding clinical specialties & core services...")
        services = seed_specialties_and_services(db)
        print(f"      -> {len(services)} services registered.")

        # Step 2: OpenStreetMap Facilities
        print("[2/4] Importing OpenStreetMap Bhopal facilities...")
        osm_res = import_osm_facilities(db, force_snapshot=force_snapshot)
        print(f"      -> {osm_res['total_facilities']} facilities indexed (source: {osm_res['source']}).")

        # Step 3: Government Schemes (PM-JAY & CGHS)
        print("[3/4] Importing official scheme benefit rules (PM-JAY & CGHS)...")
        scheme_res = import_cghs_and_pmjay_schemes(db)
        print(f"      -> {len(scheme_res['schemes_synced'])} scheme policies indexed.")

        # Step 4: Published Provider Tariffs
        print("[4/4] Importing published provider tariffs & reference rates...")
        tariff_res = import_provider_tariffs(db)
        print(f"      -> {tariff_res['total_prices']} price records indexed.")

        # Print final source register summary
        print("\n" + "-" * 65)
        print(f"{'Source Key':<18} | {'Records':<8} | {'Status':<12} | {'License'}")
        print("-" * 65)
        sources = db.query(SourceRegister).all()
        for s in sources:
            lic = s.license[:24] if s.license else "Public"
            print(f"{s.source_key:<18} | {s.record_count:<8} | {s.last_sync_status:<12} | {lic}")
        print("-" * 65)
        print("[+] Public data import completed successfully!")
        return True
    except Exception as e:
        print(f"[!] Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Run public healthcare data importers.")
    parser.add_argument("--force-snapshot", action="store_true", help="Force using local ODbL snapshot")
    args = parser.parse_args()

    success = run_all_imports(force_snapshot=args.force_snapshot)
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
