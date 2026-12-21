"""ML1 frozen release configuration (checkpoint 07).

These limits are defined BEFORE training, versioned, and never tuned on the
test set. Training reads them; changing them requires a new config version
and a full re-run of the evaluation.

Leakage policy: only fields available at estimation time may be features.
"""
from __future__ import annotations

from typing import Any, Dict, List

# Bump when any limit/feature changes -> model card records which version ran.
ML1_CONFIG_VERSION = "ml1-release-v1"

# --- Target -------------------------------------------------------------
# NSS 75th/80th round: Block 7 Level 6 medical expenditure for one inpatient
# episode, before reimbursement. Transport and other non-medical expenses are
# EXCLUDED (they live in Expenditure_Total_items_Rs, which we do not use).
TARGET_FIELD = "Medical_expenditure_totalitem_Rs"
TARGET_DEFINITION = (
    "Reported medical expenditure for one inpatient episode in India, "
    "before reimbursement, in INR; excludes transport and other "
    "non-medical expenses; excludes travel and income loss."
)
CURRENCY = "INR"

# --- Leakage-safe feature policy (checkpoint 07) ------------------------
ALLOWED_FEATURES: List[str] = [
    "age_band",          # banded at import; available at intake
    "sex",               # 1/2 as collected
    "sector",            # rural-1 / urban-2
    "state_code",        # NSS region / state (geographic scope)
    "district_code",     # coarser geography kept for grouping only
    "facility_category",  # type of medical institution (planned category)
    "ward_category",     # free / paying general / paying special (pre-admission)
    "place_of_hospitalisation",
    "service_group",     # confirmed service group mapped from ailment/place
]

# Never features (post-treatment / identity / budget / weights).
FORBIDDEN_FEATURES: List[str] = [
    "duration_of_stay_in_hospital_days",  # actual stay — not known at intake
    "final_diagnosis",
    "bill_components",
    "reimbursement",
    "insurer_payment",
    "household_id",
    "person_id",
    "fsu_id",
    "patient_budget",
    "survey_weight_nss",
    "survey_weight_nsc",
    "survey_weight_mult",
    "expenditure_total_items_rs",  # contains the target + transport
]

# --- Partitions (checkpoint 07) ----------------------------------------
# Households (Common-ID) never straddle partitions.
SPLIT_SEED = 20261221
TRAIN_FRACTION = 0.60
CALIBRATION_FRACTION = 0.20
TEST_FRACTION = 0.20
# When two survey years are present, the newer period is held out entirely.
HOLD_OUT_NEWER_PERIOD = True

# --- Release quality limits (frozen before training) --------------------
RELEASE_LIMITS: Dict[str, Any] = {
    # Minimum comparable test cases before any number is reported.
    "min_test_cases": 200,
    # Minimum support for a group (state / facility / service) to be
    # "supported"; below this the model must abstain to the global baseline.
    "min_group_support": 30,
    # The model must beat the STRONGEST baseline on held-out MAE.
    "must_beat_baseline": True,
    # Relative MAE improvement required over the strongest baseline.
    "min_mae_improvement_ratio": 0.0,  # >= baseline is the bar; >0 = strictly better
    # Nominal prediction-interval level and calibration acceptance.
    "interval_level": 0.80,
    "coverage_tolerance": 0.06,      # |observed - 0.80| <= 0.06
    "max_interval_width_multiple": 6.0,  # width/typical must stay sane
    # Sanity of the point estimate.
    "max_typical_inr": 5_000_000,    # ₹50 lakh — above this is implausible
    "min_typical_inr": 0,
    # Systematic-bias check: mean signed error / MAE must stay small.
    "max_abs_bias_ratio": 0.25,
}

# --- Model candidate (checkpoint 08) -----------------------------------
MODEL_CANDIDATE = "xgboost_quantile"
QUANTILE_LEVELS = {"lower": 0.10, "typical": 0.50, "upper": 0.90}  # -> nominal 80%
XGBOOST_PARAMS = {
    "n_estimators": 400,
    "max_depth": 5,
    "learning_rate": 0.06,
    "subsample": 0.9,
    "colsample_bytree": 0.9,
    "min_child_weight": 5,
    "reg_lambda": 1.5,
    "random_state": SPLIT_SEED,
    "n_jobs": -1,
}

# --- Inference contract (checkpoint 09) --------------------------------
SERVED_INTERVAL_LEVEL = 0.80
SERVED_SCOPE_LABEL = "India (state-level where support allows)"
SOURCE_LINK = "https://microdata.gov.in/nada/index.php/catalog/152"

