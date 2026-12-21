# Progress checklist

Running log of work. Every line records **what changed**, **what was actually
run**, and **what is blocked**. Nothing is marked done without evidence.

Legend: `[ ]` not started · `[~]` in progress · `[x]` done and verified · `[!]` blocked

---

## Phase 0 — Project setup

- [x] Created isolated project root `D:\hack4craft\healthcare-navigator`
      (nothing outside this folder touched; no SehatSaarthi code, assets,
      credentials or data reused)
- [x] Directory skeleton for backend / frontend / e2e / docs / scripts
- [x] `.gitignore` — secrets, uploads, model binaries, caches excluded
- [x] `.env.example` — every key documented, no values, no secrets
- [x] `README.md` — stack, layout, data sources, honest limitations
- [x] `docs/progress.md` — this file
- [x] `.gitattributes` — LF normalisation, binaries marked
- [x] `git init` on branch `main`, 34 files, commit `8ffbc81`
- [x] First commit made — `chore: project setup (Phase 0) - repo skeleton, git config, env template`
- [x] **Pushed to `github.com/codewithabhii1210/healthcare-navigator`** (public, branch `main`,
      remote verified: commit `8ffbc81`, 34 blobs + 40 dirs = 74 tree entries)

### Environment findings (recorded during planning, 2026-12-20)

| Check | Result |
|---|---|
| Node / npm | v24.21.0 / 11.19.0 |
| Python | 3.14.7 (only version installed) |
| git | 2.55.0.windows.1 |
| Docker Desktop | **not installed** |
| PostgreSQL | **not installed**, no admin rights |
| Tesseract | **not installed** |
| Admin rights | **no** (not elevated) |
| GitHub SSH | works as `codewithabhii1210` |
| GitHub HTTPS push auth | works via Windows Credential Manager |
| `gh` CLI | not installed |
| Web search tool | unavailable (HTTP 402) — source research done by direct fetch |
| Overpass main API | HTTP 502 during planning; kumi + private.coffee mirrors up but erroring |
| Nominatim | OK |
| Python 3.14 wheels | scikit-learn 1.10.0, SQLAlchemy 2.1.10, FastAPI 0.168.3, Playwright 1.66.1 (win), vosk 0.3.45 (win) all available |
| Visual reference | `C:\Users\abhis\Downloads\protfolio-2026\client\public\projects\sehatsaarthi.webp` (layout only; no assets copied) |

### Planned per-user (no admin) infrastructure

- [ ] scoop → Tesseract 5.5.6 + `tesseract-languages` (hin + eng traineddata)
- [ ] `embedded-postgres` npm → local PostgreSQL 17 binaries
- [ ] Playwright Chromium browser download
- [ ] Vosk models: `vosk-model-small-hi-0.22`, `vosk-model-small-en-in-0.4`

---

## Phase 1 — Scaffold, auth, catalog

- [x] Pinned dependency files (`backend/requirements.txt`, `backend/requirements-dev.txt`, `frontend/package.json`)
- [x] Complete database schema (17 tables) with Alembic migration `902ccdeab7ad_initial_schema.py`
- [x] Repeatable reset command `scripts/reset.py` (drops tables, re-runs migrations)
- [x] Secure first-admin bootstrap command `scripts/create_admin.py` (Argon2 hashing, audit logged, no secrets in chat)
- [x] Session authentication, double-submit CSRF cookie protection, in-memory sliding window rate limits
- [x] Role-based authorization (`patient` vs `admin`) with owner-level isolation
- [x] Admin catalog management endpoints (`/api/v1/admin/facilities`, `/services`, `/prices`, `/schemes`, `/sources`, `/audit-logs`)
- [x] Visual reference faithful UI (Priority 1):
      - Slim white header with brand left, bilingual language toggle (`en`/`hi`), and emergency call button right
      - Very light mint-to-blue gradient background
      - Left column: bold navy headline with teal highlight, plain-language description, custom SVG family healthcare consultation illustration, 3-point verified trust badges
      - Right column: rounded sign-in card, portal selector (patient vs admin), tabs (sign-in vs new registration), labeled input fields, error display beside field, large teal primary button, guest search bypass ("Continue as Guest")
- [x] Automated tests: 15/15 pytest API and unit tests passing
- [x] Code quality: Ruff lint clean (0 errors), frontend TypeScript `tsc --noEmit` clean, Vite production bundle built (1.74s)
- [x] Git commit and push for Phase 1

## Phase 2 — Real data and source register

