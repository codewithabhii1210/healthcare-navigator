#!/usr/bin/env python3
"""
scripts/seed_demo.py
OPT-IN DEMO SEED SCRIPT (DEMO DATA ONLY).
This script seeds a single demonstration patient account and an active care plan
for the 3-minute hackathon demo walkthrough.
Fresh setups DO NOT run this automatically, ensuring clean accounts show empty plans.
Usage:
    python scripts/seed_demo.py
"""
import os
import sys
from datetime import datetime, timezone, timedelta

# Add backend directory
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models.user import User, PatientProfile, Consent
from app.models.facility import Facility, Service
from app.models.pricing import PriceRecord
from app.models.estimate import Estimate, Plan, PlanTask
from imports.osm_importer import import_osm_facilities
from imports.cghs_pmjay_importer import seed_specialties_and_services, import_cghs_and_pmjay_schemes
from imports.provider_tariff_importer import import_provider_tariffs


def seed_demo_journey():
    print("[*] Running opt-in demo data seeding for hackathon walkthrough...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Ensure catalog is populated
        seed_specialties_and_services(db)
        import_osm_facilities(db, force_snapshot=True)
        import_cghs_and_pmjay_schemes(db)
        import_provider_tariffs(db)

        # 2. Create Demo Patient Account
        demo_email = "demo.patient@swasthya.local"
        patient = db.query(User).filter(User.email == demo_email).first()
        if not patient:
            patient = User(
                email=demo_email,
                phone="+919876500001",
                hashed_password=hash_password("DemoPatient123!"),
                role="patient",
                is_active=True,
            )
            db.add(patient)
            db.flush()

            profile = PatientProfile(
                user_id=patient.id,
                display_name="Ramesh Sharma",
                age=58,
                city="Bhopal",
                locality="Kolar Road",
                pincode="462042",
                preferred_language="hi",
                default_budget_paise=3000000,  # ₹30,000
                health_notes="Severe osteoarthritis right knee joint. Hypertension on regular medication.",
            )
            db.add(profile)

            # Consents
            c1 = Consent(user_id=patient.id, consent_type="terms", granted=True)
            c2 = Consent(user_id=patient.id, consent_type="privacy", granted=True)
            db.add_all([c1, c2])

        # 3. Create Sample Knee Replacement Plan
        case_id = "CASE-BHOPAL-TKR"
        chirayu = db.query(Facility).filter(Facility.name.ilike("%Chirayu%")).first()
        tkr_svc = db.query(Service).filter(Service.code == "ORTHO-TKR").first()

        existing_plan = db.query(Plan).filter(Plan.case_id == case_id).first()
        if not existing_plan and chirayu and tkr_svc:
            # Create Accepted Estimate
            est = Estimate(
                case_id=case_id,
                user_id=patient.id,
                service_id=tkr_svc.id,
                facility_id=chirayu.id,
                room_category="general",
                status="accepted",
                estimate_version=1,
                gross_paise=2700000,  # Gross typical ₹27,000
                scheme_benefit_paise=500000,  # ₹5,000 PM-JAY benefit scenario
                net_out_of_pocket_paise=2200000,  # ₹22,000 net payable
                breakdown={
                    "package_base_paise": 2400000,
                    "medicines_paise": 200000,
                    "followup_paise": 100000,
                    "diagnostics_included_in_package": True,
                },
                evidence_quality="verified",
                ml_used=True,
                ml_predicted_paise=2685000,
                ml_baseline_paise=2700000,
            )
            db.add(est)
            db.flush()

            plan = Plan(
                case_id=case_id,
                user_id=patient.id,
                facility_id=chirayu.id,
                service_id=tkr_svc.id,
                status="active",
                accepted_estimate_id=est.id,
                budget_paise=3000000,
                actual_expenses_paise=0,
            )
            db.add(plan)
            db.flush()

            now = datetime.now()
            tasks = [
                PlanTask(
                    plan_id=plan.id,
                    title_en="Senior Joint Replacement Surgeon Consultation",
                    title_hi="वरिष्ठ जोड़ प्रत्यारोपण सर्जन परामर्श",
                    task_type="consultation",
                    scheduled_date=(now + timedelta(days=2)).strftime("%Y-%m-%d"),
                    reminder_time=(now + timedelta(days=1, hours=9)).isoformat(),
                    status="completed",
                    notes="X-rays reviewed. Confirmed Grade-4 OA. Approved for TKR general package.",
                    estimated_paise=80000,
                    actual_paise=80000,
                ),
                PlanTask(
                    plan_id=plan.id,
                    title_en="Pre-Operative Investigations (CBC, Chest X-Ray, Blood Sugar)",
                    title_hi="ऑपरेशन पूर्व नियमित जांच (सीबीसी, एक्स-रे)",
                    task_type="test",
                    scheduled_date=(now + timedelta(days=4)).strftime("%Y-%m-%d"),
                    reminder_time=(now + timedelta(days=3, hours=9)).isoformat(),
                    status="pending",
                    notes="Fasting required 12 hours prior to test.",
                    estimated_paise=150000,
                    actual_paise=0,
                ),
                PlanTask(
                    plan_id=plan.id,
                    title_en="Hospital Admission & Unilateral Knee Replacement Surgery",
                    title_hi="अस्पताल भर्ती एवं घुटना प्रत्यारोपण ऑपरेशन",
                    task_type="admission",
                    scheduled_date=(now + timedelta(days=7)).strftime("%Y-%m-%d"),
                    reminder_time=(now + timedelta(days=6, hours=18)).isoformat(),
                    status="pending",
                    notes="General ward all-inclusive tariff package confirmed.",
                    estimated_paise=2470000,
                    actual_paise=0,
                ),
                PlanTask(
                    plan_id=plan.id,
                    title_en="Post-Operative Physiotherapy & Rehabilitation Review",
                    title_hi="ऑपरेशन पश्चात फिजियोथेरेपी एवं फॉलो-अप",
                    task_type="followup",
                    scheduled_date=(now + timedelta(days=17)).strftime("%Y-%m-%d"),
                    reminder_time=(now + timedelta(days=16, hours=10)).isoformat(),
                    status="pending",
                    notes="Suture removal and gait rehabilitation check.",
                    estimated_paise=100000,
                    actual_paise=0,
                ),
            ]
            db.add_all(tasks)

        db.commit()
        print("\n" + "=" * 65)
        print("  DEMO ACCOUNT SEEDED SUCCESSFULLY")
        print("=" * 65)
        print(f"Demo Patient Email : {demo_email}")
        print("Demo Password      : DemoPatient123!")
        print(f"Sample Case ID     : {case_id}")
        print("Service            : Total Knee Replacement (ORTHO-TKR)")
        print("Facility           : Chirayu Health City, Bhopal")
        print("=" * 65)
        return True
    except Exception as e:
        print(f"[!] Seeding failed: {e}")
        return False
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_journey()
