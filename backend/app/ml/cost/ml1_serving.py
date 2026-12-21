"""ML1 serving layer (checkpoint 09) — loads the trained artifact and serves
inference exactly as the model card states.

Contract enforced here:
* No number is ever returned without its interval, scope and model version.
* The artifact's SHA-256 is verified against the manifest before use.
* Groups below minimum support ABSTAIN to the global median and are flagged.
* When the artifact is missing, the release gate failed, or integrity checks
  fail, inference raises ``ModelUnavailable`` with an honest reason — the API
  then reports ``unavailable`` instead of inventing an estimate.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from typing import Any, Dict, List, Optional

ARTIFACT_DIR = os.path.join(os.path.dirname(__file__), "..", "artifacts", "ml1")
MODEL_PATH = os.path.join(ARTIFACT_DIR, "ml1_model.joblib")
MANIFEST_PATH = os.path.join(ARTIFACT_DIR, "ml1_manifest.json")
METRICS_PATH = os.path.join(ARTIFACT_DIR, "ml1_metrics.json")
CARD_PATH = os.path.join(ARTIFACT_DIR, "ml1_model_card.md")

_lock = threading.Lock()
_cache: Optional[Dict[str, Any]] = None


class ModelUnavailable(RuntimeError):
    """Raised when no trustworthy model can serve an estimate."""

    def __init__(self, reason: str, reason_hi: str = "") -> None:
        super().__init__(reason)
        self.reason = reason
        self.reason_hi = reason_hi or reason


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_manifest() -> Dict[str, Any]:
    if not os.path.exists(MANIFEST_PATH):
        raise ModelUnavailable(
            "No trained model artifact exists yet. The ML1 model is trained "
            "from authorized NSS episode data (docs/ml1-access.md); until that "
            "import passes the release gate, no estimate is served.",
            "अभी प्रशिक्षित मॉडल आर्टिफैक्ट मौजूद नहीं है। ML1 मॉडल अधिकृत NSS "
            "एपिसोड डेटा से प्रशिक्षित होता है (docs/ml1-access.md)।",
        )
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_payload() -> Dict[str, Any]:
    """Load + verify the artifact. Returns cached payload."""
    global _cache
    with _lock:
        if _cache is not None:
            return _cache

        manifest = _load_manifest()
        if not manifest.get("released", False):
            raise ModelUnavailable(
                "The model exists but did NOT pass the release gate — ML is "
                "disabled by policy. See ml1_metrics.json for the failed checks.",
                "मॉडल मौजूद है लेकिन रिलीज़ गेट पास नहीं हुआ — नीति के अनुसार ML "
                "निष्क्रिय है।",
            )
        if not os.path.exists(MODEL_PATH):
            raise ModelUnavailable(
                "Manifest exists but the model file is missing.",
                "मैनिफेस्ट मौजूद है लेकिन मॉडल फ़ाइल गायब है।",
            )

        digest = _sha256(MODEL_PATH)
        expected = manifest.get("artifact_sha256", "")
        if expected and digest != expected:
            raise ModelUnavailable(
                "Artifact integrity check failed (SHA-256 mismatch) — refusing "
                "to serve a tampered model.",
                "आर्टिफैक्ट इंटीग्रिटी जाँच विफल (SHA-256 मेल नहीं)।",
            )

        import joblib

        payload = joblib.load(MODEL_PATH)
        payload["_manifest"] = manifest
        _cache = payload
        return payload


def readiness() -> Dict[str, Any]:
    """Honest status for the UI — never claims readiness it does not have."""
    status: Dict[str, Any] = {
        "trained": False,
        "released": False,
        "available": False,
        "interval_level": None,
        "model_version": None,
        "price_year": None,
        "source": "https://microdata.gov.in/nada/index.php/catalog/152",
        "rows_tested": None,
        "reason": None,
        "reason_hi": None,
    }
    try:
        manifest = _load_manifest()
    except ModelUnavailable as exc:
        status["reason"] = exc.reason
        status["reason_hi"] = exc.reason_hi
        return status

    status["trained"] = True
    status["released"] = bool(manifest.get("released"))
    status["model_version"] = manifest.get("model_version")
    status["interval_level"] = manifest.get("interval_level")
    status["source"] = manifest.get("source_link", status["source"])
    try:
        with open(METRICS_PATH, "r", encoding="utf-8") as fh:
            metrics = json.load(fh)
        test = metrics.get("test", {})
        status["rows_tested"] = test.get("n")
        status["test_mae_inr"] = test.get("mae_inr")
        status["test_coverage"] = metrics.get("test_interval", {}).get("coverage")
    except (OSError, json.JSONDecodeError):
        pass

    try:
        _load_payload()
        status["available"] = True
    except ModelUnavailable as exc:
        status["reason"] = exc.reason
        status["reason_hi"] = exc.reason_hi
    except Exception as exc:  # noqa: BLE001 — any load failure = unavailable
        status["reason"] = f"artifact could not be loaded: {exc}"
        status["reason_hi"] = f"आर्टिफैक्ट लोड नहीं हो सका: {exc}"
    return status


def model_card_text() -> Optional[str]:
    if not os.path.exists(CARD_PATH):
        return None
    with open(CARD_PATH, "r", encoding="utf-8") as fh:
        return fh.read()


def predict(features: Dict[str, Any]) -> Dict[str, Any]:
    """Serve one estimate.

    Returns a dict with lower/typical/upper INR, the nominal interval level,
    model version, scope, and an explicit ``abstained`` flag with reason when
    the model falls back to the global median for an unsupported group.
    Raises ModelUnavailable when no trustworthy model exists.
    """
    payload = _load_payload()
    encoders: Dict[str, Dict[str, int]] = payload["encoders"]

    # Encode with the train-time mappings; unseen categories become -1 and are
    # reported (not silently treated as a known level).
    vector: List[float] = []
    unseen: List[str] = []
    missing: List[str] = []
    for feat in payload["feature_names"]:
        if feat not in features or features[feat] is None:
            missing.append(feat)
            vector.append(-1.0)
            continue
        mapping = encoders.get(feat, {})
        key = str(features[feat])
        if key in mapping:
            vector.append(float(mapping[key]))
        else:
            unseen.append(f"{feat}={key}")
            vector.append(-1.0)

    if missing:
        raise ModelUnavailable(
            f"missing required features: {', '.join(missing)}",
            f"आवश्यक फ़ीचर अनुपलब्ध: {', '.join(missing)}",
        )

    import numpy as np

    X = np.array([vector], dtype=float)
    models = payload["models"]
    lower = max(float(models["lower"].predict(X)[0]), 0.0)
    typical = max(float(models["typical"].predict(X)[0]), 0.0)
    upper = max(float(models["upper"].predict(X)[0]), 0.0)
    correction = float(payload.get("interval_correction_inr", 0.0))
    lower = max(lower - correction, 0.0)
    upper = upper + correction
    if upper < lower:
        lower, upper = upper, lower

    # Group-support abstention (same grouping as the grouped-median baseline)
    group_key = "|".join(
        str(features.get(f, "")) for f in ("state_code", "facility_category")
    )
    grouped = payload.get("grouped_median", {})
    supported_groups = grouped.get("supported", {})
    min_support = grouped.get("min_support", 0)
    abstained = group_key not in supported_groups

    if abstained:
        # Honest fallback: global median, clearly flagged as low-support.
        typical = float(payload["global_median"])
        lower = 0.0
        upper = max(typical * 2.0, typical + 10_000.0)

    return {
        "status": "ok",
        "lower_inr": round(lower),
        "typical_inr": round(typical),
        "upper_inr": round(upper),
        "interval_level": payload.get("interval_level", 0.80),
        "model_version": payload.get("model_version", "unknown"),
        "price_year": payload.get("price_year"),
        "scope": payload.get("config", {}).get(
            "served_scope_label", "India (state-level where support allows)"
        ),
        "source": payload.get("config", {}).get("source_link", ""),
        "abstained": abstained,
        "abstain_reason": (
            f"group {group_key} has fewer than {min_support} training "
            "episodes — showing the global median with a wide band"
            if abstained
            else None
        ),
        "unseen_categories": unseen,
        "note": (
            "Population-level indicative cost for one inpatient episode, "
            "not a hospital quote. Actual cost may fall outside the band."
        ),
    }