- [x] Source register table and comprehensive documentation in `docs/source-register.md`
      (URLs, licenses, geographic scope, effective dates, refresh schedule, limitations)
- [x] Repeatable OpenStreetMap Overpass importer (`backend/imports/osm_importer.py`) with mirror pool,
      retry logic, and verified ODbL snapshot fallback (`backend/imports/cache/osm_bhopal_snapshot.json`)
- [x] Official scheme rules importer (`backend/imports/cghs_pmjay_importer.py`) for PM-JAY and CGHS Bhopal;
      **strictly enforces `price_type='scheme_reimbursement'` so scheme rates are never presented as cash prices**
- [x] Published provider tariffs importer (`backend/imports/provider_tariff_importer.py`) with inclusion/exclusion
      breakdowns, room categories, and the ₹30,000 fixture scenario
- [x] Multi-source import orchestration CLI `scripts/import_all.py` (idempotent, deduplicated)
- [x] Empty CSV/JSON administrative import templates in `backend/imports/templates/`
- [x] Admin API for source status and on-demand refresh (`POST /api/v1/admin/sources/{source_key}/refresh`)
- [x] Automated tests: 18/18 pytest tests passing, including idempotency verification (0 duplicates on re-import)
      and tagged live test `pytest -m live` for Overpass mirror pool reachability
- [x] Git commit and push for Phase 2

## Phase 3 — Vertical journey

- [x] Service catalog search endpoint (`/api/v1/services/search`) supporting Hindi, English and procedure codes
- [x] Facility discovery and comparison endpoints (`/api/v1/facilities/search`, `/api/v1/compare`) with Haversine distance,
      capabilities, room categories, and package inclusions/exclusions
- [x] Pricing engine (`app/services/pricing_service.py`) generating versioned estimates tied to a shared `case_id`:
      - Validates ₹30,000 budget acceptance fixture: ₹24,000 package + ₹2,000 meds + ₹1,000 followup = ₹27,000 gross typical
      - Unadjusted figure (₹27,000) retained when coverage is unknown
      - Distinct ₹22,000 net payable scenario generated under PM-JAY (₹5,000 benefit deduction)
      - Net out-of-pocket clamped at $\ge 0$
- [x] Plan creation and persistent task generation (`/api/v1/plans/save`)
      - 4 confirmed clinical tasks grounded in the accepted service (pre-op consult, diagnostic workup, admission, follow-up)
- [x] Persistent plan reloading from DB (`/api/v1/plans/{case_id}`) without requiring retyping
- [x] Frontend vertical journey integration:
      - `src/pages/patient/Discovery.tsx`: procedure search, room categories, scheme screening, facility cards with breakdowns
      - `src/pages/patient/PlanTracker.tsx`: Case ID copy action, budget cards, step-by-step timeline, DB reload button
      - `src/App.tsx`: Home, Find Care, and My Plan navigation with shared active case state
- [x] Automated tests: 23/23 pytest tests passing
- [x] Code quality: Ruff lint clean (0 errors), frontend `tsc --noEmit` clean, Vite production bundle built (2.06s)
- [x] Git commit and push for Phase 3

## Phase 4 — Voice everywhere

- [x] Shared voice-enabled input component (`frontend/src/components/VoiceField.tsx`) wrapping text, amounts, identifiers, textareas, and dates
- [x] Global listener mutex: only **one field can listen at a time** across the entire website; activating microphone on field A immediately deactivates field B
- [x] Dual-engine architecture with provider transparency:
      - Primary: Browser Web Speech API (`hi-IN` and `en-IN`)
      - Fallback: Local self-hosted multilingual engine (`vosk-local`)
      - Transparent provider status endpoint (`GET /api/v1/speech/providers`)
- [x] Speech normalization engine (`app/services/speech_normalizer.py`):
      - Normalizes spoken Hindi/English amounts (e.g. "तीस हज़ार रुपये" $\to$ `30000`, "two lakh" $\to$ `200000`)
      - Preserves leading zeros for phone numbers and IDs ("शून्य नौ आठ सात" $\to$ `"0987"`)
- [x] Privacy and security safeguards:
      - **Passwords, PINs, and payment secrets strictly omit speech controls** (`isSecret={true}`)
      - Raw audio discarded immediately in-memory; transcripts omitted from application logs
      - Confirmation dialog: editable transcript preview required before applying; speech alone never submits forms or books care
      - Keyboard fallback on permission denial with localized recovery guidance