# --- Feature catalog (real value labels from the official DDI codebook) --
# Source: NSS 75th round DDI (backend/imports/nss/ddi_75th.xml), variables
# Sector, Gender, Type_of_medical_institution, Type_of_ward,
# Place_of_hospitalisation_code and State_code_if_code_5_in_item_18.
# Labels are copied from the codebook — never invented.
FEATURE_CATALOG: Dict[str, Any] = {
    "source": "NSS 75th round DDI codebook (ddi_75th.xml)",
    "source_url": SOURCE_LINK,
    "sector": [
        {"code": 1, "en": "Rural", "hi": "ग्रामीण"},
        {"code": 2, "en": "Urban", "hi": "शहरी"},
    ],
    "sex": [
        {"code": 1, "en": "Male", "hi": "पुरुष"},
        {"code": 2, "en": "Female", "hi": "महिला"},
        {"code": 3, "en": "Transgender", "hi": "ट्रांसजेंडर"},
    ],
    "facility_category": [
        {"code": 1, "en": "Govt./public hospital (incl. PHC/CHC)", "hi": "सरकारी/सार्वजनिक अस्पताल (PHC/CHC सहित)"},
        {"code": 2, "en": "Charitable/Trust/NGO run hospital", "hi": "ट्रस्ट/NGO संचालित अस्पताल"},
        {"code": 3, "en": "Private hospital", "hi": "प्राइवेट अस्पताल"},
    ],
    "ward_category": [
        {"code": 1, "en": "Free ward", "hi": "फ्री वार्ड"},
        {"code": 2, "en": "Paying general", "hi": "पेइंग जनरल"},
        {"code": 3, "en": "Paying special", "hi": "पेइंग स्पेशल"},
    ],
    "place_of_hospitalisation": [
        {"code": 1, "en": "Same district (rural)", "hi": "वही ज़िला (ग्रामीण)"},
        {"code": 2, "en": "Same district (urban)", "hi": "वही ज़िला (शहरी)"},
        {"code": 3, "en": "Within state, other district (rural)", "hi": "राज्य के भीतर दूसरा ज़िला (ग्रामीण)"},
        {"code": 4, "en": "Within state, other district (urban)", "hi": "राज्य के भीतर दूसरा ज़िला (शहरी)"},
        {"code": 5, "en": "Other state", "hi": "दूसरा राज्य"},
    ],
    "state_code": [
        {"code": 1, "en": "Jammu & Kashmir", "hi": "जम्मू और कश्मीर"},
        {"code": 2, "en": "Himachal Pradesh", "hi": "हिमाचल प्रदेश"},
        {"code": 3, "en": "Punjab", "hi": "पंजाब"},
        {"code": 4, "en": "Chandigarh", "hi": "चंडीगढ़"},
        {"code": 5, "en": "Uttarakhand", "hi": "उत्तराखंड"},
        {"code": 6, "en": "Haryana", "hi": "हरियाणा"},
        {"code": 7, "en": "Delhi", "hi": "दिल्ली"},
        {"code": 8, "en": "Rajasthan", "hi": "राजस्थान"},
        {"code": 9, "en": "Uttar Pradesh", "hi": "उत्तर प्रदेश"},
        {"code": 10, "en": "Bihar", "hi": "बिहार"},
        {"code": 11, "en": "Sikkim", "hi": "सिक्किम"},
        {"code": 12, "en": "Arunachal Pradesh", "hi": "अरुणाचल प्रदेश"},
        {"code": 13, "en": "Nagaland", "hi": "नागालैंड"},
        {"code": 14, "en": "Manipur", "hi": "मणिपुर"},
        {"code": 15, "en": "Mizoram", "hi": "मिज़ोरम"},
        {"code": 16, "en": "Tripura", "hi": "त्रिपुरा"},
        {"code": 17, "en": "Meghalaya", "hi": "मेघालय"},
        {"code": 18, "en": "Assam", "hi": "असम"},
        {"code": 19, "en": "West Bengal", "hi": "पश्चिम बंगाल"},
        {"code": 20, "en": "Jharkhand", "hi": "झारखंड"},
        {"code": 21, "en": "Odisha", "hi": "ओडिशा"},
        {"code": 22, "en": "Chhattisgarh", "hi": "छत्तीसगढ़"},
        {"code": 23, "en": "Madhya Pradesh", "hi": "मध्य प्रदेश"},
        {"code": 24, "en": "Gujarat", "hi": "गुजरात"},
        {"code": 25, "en": "Daman & Diu", "hi": "दमन और दीव"},
        {"code": 26, "en": "Dadra & Nagar Haveli", "hi": "दादरा और नगर हवेली"},
        {"code": 27, "en": "Maharashtra", "hi": "महाराष्ट्र"},
        {"code": 28, "en": "Andhra Pradesh", "hi": "आंध्र प्रदेश"},
        {"code": 29, "en": "Karnataka", "hi": "कर्नाटक"},
        {"code": 30, "en": "Goa", "hi": "गोवा"},
        {"code": 31, "en": "Lakshadweep", "hi": "लक्षद्वीप"},
        {"code": 32, "en": "Kerala", "hi": "केरल"},
        {"code": 33, "en": "Tamil Nadu", "hi": "तमिलनाडु"},
        {"code": 34, "en": "Puducherry", "hi": "पुडुचेरी"},
        {"code": 35, "en": "A & N Islands", "hi": "अंडमान और निकोबार द्वीप समूह"},
        {"code": 36, "en": "Telangana", "hi": "तेलंगाना"},
    ],
}


def as_dict() -> Dict[str, Any]:
    """Full config for embedding into the artifact manifest."""
    return {
        "config_version": ML1_CONFIG_VERSION,
        "target_field": TARGET_FIELD,
        "target_definition": TARGET_DEFINITION,
        "currency": CURRENCY,
        "allowed_features": ALLOWED_FEATURES,
        "forbidden_features": FORBIDDEN_FEATURES,
        "split_seed": SPLIT_SEED,
        "train_fraction": TRAIN_FRACTION,
        "calibration_fraction": CALIBRATION_FRACTION,
        "test_fraction": TEST_FRACTION,
        "hold_out_newer_period": HOLD_OUT_NEWER_PERIOD,
        "release_limits": RELEASE_LIMITS,
        "model_candidate": MODEL_CANDIDATE,
        "quantile_levels": QUANTILE_LEVELS,
        "xgboost_params": XGBOOST_PARAMS,
        "served_interval_level": SERVED_INTERVAL_LEVEL,
        "served_scope_label": SERVED_SCOPE_LABEL,
        "source_link": SOURCE_LINK,
    }
