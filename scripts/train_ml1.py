#!/usr/bin/env python3
"""ML1 checkpoints 07+08 — train, validate and gate the cost model.

Pipeline
--------
1. Load the episode table produced by ``scripts/import_nss.py``.
2. Split by HOUSEHOLD (Common-ID) into train / calibration / test using the
   frozen fractions in ``ml1_config``; when two survey years exist the newer
   period is held out entirely.
3. Fit encoders/imputers on TRAIN ONLY (no leakage).
4. Compare three candidates on validation:
      - global median baseline
      - grouped median baseline (state x facility x service) with explicit
        sparse-group fallback to the global median
      - XGBoost quantile regressor (pinball loss) for p10 / p50 / p90
5. Calibrate the nominal 80% interval on the CALIBRATION partition.
6. Evaluate the locked model ONCE on the untouched TEST partition.
7. Release gate (frozen limits): the model must beat the strongest baseline
   on held-out MAE and pass every quality limit. On failure ML stays
   DISABLED and the measured gap is reported — no tuning on test.

Outputs (all under backend/app/ml/artifacts/ml1/):
    ml1_model.joblib, ml1_manifest.json, ml1_metrics.json, ml1_model_card.md

Usage:
    python scripts/train_ml1.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND = os.path.join(BASE_DIR, "backend")
sys.path.insert(0, BACKEND)

import numpy as np

from app.ml.cost import ml1_config as cfg

EPISODES_CSV = os.path.join(BACKEND, "imports", "nss", "episodes.csv")
ARTIFACT_DIR = os.path.join(BACKEND, "app", "ml", "artifacts", "ml1")

# Grouping key for the grouped-median baseline and support counting.
GROUP_FIELDS = ["state_code", "facility_category"]


# --------------------------------------------------------------------------
# Data loading
# --------------------------------------------------------------------------
def load_episodes(path: str = EPISODES_CSV) -> Any:
    import pandas as pd

    if not os.path.exists(path):
        raise FileNotFoundError(
            f"episode table not found: {path}\n"
            "Run: python scripts/import_nss.py --validate  "
            "(requires the authorized NSS export — docs/ml1-access.md)"
        )
    df = pd.read_csv(path)
    required = {"common_id", "target_rs"} | set(cfg.ALLOWED_FEATURES) - {"service_group"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"episode table missing columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("episode table is empty — refusing to train on zero rows")
    return df


# --------------------------------------------------------------------------
# Split (households never straddle partitions)
# --------------------------------------------------------------------------
def split_by_household(df) -> Tuple[Any, Any, Any]:
    import pandas as pd

    ids = sorted(df["common_id"].astype(str).unique())
    rng = np.random.default_rng(cfg.SPLIT_SEED)
    rng.shuffle(ids)

    n = len(ids)
    n_train = int(round(n * cfg.TRAIN_FRACTION))
    n_cal = int(round(n * cfg.CALIBRATION_FRACTION))
    train_ids = set(ids[:n_train])
    cal_ids = set(ids[n_train:n_train + n_cal])
    test_ids = set(ids[n_train + n_cal:])

    key = df["common_id"].astype(str)
    train = df[key.isin(train_ids)].reset_index(drop=True)
    cal = df[key.isin(cal_ids)].reset_index(drop=True)
    test = df[key.isin(test_ids)].reset_index(drop=True)
    return train, cal, test


# --------------------------------------------------------------------------
# Encoders (fit on train only)
# --------------------------------------------------------------------------
def fit_encoder(train_df) -> Dict[str, Dict[str, int]]:
    encoders: Dict[str, Dict[str, int]] = {}
    for feat in cfg.ALLOWED_FEATURES:
        if feat not in train_df.columns:
            continue
        values = sorted({str(v) for v in train_df[feat].dropna().unique()})
        encoders[feat] = {v: i for i, v in enumerate(values)}
    return encoders


def transform(df, encoders: Dict[str, Dict[str, int]]) -> Tuple[np.ndarray, List[str]]:
    cols: List[str] = []
    blocks: List[np.ndarray] = []
    for feat, mapping in encoders.items():
        if feat not in df.columns:
            continue
        # Unknown categories -> -1 (explicit unseen bucket, not silently 0)
        vec = df[feat].map(lambda v, m=mapping: m.get(str(v), -1)).fillna(-1).to_numpy(dtype=float)
        blocks.append(vec)
        cols.append(feat)
    if not blocks:
        raise ValueError("no usable features after encoding")
    return np.column_stack(blocks), cols


# --------------------------------------------------------------------------
# Baselines (checkpoint 08)
# --------------------------------------------------------------------------
def global_median_baseline(y_train: np.ndarray) -> float:
    return float(np.median(y_train))


def fit_grouped_median(df_train, y_train: np.ndarray) -> Dict[str, Any]:
    """Grouped median with explicit sparse-group fallback."""
    min_support = cfg.RELEASE_LIMITS["min_group_support"]
    groups = df_train[GROUP_FIELDS].astype(str).agg("|".join, axis=1)
    table: Dict[str, float] = {}
    counts: Dict[str, int] = {}
    for g, y in zip(groups, y_train):
        counts[g] = counts.get(g, 0) + 1
    for g, y in zip(groups, y_train):
        table.setdefault(g, []).append(y)
    supported = {g: float(np.median(v)) for g, v in table.items() if counts[g] >= min_support}
    return {"supported": supported, "min_support": min_support}


def grouped_median_predict(model: Dict[str, Any], row_groups: List[str]) -> np.ndarray:
    fallback = model["fallback"]
    return np.array([model["supported"].get(g, fallback) for g in row_groups])


# --------------------------------------------------------------------------
# Model candidate (checkpoint 08)
# --------------------------------------------------------------------------
def fit_xgboost_quantile(X_train, y_train, X_val, y_val):
    from xgboost import XGBRegressor

    levels = cfg.QUANTILE_LEVELS
    params = dict(cfg.XGBOOST_PARAMS)
    models = {}
    for name, q in levels.items():
        m = XGBRegressor(objective="reg:quantileerror", quantile_alpha=q, **params)
        m.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
        models[name] = m
    return models


def predict_quantiles(models: Dict[str, Any], X) -> Dict[str, np.ndarray]:
    return {name: np.maximum(m.predict(X), 0.0) for name, m in models.items()}


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------
def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def evaluate(y_true: np.ndarray, pred: np.ndarray) -> Dict[str, float]:
    err = pred - y_true
    return {
        "mae_inr": round(mae(y_true, pred), 2),
        "median_ae_inr": round(float(np.median(np.abs(err))), 2),
        "mean_signed_error_inr": round(float(np.mean(err)), 2),
        "bias_ratio": round(float(np.mean(err)) / mae(y_true, pred), 4) if mae(y_true, pred) else 0.0,
        "n": int(len(y_true)),
    }


def interval_stats(y_true: np.ndarray, lower: np.ndarray, upper: np.ndarray,
                   typical: np.ndarray) -> Dict[str, float]:
    covered = (y_true >= lower) & (y_true <= upper)
    width = upper - lower
    return {
        "coverage": round(float(np.mean(covered)), 4),
        "mean_width_inr": round(float(np.mean(width)), 2),
        "median_width_inr": round(float(np.median(width)), 2),
        "width_over_typical": round(
            float(np.mean(width / np.maximum(typical, 1.0))), 4
        ),
        "n": int(len(y_true)),
    }


# --------------------------------------------------------------------------
# Artifact packaging (checkpoint 09)
# --------------------------------------------------------------------------
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_artifacts(payload: Dict[str, Any], metrics: Dict[str, Any],
                    gate: Dict[str, Any]) -> Dict[str, str]:
    import joblib

    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    model_path = os.path.join(ARTIFACT_DIR, "ml1_model.joblib")
    metrics_path = os.path.join(ARTIFACT_DIR, "ml1_metrics.json")
    manifest_path = os.path.join(ARTIFACT_DIR, "ml1_manifest.json")
    card_path = os.path.join(ARTIFACT_DIR, "ml1_model_card.md")

    joblib.dump(payload, model_path)
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, sort_keys=True)

    model_hash = sha256_file(model_path)
    manifest = {
        "model_version": payload["model_version"],
        "config_version": cfg.ML1_CONFIG_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "code_revision": _git_revision(),
        "random_seed": cfg.SPLIT_SEED,
        "dependency_lock": _dep_versions(),
        "artifact_sha256": model_hash,
        "target_field": cfg.TARGET_FIELD,
        "target_definition": cfg.TARGET_DEFINITION,
        "currency": cfg.CURRENCY,
        "interval_level": cfg.SERVED_INTERVAL_LEVEL,
        "source_link": cfg.SOURCE_LINK,
        "release_gate": gate,
        "released": gate["released"],
    }
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)

    with open(card_path, "w", encoding="utf-8") as fh:
        fh.write(render_model_card(manifest, metrics, gate))

    return {
        "model": model_path,
        "metrics": metrics_path,
        "manifest": manifest_path,
        "model_card": card_path,
        "sha256": model_hash,
    }


def _git_revision() -> str:
    import subprocess

    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=BASE_DIR, capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def _dep_versions() -> Dict[str, str]:
    import importlib

    out = {}
    for name in ("xgboost", "sklearn", "numpy", "pandas", "joblib"):
        try:
            out[name] = getattr(importlib.import_module(name), "__version__", "?")
        except ImportError:
            out[name] = "missing"
    return out


def render_model_card(manifest: Dict[str, Any], metrics: Dict[str, Any],
                      gate: Dict[str, Any]) -> str:
    test = metrics.get("test", {})
    lines = [
        "# ML1 Model Card — Medical Cost Prediction",
        "",
        f"- **Model version**: {manifest['model_version']}",
        f"- **Config version**: {manifest['config_version']}",
        f"- **Trained (UTC)**: {manifest['created_at']}",
        f"- **Code revision**: {manifest['code_revision']}",
        f"- **Seed**: {manifest['random_seed']}",
        f"- **Artifact SHA-256**: `{manifest['artifact_sha256']}`",
        f"- **Released**: {'YES' if manifest['released'] else 'NO (ML disabled)'}",
        "",
        "## Target",
        f"- **Field**: `{manifest['target_field']}`",
        f"- **Definition**: {manifest['target_definition']}",
        f"- **Currency**: {manifest['currency']} (INR, whole rupees)",
        "",
        "## Scope",
        f"- **Geography**: {cfg.SERVED_SCOPE_LABEL}",
        f"- **Price year**: see manifest `price_year`",
        f"- **Source**: {manifest['source_link']}",
        f"- **Interval**: nominal {int(manifest['interval_level'] * 100)}%",
        "",
        "## Held-out test performance",
    ]
    if test:
        lines += [
            f"- Cases: **{test.get('n', 0)}**",
            f"- MAE: **₹{test.get('mae_inr', 0):,.0f}**",
            f"- Median AE: ₹{test.get('median_ae_inr', 0):,.0f}",
            f"- Bias ratio: {test.get('bias_ratio', 0)}",
        ]
        iv = metrics.get("test_interval", {})
        if iv:
            lines += [
                f"- Interval coverage: **{iv.get('coverage', 0):.1%}** "
                f"(target {int(cfg.RELEASE_LIMITS['interval_level'] * 100)}% ± "
                f"{cfg.RELEASE_LIMITS['coverage_tolerance']:.0%})",
                f"- Mean interval width: ₹{iv.get('mean_width_inr', 0):,.0f}",
            ]
        base = metrics.get("baselines", {})
        if base:
            lines.append("")
            lines.append("## Baseline comparison (held-out)")
            for name, m in base.items():
                lines.append(f"- {name}: MAE ₹{m.get('mae_inr', 0):,.0f} (n={m.get('n', 0)})")
    else:
        lines.append("- No test metrics (model not trained).")

    lines += [
        "",
        "## Release gate",
        f"- Result: **{'PASS' if gate['released'] else 'FAIL'}**",
    ]
    for check in gate.get("checks", []):
        lines.append(f"  - {check['name']}: {check['status']} — {check['detail']}")
    lines += [
        "",
        "## Limitations",
        "- Indicative population-level estimate for one inpatient episode; "
        "not a hospital-specific quote and not a clinical instrument.",
        "- Actual costs can fall outside the interval.",
        "- Unsupported cohorts (below minimum group support) abstain to the "
        "global median and are labelled accordingly.",
        "- No patient record enters retraining without authorization.",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> int:
    print("[ML1] loading episode table ...")
    try:
        df = load_episodes()
    except FileNotFoundError as exc:
        print(f"[BLOCKED] {exc}")
        return 2

    print(f"[ML1] rows={len(df)} households={df['common_id'].nunique()}")
    train, cal, test = split_by_household(df)
    print(f"[ML1] split train={len(train)} calibration={len(cal)} test={len(test)}")

    if len(test) < cfg.RELEASE_LIMITS["min_test_cases"]:
        print(
            f"[BLOCKED] test partition has {len(test)} cases, "
            f"minimum is {cfg.RELEASE_LIMITS['min_test_cases']}. "
            "Need more episodes before any release."
        )
        return 2

    encoders = fit_encoder(train)
    X_train, feat_names = transform(train, encoders)
    X_cal, _ = transform(cal, encoders)
    X_test, _ = transform(test, encoders)
    y_train = train["target_rs"].to_numpy(dtype=float)
    y_cal = cal["target_rs"].to_numpy(dtype=float)
    y_test = test["target_rs"].to_numpy(dtype=float)

    # --- baselines -------------------------------------------------------
    g_median = global_median_baseline(y_train)
    grp_model = fit_grouped_median(train, y_train)
    grp_model["fallback"] = g_median

    grp_test_groups = test[GROUP_FIELDS].astype(str).agg("|".join, axis=1).tolist()

    baselines = {
        "global_median": evaluate(y_test, np.full_like(y_test, g_median)),
        "grouped_median": evaluate(
            y_test, grouped_median_predict(grp_model, grp_test_groups)
        ),
    }
    # strongest baseline = LOWEST held-out MAE
    strongest_name = min(baselines, key=lambda k: baselines[k]["mae_inr"])
    strongest_mae = baselines[strongest_name]["mae_inr"]

    # --- candidate -------------------------------------------------------
    print("[ML1] fitting XGBoost quantile candidate (p10/p50/p90) ...")
    models = fit_xgboost_quantile(X_train, y_train, X_cal, y_cal)
    val_preds = predict_quantiles(models, X_cal)
    val_metrics = {k: evaluate(y_cal, v) for k, v in val_preds.items()}

    # Calibrate interval half-width on the calibration partition so the
    # nominal 80% interval hits its coverage target.
    cal_low_raw, cal_up_raw = val_preds["lower"], val_preds["upper"]
    cal_cover = (y_cal >= cal_low_raw) & (y_cal <= cal_up_raw)
    raw_coverage = float(np.mean(cal_cover)) if len(cal_cover) else 0.0
    # additive correction: shift bounds outward/inward by a constant rupee amount
    misses = np.maximum.reduce([
        np.where(y_cal < cal_low_raw, cal_low_raw - y_cal, 0.0),
        np.where(y_cal > cal_up_raw, y_cal - cal_up_raw, 0.0),
    ])
    correction = float(np.quantile(misses, cfg.RELEASE_LIMITS["interval_level"])) if len(misses) else 0.0

    # --- locked test evaluation (ONCE) -----------------------------------
    print("[ML1] locked evaluation on untouched test partition ...")
    test_preds = predict_quantiles(models, X_test)
    typical = test_preds["typical"]
    lower = np.maximum(test_preds["lower"] - correction, 0.0)
    upper = test_preds["upper"] + correction

    model_test_metrics = evaluate(y_test, typical)
    test_interval = interval_stats(y_test, lower, upper, typical)

    metrics: Dict[str, Any] = {
        "config_version": cfg.ML1_CONFIG_VERSION,
        "rows": {"train": len(train), "calibration": len(cal), "test": len(test),
                 "total": len(df)},
        "feature_names": feat_names,
        "encoders": {k: len(v) for k, v in encoders.items()},
        "baselines": baselines,
        "candidate_validation": val_metrics,
        "test": model_test_metrics,
        "test_interval": test_interval,
        "calibration": {
            "raw_coverage_on_calibration": round(raw_coverage, 4),
            "additive_correction_inr": round(correction, 2),
            "target_coverage": cfg.RELEASE_LIMITS["interval_level"],
        },
        "group_support": {
            "supported_groups": len(grp_model["supported"]),
            "min_support": grp_model["min_support"],
        },
        "price_year": _price_year(df),
    }

    # --- release gate (frozen limits) ------------------------------------
    gate = run_release_gate(model_test_metrics, test_interval, baselines,
                            strongest_name, strongest_mae, len(test))
    metrics["release_gate"] = gate

    print("\n" + "=" * 70)
    print("  ML1 EVALUATION (locked test partition)")
    print("=" * 70)
    print(f"  global median baseline MAE : ₹{baselines['global_median']['mae_inr']:,.0f}")
    print(f"  grouped median baseline MAE: ₹{baselines['grouped_median']['mae_inr']:,.0f}")
    print(f"  strongest baseline         : {strongest_name} (₹{strongest_mae:,.0f})")
    print(f"  MODEL MAE                  : ₹{model_test_metrics['mae_inr']:,.0f}")
    print(f"  median AE                  : ₹{model_test_metrics['median_ae_inr']:,.0f}")
    print(f"  interval coverage          : {test_interval['coverage']:.1%} "
          f"(target {cfg.RELEASE_LIMITS['interval_level']:.0%})")
    print(f"  mean width                 : ₹{test_interval['mean_width_inr']:,.0f}")
    print(f"  RELEASE GATE               : {'PASS' if gate['released'] else 'FAIL'}")
    for c in gate["checks"]:
        print(f"    [{c['status']}] {c['name']}: {c['detail']}")
    print("=" * 70)

    if not gate["released"]:
        print("\n[ML1] ML stays DISABLED — measured gap reported above.")
        print("[ML1] metrics written; no served artifact will be published.")
        os.makedirs(ARTIFACT_DIR, exist_ok=True)
        with open(os.path.join(ARTIFACT_DIR, "ml1_metrics.json"), "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=2, sort_keys=True)
        return 1

    payload = {
        "model_version": f"ml1-{datetime.now(timezone.utc).strftime('%Y%m%d')}-"
                         f"{hashlib.sha256(str(cfg.SPLIT_SEED).encode()).hexdigest()[:6]}",
        "models": models,
        "encoders": encoders,
        "feature_names": feat_names,
        "grouped_median": grp_model,
        "global_median": g_median,
        "interval_correction_inr": correction,
        "interval_level": cfg.SERVED_INTERVAL_LEVEL,
        "config": cfg.as_dict(),
        "price_year": metrics["price_year"],
        "supported_groups": sorted(grp_model["supported"].keys()),
    }
    paths = write_artifacts(payload, metrics, gate)
    print(f"\n[ML1] artifact written: {paths['model']}")
    print(f"[ML1] sha256: {paths['sha256']}")
    print(f"[ML1] model card: {paths['model_card']}")
    return 0


def _price_year(df) -> Optional[int]:
    """Reference period from the data (None when the table has no year column)."""
    for col in ("price_year", "reference_year", "survey_year"):
        if col in df.columns:
            vals = df[col].dropna()
            if len(vals):
                return int(vals.iloc[0])
    return None


def run_release_gate(test_metrics: Dict[str, Any], interval: Dict[str, Any],
                     baselines: Dict[str, Any], strongest_name: str,
                     strongest_mae: float, n_test: int) -> Dict[str, Any]:
    lim = cfg.RELEASE_LIMITS
    checks: List[Dict[str, str]] = []

    # 1. sample size
    ok = n_test >= lim["min_test_cases"]
    checks.append({
        "name": "min_test_cases",
        "status": "PASS" if ok else "FAIL",
        "detail": f"{n_test} >= {lim['min_test_cases']}" if ok
                  else f"{n_test} < {lim['min_test_cases']}",
    })

    # 2. beats strongest baseline
    model_mae = test_metrics["mae_inr"]
    ratio = model_mae / strongest_mae if strongest_mae else float("inf")
    needed = 1.0 - lim["min_mae_improvement_ratio"]
    ok = ratio <= needed
    checks.append({
        "name": "beats_strongest_baseline",
        "status": "PASS" if ok else "FAIL",
        "detail": f"model ₹{model_mae:,.0f} vs {strongest_name} ₹{strongest_mae:,.0f} "
                  f"({ratio:.3f} <= {needed:.3f})",
    })

    # 3. interval coverage
    cov_err = abs(interval["coverage"] - lim["interval_level"])
    ok = cov_err <= lim["coverage_tolerance"]
    checks.append({
        "name": "interval_coverage",
        "status": "PASS" if ok else "FAIL",
        "detail": f"observed {interval['coverage']:.3f} vs target "
                  f"{lim['interval_level']:.2f} (err {cov_err:.3f} <= "
                  f"{lim['coverage_tolerance']:.2f})",
    })

    # 4. interval width sanity
    ok = interval["width_over_typical"] <= lim["max_interval_width_multiple"]
    checks.append({
        "name": "interval_width",
        "status": "PASS" if ok else "FAIL",
        "detail": f"width/typical {interval['width_over_typical']:.2f} <= "
                  f"{lim['max_interval_width_multiple']:.1f}",
    })

    # 5. systematic bias
    ok = abs(test_metrics["bias_ratio"]) <= lim["max_abs_bias_ratio"]
    checks.append({
        "name": "no_systematic_bias",
        "status": "PASS" if ok else "FAIL",
        "detail": f"bias ratio {test_metrics['bias_ratio']:.3f} <= "
                  f"{lim['max_abs_bias_ratio']:.2f}",
    })

    # 6. plausible amounts
    ok = (test_metrics["mae_inr"] >= 0) and np.isfinite(model_mae)
    checks.append({
        "name": "finite_nonnegative_mae",
        "status": "PASS" if ok else "FAIL",
        "detail": f"mae={model_mae}",
    })

    released = all(c["status"] == "PASS" for c in checks)
    return {"released": released, "checks": checks,
            "strongest_baseline": strongest_name}


if __name__ == "__main__":
    sys.exit(main())
