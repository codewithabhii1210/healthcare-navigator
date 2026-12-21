# ML1 Status — Medical Cost Prediction Engine

> Checkpoint 01 record. Scope: **ML1 only** (ML2 bill audit, ML3 budget risk,
> ML4 provider ranking, ML5 review detection are untouched).

## Starting test results (before any ML1 change)

Recorded 2026-12-21 on the working tree at commit `9bcd9f6`.

| Check | Command | Result |
|---|---|---|
| Backend lint | `ruff check .` | **All checks passed** |
| Backend tests | `pytest -q` | **57 passed**, 1 warning (starlette testclient deprecation) |
| Frontend type check | `npm run lint` (`tsc --noEmit`) | **clean** |
| Frontend build | `npm run build` | **clean** (`index-ClAtzyZ4.js` 359.07 kB, `index-B-OF8nAq.css` 43.44 kB) |
| Browser audit | `scripts/audit_full_system.py` | **9/9, 0 console errors, 0 network failures** |
| Exhaustive click sweep | `scripts/sweep_everything.py` | **ALL CLEAN** (0 crashes, 0 unexpected ≥400) |
| API endpoint sweep | OpenAPI walk of all 54 endpoints | **54 PASS / 0 FAIL** |
| Live servers | backend `:8000` (`--reload`), Vite `:5173` | healthy, proxy chain verified |

**Pre-existing failures: none.** All green at start; ML1 must not regress them.

## Existing ML1-relevant code found (reused, not rewritten)

| Path | What it does today | ML1 disposition |
|---|---|---|
| `backend/app/ml/cost/regressor.py` | `extract_features` + pure-NumPy ridge + `evaluate_model_vs_median_baseline` (GroupKFold vs global median) | **Reused** as the baseline/evaluation harness seed; extended with grouped-median baseline, quantile candidate, interval calibration |
| `scripts/train_all.py` | Trains intent classifier + cost regressor on **published Bhopal tariffs** (`price_records`, 12 rows) | **Kept as-is** (it trains the tariff quote model). ML1 adds its own `scripts/train_ml1.py` on episode records |
| `backend/app/ml/intent/classifier.py` | Symptom → specialty classifier | untouched |
| `backend/app/api/v1/journey.py` / `pricing_service.py` | Estimate endpoints driven by published tariffs | untouched — ML1 is added beside them as `/api/v1/ml1/*` |
| `backend/app/models/estimate.py` | `estimates` table (13 rows) | extended with an ML1 estimate variant + consent/versioning |

## Patient journey traced (service → estimate → plan)

1. `Discovery.tsx` — quick pill / search selects a `Service`, budget + room +
   scheme filters applied; `GET /api/v1/services/search` and the tariff grid
   (`pricing_service`) render per-facility gross/scheme/out-of-pocket.
2. `handleSelectFacility` → `POST /api/v1/journey/...` creates a `Plan` +
   `plan_tasks` (52 rows) — this is where **"Estimate cost"** (ML1) hooks in.
3. `PlanTracker.tsx` — shows budget ₹30,000 / gross ₹27,000 / scheme ₹5,000 /
   cash ₹22,000 and the timeline; accepted estimates are versioned here.
4. Auth: guest default, session cookie + CSRF; admin role for governance.

## Data sources available in the repo today

- `price_records` (12) — published Bhopal hospital tariffs, real, cited.
- `facilities` (12), `services` (6), `schemes` (2), `source_register` (4).
- **No episode-level patient records exist in the repo** — ML1 needs them
  (see `docs/ml1-access.md`).

## Environment added for ML1

| Package | Version | Why |
|---|---|---|
| `pymongo` | 4.20.3 | secondary store (chat history) — unrelated to ML1 target |
| `xgboost` | 3.4.1 | checkpoint 08: gradient-boosted quantile candidate |
| `pandas` | 3.1.2 | checkpoint 06: episode table import/validation |
| `xlrd` | 2.0.2 | read the official NSS `datalay75_250.xls` layout |

`scikit-learn 1.10.0`, `numpy 2.5.5`, `scipy 1.18.1`, `joblib 1.6.0` already present.

## Blockers at start

1. **NSS microdata rows are login-gated** (checkpoint 04/05) — see
   `docs/ml1-access.md`. Public DDI codebook + layout + questionnaire acquired;
   training rows require an authorized export.

---

## Implementation progress (updated 2026-12-21)

| Checkpoint | Status | Evidence |
|---|---|---|
| 01 starting state recorded | **done** | this file (all green at `9bcd9f6`) |
| 02 patient question defined | **done** | `/api/v1/ml1/estimate` + `CostReference.tsx` answer "what might a stay cost + uncertainty" |
| 03 repository inspected, journey traced | **done** | table above; ML1 added beside existing tariff flow, nothing rewritten |
| 04 data access (episode rows) | **BLOCKED** | login gate proven; DDI target `Medical_expenditure_totalitem_Rs` verified — `docs/ml1-access.md` |
| 05 access register written before training | **done** | `docs/ml1-access.md` (all access tests with results) |
| 06 repeatable import + validation report | **done** | `scripts/import_nss.py` — idempotent, honest `exit=2` BLOCKED with no raw data, never fabricates rows |
| 07 leakage policy + frozen release limits | **done** | `backend/app/ml/cost/ml1_config.py` (`ml1-release-v1`, allowed/forbidden features, split seed, release gates) |
| 08 baselines + candidate + interval calibration | **done** | `scripts/train_ml1.py` — global median & grouped median baselines vs XGBoost quantile p10/p50/p90, additive interval correction on calibration split, locked test evaluation once |
| 09 inference contract | **done** | `ml1_serving.py` (SHA-256 artifact verification, gate enforcement, group-support abstention, no number without interval/scope/version) + `ml1.py` router |
| 10 patient-facing UI | **done** | `CostReference.tsx` — bilingual form (VoiceField on age), visual band, honest unavailable panel with CTA to real tariffs |
| 11 tests | **done** | `backend/tests/api/test_ml1.py` 13 tests (honest unavailable, checksum tamper, failed gate, abstention, unseen categories, validation, DDI catalog) |
| 12 DATA | **pending rows** | awaiting authorized export → `scripts/import_nss.py` |
| 13 readable/understandable/actionable | **done** | `scripts/check_ml1_ui.py` 16/16 (hi + en, 360px, console clean) |

### Verification after implementation (2026-12-21)

| Check | Result |
|---|---|
| `ruff check .` | clean |
| `pytest -q` | **70 passed** (57 pre-existing + 13 ML1) |
| `tsc --noEmit` + `vite build` | clean |
| ML1 browser check `scripts/check_ml1_ui.py` | **16/16 ALL PASS** |
| Exhaustive sweep `scripts/sweep_everything.py` | ALL CLEAN (0 console errors / 0 crashes) |
| 9-point audit `scripts/audit_full_system.py` | 9/9, 0 errors |
| Live API `scripts/check_ml1_api.py` | readiness honest, catalog 36 states, estimate `unavailable` with bilingual reason, `typical_inr: null` |

### What ML1 does NOT do yet (honest)

- No trained artifact exists → `POST /api/v1/ml1/estimate` answers
  `status: "unavailable"` with a bilingual reason. **No number is invented.**
- Training starts the moment the authorized NSS export lands in
  `backend/imports/nss/raw/` (see `docs/ml1-access.md` §C for the exact layout):
  `python scripts/import_nss.py --validate` → `python scripts/train_ml1.py`
  → release gate → artifact served automatically (checksum-verified).