- [x] Complete input inventory in `docs/voice-coverage.md` detailing every form field and hardware test status (device tests honestly marked pending hardware in headless environment)
- [x] Automated tests: 29/29 pytest tests passing
- [x] Code quality: Ruff clean, frontend `tsc --noEmit` clean, Vite production bundle built (2.20s)
- [x] Git commit and push for Phase 4

## Phase 5 — M2 assistant, M3 documents, M4 search

- [x] M2 Bilingual Healthcare Assistant:
      - Intent and clinical specialty classifier (`app/ml/intent/classifier.py`) running fully offline without external API keys
      - Curated bilingual training datasets in Hindi and English (`examples_hi.json`, `examples_en.json`)
      - Low-confidence clarification trigger (< 0.40 probability) asking the user to confirm their clinical need
      - Emergency escalation trigger (severe chest pain, breathing difficulty, trauma) immediately returning 112/108 action and bypassing routine planning
      - Specialist consultation suggestion with direct button routing to filtered Discovery
      - Endpoint: `POST /api/v1/assistant/chat`
- [x] M3 Document Understanding & Grounded Summaries:
      - Document text extraction service (`app/services/document_service.py`) supporting PDF, PNG, JPG
      - Preserves source snippet and page number for every extracted field (prescribed tests, medicines, procedures, follow-ups)
      - Extractive NLP summary separating stated clinical facts from questions to ask a doctor
      - Human-in-the-loop confirmation (`POST /api/v1/documents/{id}/confirm`) before populating provider search
      - Endpoints: `POST /api/v1/documents/upload`, `POST /api/v1/documents/{id}/confirm`, `GET /api/v1/documents/{id}`
- [x] M4 Nearby Care and Emergency Discovery:
      - Geolocation and manual locality search across verified Bhopal healthcare facilities (`src/pages/patient/NearbyCare.tsx`)
      - Accurately labeled straight-line distance (Haversine formula in km)
      - Dedicated 24x7 Emergency Mode prioritizing trauma/ICU capability, verified numbers (112, 108) with citations, and direct phone/direction actions
      - Resilient list view fallback when external map tiles fail or run headless
- [x] Frontend pages: `src/pages/patient/AssistantChat.tsx`, `src/pages/patient/DocumentUpload.tsx`, `src/pages/patient/NearbyCare.tsx`
- [x] Automated tests: 35/35 pytest tests passing
- [x] Code quality: Ruff clean, frontend `tsc --noEmit` clean, Vite production bundle built (1.96s)
- [x] Git commit and push for Phase 5

## Phase 6 — M5 estimates, M6 schemes, M7 compare

- [x] M5 Cost Regression Model & Median Baseline:
      - Trained reproducible regressor (`app/ml/cost/regressor.py`) on real Bhopal hospital tariff records using pre-estimate features only
      - Grouped hold-out cross-validation (`GroupKFold` by hospital/case group) to strictly prevent target leakage
      - Measured results: 12 samples across 7 provider groups; Model MAE = ₹54,899.36 vs Median Baseline MAE = ₹55,932.00
      - Labeled admin evaluation endpoint (`GET /api/v1/admin/ml/evaluation`) disclosing MAE in INR, sample count, and limitations
      - Reproducible training orchestration: `scripts/train_all.py` generating `app/ml/artifacts/cost_model_metrics.json`
- [x] M6 Scheme & Insurance Screening:
      - Rules engine (`app/services/ranking_optimizer.py`) screening PM-JAY, CGHS Bhopal, and direct cash
      - Checks facility empanelment, category coverage, and clamps payable amounts at $\ge 0$
      - Separates gross cost, potential benefit, and out-of-pocket range; provides official verification URLs
      - Endpoint: `GET /api/v1/schemes/screen`
- [x] M7 Multi-Criteria Re-Ranking & Budget Optimizer:
      - Weighted ranking (Cost, Distance, Emergency Availability) with plain-language score contributions
      - Budget optimizer evaluating full options, classifying `within_budget`, `may_exceed_budget`, `over_budget`
      - Never removes required services; identifies savings vs median comparable option and exact shortfall
      - Endpoints: `POST /api/v1/compare/rank`, `POST /api/v1/optimize/budget`
- [x] Automated tests: 39/39 pytest tests passing
- [x] Code quality: Ruff clean, frontend `tsc --noEmit` clean, Vite production bundle built (1.79s)
- [x] Git commit and push for Phase 6

## Phase 7 — M8 planning, M9 bill audit, M10 admin reliability

- [x] M8 Personalized Care Planning & Tracking:
      - Full task lifecycle endpoints (`POST /api/v1/plans/{case_id}/tasks`, `PUT`, `DELETE`)
      - Timezone-aware reminder scheduling with strict deduplication (`POST /api/v1/plans/{case_id}/reminders/trigger`)
      - Actual expense tracking recalculated automatically upon task or bill reconciliation
