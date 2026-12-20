#!/usr/bin/env python3
"""
scripts/train_all.py
Trains and evaluates ML models:
1. Intent & specialty classifier
2. Cost regressor vs simple median baseline with GroupKFold
Usage:
    python scripts/train_all.py
"""
import os
import sys
import json

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Add backend directory
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from app.core.database import SessionLocal
from app.models.pricing import PriceRecord
from app.models.facility import Facility, Service
from app.ml.cost.regressor import extract_features, evaluate_model_vs_median_baseline


def train_cost_model_and_evaluate():
    print("[*] Evaluating cost prediction model vs median baseline on public Bhopal tariffs...")
    db = SessionLocal()
    try:
        prices = (
            db.query(PriceRecord)
            .join(Facility)
            .join(Service)
            .filter(PriceRecord.is_active == True)
            .all()
        )

        if not prices or len(prices) < 4:
            print("[!] Insufficient pricing records in DB. Please run python scripts/import_all.py first.")
            return False

        records = []
        for p in prices:
            records.append({
                "facility_id": p.facility_id,
                "facility_type": p.facility.facility_type,
                "emergency_capable": p.facility.emergency_capable,
                "service_category": p.service.category,
                "room_category": p.room_category,
                "typical_paise": p.typical_paise,
                "sample_count": p.sample_count,
            })

        X, y, groups = extract_features(records)
        metrics = evaluate_model_vs_median_baseline(X, y, groups, n_splits=3)

        artifacts_dir = os.path.join(backend_dir, "app", "ml", "artifacts")
        os.makedirs(artifacts_dir, exist_ok=True)
        metrics_path = os.path.join(artifacts_dir, "cost_model_metrics.json")

        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)

        print("\n" + "=" * 65)
        print("  COST MODEL EVALUATION REPORT (Held-out GroupKFold)")
        print("=" * 65)
        print(f"Sample Count       : {metrics['sample_count']}")
        print(f"Provider Groups    : {metrics['group_count']}")
        print(f"ML Model MAE       : ₹{metrics['model_mae_inr']:,.2f}")
        print(f"Median Baseline MAE: ₹{metrics['baseline_mae_inr']:,.2f}")
        print(f"Decision Rule      : {metrics['recommendation']}")
        print(f"Artifacts Saved    : {metrics_path}")
        print("=" * 65)
        return True
    finally:
        db.close()


def main():
    success = train_cost_model_and_evaluate()
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
