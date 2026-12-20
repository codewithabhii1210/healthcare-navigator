#!/usr/bin/env python3
"""
scripts/create_admin.py
Secure first-admin bootstrap command.
Usage:
    python scripts/create_admin.py --email admin@local.test --password "SecretPassword123" --phone "+919876543210"
Or interactively:
    python scripts/create_admin.py
"""
import os
import sys
import argparse
import getpass
import re

# Add backend directory
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal, Base, engine
from app.core.security import hash_password
from app.models.user import User, PatientProfile
from app.models.audit import AuditLog


def validate_password(pwd: str) -> bool:
    if len(pwd) < 8:
        return False
    return True


def create_admin(email: str, password: str, phone: str = None, display_name: str = "System Administrator"):
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Check if user with this email already exists
        existing = db.query(User).filter(User.email == email.lower().strip()).first()
        if existing:
            if existing.role == "admin":
                print(f"[!] Admin user already exists with email: {email}")
                return False
            else:
                existing.role = "admin"
                existing.hashed_password = hash_password(password)
                if phone:
                    existing.phone = phone.strip()
                db.commit()
                print(f"[+] Promoted existing user {email} to admin role.")
                return True

        hashed = hash_password(password)
        admin_user = User(
            email=email.lower().strip(),
            phone=phone.strip() if phone else None,
            hashed_password=hashed,
            role="admin",
            is_active=True,
        )
        db.add(admin_user)
        db.flush()

        profile = PatientProfile(
            user_id=admin_user.id,
            display_name=display_name,
            city="Bhopal",
            preferred_language="en",
        )
        db.add(profile)

        # Audit log entry
        audit = AuditLog(
            user_id=admin_user.id,
            action="bootstrap_admin",
            entity_type="user",
            entity_id=str(admin_user.id),
            changes={"email": admin_user.email, "role": "admin"},
        )
        db.add(audit)
        db.commit()
        print(f"[+] Successfully created admin user: {admin_user.email} (ID: {admin_user.id})")
        return True
    except Exception as e:
        db.rollback()
        print(f"[!] Error creating admin user: {e}")
        return False
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Create the first administrator account.")
    parser.add_argument("--email", help="Admin email address")
    parser.add_argument("--password", help="Admin password (min 8 characters)")
    parser.add_argument("--phone", help="Admin phone number (optional)")
    parser.add_argument("--name", default="System Administrator", help="Display name")

    args = parser.parse_args()

    email = args.email
    if not email:
        email = input("Admin email: ").strip()

    if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
        print("[!] Invalid email address.")
        sys.exit(1)

    password = args.password
    if not password:
        password = getpass.getpass("Admin password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("[!] Passwords do not match.")
            sys.exit(1)

    if not validate_password(password):
        print("[!] Password must be at least 8 characters long.")
        sys.exit(1)

    phone = args.phone

    success = create_admin(email, password, phone, args.name)
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