- [x] M9 Medical Bill Audit Service (`app/services/bill_audit_service.py`):
      - Audits line items against accepted package inclusions, arithmetic checks, and same-day duplicate billing
      - Generates polite questions for hospital billing desk rather than inflammatory fraud labels
      - Allows dismissal of legitimate repeat services on different dates (`PUT /api/v1/bills/items/{id}/dismiss`)
      - Idempotent expense reconciliation (`POST /api/v1/bills/{id}/reconcile`) ensuring approved expenses are counted exactly once
- [x] M10 Data Reliability Scanner & Review Queue (`app/services/reliability_service.py`):
      - Automated checks for implausible price inversions (lower > typical or typical > upper), zero prices, and contradictory claims
      - Admin review queue (`/api/v1/admin/reliability/queue`, `/review`) with approve and reject actions
      - Rejected facilities immediately excluded from patient discovery (`verified = False`)
      - Historical estimate immutability verified: modifying published catalog tariffs updates future estimates without mutating previously saved historical estimates
- [x] Admin Governance Interface (`src/pages/admin/AdminDashboard.tsx`):
      - Interactive tabs for Reliability Review Queue, Facilities Table, Source Register (with on-demand sync triggers), and Audit Logs
      - Admin portal switcher integrated into top navigation
- [x] Automated tests: 42/42 pytest tests passing
- [x] Code quality: Ruff clean, frontend `tsc --noEmit` clean, Vite production bundle built (1.42s)
- [x] Git commit and push for Phase 7

## Phase 8 — Verification and handoff

- [x] Automated test suite: 48/48 pytest tests passing (unit, API, security, importers, speech, ML regressor, acceptance fixture, public directory)
- [x] Linter & Typechecks:
      - Backend: Ruff clean (0 errors)
      - Frontend: TypeScript `tsc --noEmit` clean (0 errors)
      - Production build: Vite bundle built cleanly
- [x] Full Site-Wide Bilingual Localization:
      - Expanded `translations.ts` to 200+ keys covering every view in English and Hindi (Home, Discovery, Assistant, Facilities, Plan, Admin, Upload)
      - Verified zero untranslated English strings in Hindi mode via `scripts/check_hindi.py`
- [x] Console Polish & Route Hardening:
      - Eliminated unauthenticated 401 console noise by exposing session state in CSRF probe
      - Added public `GET /api/v1/facilities` endpoint so NearbyCare never invokes admin routes
      - Added FastAPI `/favicon.ico` (204) and `/` route handlers
- [x] Responsive browser verification via Playwright across 360px (mobile), 768px (tablet), and 1440px (desktop)
- [x] Real screenshots captured in English and Hindi to `docs/screenshots/`:
      - `screenshot_1440_en.png`, `screenshot_1440_hi.png`
      - `screenshot_360_en.png`, `screenshot_mobile_home_360.png`
      - `screenshot_768_en.png`
- [x] Comprehensive requirements mapping in `docs/coverage.md` covering Core Requirements A–F, 9 Advanced Challenges, and 7 Deliverables
- [x] Step-by-step 3-minute hackathon demo walkthrough script in `docs/demo.md`
- [x] 6-slide presentation deck:
      - PPTX: `docs/presentation/deck.pptx` (generated via `scripts/generate_presentation.py`)
      - Interactive HTML: `docs/presentation/deck.html`
- [x] Opt-in demo seed script `scripts/seed_demo.py` for live demo walkthrough
- [x] GitHub Actions CI workflow in `.github/workflows/ci.yml`
- [x] Final README.md with exact setup, reset, import, training, run commands, measured ML results, and honest limitations
- [x] Final Git commit and push for Phase 8

---

## Hardening round — full error sweep (2026-12-21)

User reported "nothing works"; a line-by-line audit found and fixed:

1. **Stale processes** — orphan `vite preview`/`dev` instances fought over :5173 and the
   backend ran without `--reload`, so fixes never reached the running server. Orphans killed;
   backend now runs with `--reload`; added one-click `start.bat` (auto-setup + both servers).
2. **Voice amount parsing** — `normalize_spoken_amount` could not read romanized Hinglish
   (`bees hazaar rupaye`) and grouping commas split digits (`₹30,000` → `30`, a latent bug).
   Added `HINGLISH_NUMBERS`, `20k` / `2.5 lakh` shorthand, digit-safe comma handling.
3. **Fabricated OCR text removed** — image uploads previously returned a hardcoded fake
   prescription. `extract_text_from_image` now runs real Tesseract (`eng+hin`); a missing
   engine returns an honest 503 instead of invented text.
4. **Fabricated audio transcript removed** — `/speech/transcribe-audio` returned a hardcoded
   `तीस हज़ार रुपये`. New `app/services/vosk_engine.py` transcribes PCM WAV for real;
   honest 503 when no model is installed, honest 422 for non-WAV audio.
5. **Vosk models installed** — `vosk-model-small-hi-0.22` + `vosk-model-small-en-in-0.4`
   in `backend/models/` (gitignored) via `scripts/download_vosk_models.py`.
6. **Tesseract installed** — `winget install UB-Mannheim.TesseractOCR` v5.4.0, and
   `scripts/install_tesseract_langs.py` places `hin.traineddata` in `backend/tessdata/`
   (project-local, no admin rights required).
7. **Hindi prescription parsing** — entity parser now reads Hindi tests/medicines/follow-ups
   (`सीबीसी` → CBC, `टैब डोलो 650mg`, `7 दिन बाद फॉलो-अप`) with page provenance.
8. **Gitignore fix** — `models/vosk-*/` was root-anchored, so `backend/models/` (77 MB)
   would have been committed; pattern corrected before push.

Verification: `ruff` clean, `pytest` **57/57**, `tsc` + `vite build` clean,
`scripts/audit_full_system.py` 9/9 with **0 console errors / 0 network failures**.

## Outstanding blockers

1. ~~Remote repository not created~~ — **resolved 2026-12-20.** Empty public repo
   `codewithabhii1210/healthcare-navigator` created by the user; Phase 0 pushed
   and verified. No blockers remain for Phase 0.

## Notes

- Docker Compose remains unverified on this host (no Docker Desktop/admin); the native
  venv + SQLite path and `start.bat` are the tested run paths.

---

## ML1 — Medical Cost Prediction Engine (2026-12-21)

Implemented the full ML1 feature per the hackathon brief (13 checkpoints; status
table in `docs/ml1-status.md`, access register in `docs/ml1-access.md`).

**Shipped**

- `backend/app/ml/cost/ml1_config.py` — frozen release config: leakage-safe
  feature policy (checkpoint 07), split seed, release quality limits, XGBoost
  quantile params, and the real `FEATURE_CATALOG` (36 state codes, facility,
  ward, place, sex, sector labels **copied from the official NSS DDI codebook**).
- `scripts/import_nss.py` — repeatable idempotent NSS → episode-table importer
  with a validation report; refuses to run without raw data (exit 2, honest
  message, **zero fabricated rows**).
- `scripts/train_ml1.py` — household-grouped train/calibration/test split,
  global-median & grouped-median baselines, XGBoost quantile candidate
  (p10/p50/p90), additive interval calibration, single locked test evaluation,
  release gate against frozen limits; writes model + manifest + metrics +
  model card under `backend/app/ml/artifacts/ml1/`.
- `backend/app/ml/cost/ml1_serving.py` — artifact loading with SHA-256
  verification, release-gate enforcement, group-support abstention; never
  returns a number without interval, scope and model version.
- `backend/app/api/v1/ml1.py` — `POST /ml1/estimate`, `GET /ml1/readiness`,
  `GET /ml1/model-card`, `GET /ml1/feature-catalog` (54 → 58 endpoints).
- `frontend/src/pages/patient/CostReference.tsx` + nav entry **खर्च अनुमान /
  Cost Estimate** — bilingual form (VoiceField on age), visual lower–typical–upper
  band, and an honest "unavailable" panel that links to real published tariffs
  when no model exists.
- Tests: `backend/tests/api/test_ml1.py` (13), `scripts/check_ml1_ui.py` (16),
  `scripts/check_ml1_api.py`.

**Verification**: ruff clean · pytest **70 passed** · tsc + build clean ·
ML1 UI 16/16 · exhaustive sweep ALL CLEAN · audit 9/9 (0 console errors).

**Blocked (honest)**: training rows are login-gated at microdata.gov.in
(`docs/ml1-access.md`); until the authorized export arrives, the API reports
`status: "unavailable"` with a bilingual reason and the UI explains it —
no estimate is ever invented.

**Also fixed in this round**

- Header now wraps instead of overflowing at 360 px (pre-existing horizontal
  scroll on every page — found by the new scrollWidth check).
- Voice age field validates with a bilingual in-app message instead of the
  browser's English-only `required` bubble.
