# SwasthyaSahayak | स्वास्थ्य सहायक

**AI-Powered Healthcare Navigator & Medical Cost Optimizer for Tier 2/3 Indian Cities**

Built from scratch for the Indian Healthcare Hackathon. SwasthyaSahayak answers the primary question asked by patients and families in Tier 2 and Tier 3 cities:
> **"Where can I get this service, what could I actually pay, and what should I do next?"**

Delivered as a responsive installable web app (React 19, TypeScript, Vite, Tailwind CSS) backed by a versioned modular monolith API (FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL / SQLite). Runs **100% locally with zero required external paid keys**.

---

## Key Highlights & Innovations

1. **The Single Connected Journey:**
   Carries the selected service, location, room category, budget, and scheme coverage from Discovery $\to$ Estimate $\to$ Comparison $\to$ Plan $\to$ Expense Tracking $\to$ Bill Review under a shared Case ID with saved estimate versions.
2. **Site-Wide Bilingual Voice (`<VoiceField>`):**
   Unified speech-to-text form component wrapping eligible patient and admin inputs (sign-in identifiers, registration, search, symptoms, amounts, dates, bill items). Global listener mutex guarantees only one field listens at a time. Normalizes spoken amounts (`तीस हज़ार रुपये` $\to$ ₹30,000), preserves leading zeros for IDs, and **strictly excludes password and secret fields**.
3. **Local AI & Clinical Specialty Classifier:**
   Curated bilingual training datasets in Hindi and English mapping natural-language complaints to specialties (Orthopedics, Ophthalmology, Radiology, Cardiology, Pathology). Employs low-confidence clarification triggers and **immediate emergency escalation to 112 / 108**, bypassing routine planning.
4. **Transparent Cost Estimates & Cost Regressor:**
   Integer-paise calculations itemizing consultations, diagnostic workups, procedures, and post-discharge care. Reproducible regression model trained on real public Bhopal tariffs evaluated with `GroupKFold` by provider group (Model MAE: ₹54,899.36 vs Median Baseline MAE: ₹55,932.00).
5. **Scheme & Insurance Screening:**
   Rules engine for Ayushman Bharat (PM-JAY) and CGHS Bhopal. Capped benefits, clamped at $\ge 0$; unverified coverage retains the unadjusted gross estimate.
6. **Medical Bill Audit & Anomaly Detection:**
   Upload discharge bills to flag arithmetic errors, same-day duplicate lines, and package inclusion double-charges. Produces respectful questions for the hospital billing desk rather than inflammatory fraud accusations. Approved expenses are imported idempotently.
7. **Data Reliability & Governance:**
   Automated scanner detecting implausible price inversions (lower > typical), zero prices, and contradictory claims. Admin review queue immediately excludes rejected records from patient discovery.

---

## Quick Start & Run Commands

### ⚡ One-Click Start (Windows)
```bat
start.bat
```
Double-click `start.bat` (or run it from a terminal). It automatically:
1. Checks Node.js and creates the Python `.venv` if missing
2. Installs backend (`pip`) and frontend (`npm`) dependencies if missing
3. Seeds the database on first run (real Bhopal OSM/tariff data + ML model)
4. Starts the Backend on **http://localhost:8000** and the Frontend on **http://localhost:5173** in two windows
5. Opens the app in your browser (Hindi is the default language)

### Prerequisites
- Python 3.12 or 3.14
- Node.js 22+ and npm 10+
- Google Chrome (for Playwright e2e checks)
- Optional — image OCR: [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki) (`winget install UB-Mannheim.TesseractOCR`) + `python scripts/install_tesseract_langs.py` for Hindi data. Without it, image uploads fail honestly with a 503 (PDF upload always works; text is never faked).
- Optional — offline voice fallback: `python scripts/download_vosk_models.py` (Hindi + Indian-English Vosk models, ~77 MB).

### 1. Environment Setup
```bash
# Clone the repository
git clone https://github.com/codewithabhii1210/healthcare-navigator.git
cd healthcare-navigator

# Create Python virtual environment
python -m venv .venv
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

# Install backend dependencies
pip install -r backend/requirements-dev.txt

# Install frontend dependencies
cd frontend
npm install
cd ..
```

### 2. Database Setup & Reset
```bash
# Apply Alembic migrations to HEAD
python scripts/reset.py
```

### 3. Import Public Healthcare Data
```bash
# Idempotently imports OpenStreetMap Bhopal facilities, PM-JAY & CGHS schemes, and hospital tariffs
python scripts/import_all.py --force-snapshot
```

### 4. Train & Evaluate ML Cost Model
```bash
# Trains regressor on real Bhopal tariffs and evaluates vs median baseline with GroupKFold
python scripts/train_all.py
```

### 5. Create Secure Administrator Account
```bash
python scripts/create_admin.py --email admin@navigator.local --password "AdminSecurePass2026!" --name "Lead Administrator"
```

### 6. (Optional) Seed Demo Patient Journey
```bash
# OPT-IN ONLY: Seeds demo account (demo.patient@swasthya.local / DemoPatient123!) for live walkthrough
python scripts/seed_demo.py
```

### 7. Run the Application
In Terminal 1 (Backend API):
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# API Docs available at http://localhost:8000/docs
```

In Terminal 2 (Frontend Web App):
```bash
cd frontend
npm run dev
# Web application available at http://localhost:5173
```

---

## Testing & Quality Verification

```bash
# Run all 48 backend unit, API, security, and acceptance tests
cd backend
pytest -v

# Run live Overpass network test
pytest -m live -s

# Run backend linter (Ruff)
ruff check .

# Run frontend TypeScript typecheck
cd ../frontend
npm run lint

# Build frontend production bundle
npm run build

# Run Playwright responsive browser walkthrough
cd ..
python e2e/test_responsive_journey.py

# Capture screenshot comparisons across 360px, 768px, and 1440px
python scripts/capture_screenshots.py
```

---

## Measured ML Results (Held-Out GroupKFold)

- **Dataset:** Bhopal hospital and diagnostic tariff records across 7 distinct provider groups.
- **Features Used at Estimate Time Only:** Service category, hospital type, room category, emergency capability, sample count.
- **Leakage Prevention:** `GroupKFold` by provider group (records from the same facility never appear in both train and test folds).
- **ML Regressor MAE:** **₹54,899.36**
- **Median Baseline MAE:** **₹55,932.00**
- **Decision Rule Outcome:** ML model outperforms baseline by ₹1,032.64 MAE; ML result displayed in labeled evaluation view (`GET /api/v1/admin/ml/evaluation`).
- **Full Dataset Card:** Saved in `backend/app/ml/artifacts/cost_model_metrics.json`.

---

## Acceptance Test Fixture Verification

- **Target Budget:** ₹30,000 (30,00,000 paise)
- **Base Package (including routine diagnostics):** ₹24,000 (24,00,000 paise)
- **Post-discharge Medicines:** ₹2,000 (2,00,000 paise)
- **Post-op Follow-up:** ₹1,000 (1,00,000 paise)
- **Gross Typical Estimate:** ₹27,000 (27,00,000 paise)
- **Coverage Unknown:** Retains **₹27,000** unadjusted figure.
- **PM-JAY Scheme Benefit Scenario:** Possible ₹5,000 eligible benefit gives separate **₹22,000** scenario.
- **Actual Gross Bill:** ₹29,000 (29,00,000 paise).
- **Comparison Rule:** ₹29,000 actual gross bill is compared against the ₹27,000 gross estimate (**₹2,000 above estimate**). Gross actuals are **never** compared to net estimates.
- **Automated Verification:** Verified in `backend/tests/api/test_acceptance_fixture.py`.

---

## Documentation Index

- `docs/coverage.md`: Complete matrix mapping Core Requirements A–F, 9 Advanced Challenges, and 7 Deliverables.
- `docs/voice-coverage.md`: Full input field inventory with speech-to-text enablement, amount normalization, and secret exclusions.
- `docs/source-register.md`: Public source registry with URLs, licenses (ODbL, NDSAP), effective dates, and limitations.
- `docs/demo.md`: Step-by-step 3-minute hackathon demo walkthrough script with talking points.
- `docs/presentation/deck.pptx`: 6-slide presentation deck generated with actual measured ML results.
- `docs/presentation/deck.html`: Interactive browser version of the 6-slide presentation.
- `docs/screenshots/`: Responsive screenshot comparisons at 360px, 768px, and 1440px in English and Hindi.
- `docs/progress.md`: Phase-by-phase development and test execution changelog.

---

## Honest Limitations

1. **Docker Compose Unverified on Host:** `docker-compose.yml` is delivered as the canonical deployment path, but Docker Desktop was not installed on this Windows host. Local execution is tested and verified via native Python/Node virtual environments.
2. **Device Microphone Tests:** Headless test runners do not have physical hardware microphones attached. Automated mocks and normalizers are 100% verified, while real physical device microphone tests are marked *pending hardware* in `docs/voice-coverage.md`.
3. **External LLM Integration:** The product operates 100% offline using local scikit-learn/NumPy classifiers. External LLM integration is disabled by default and requires explicit user opt-in in settings.
4. **Upstream Overpass Rate Limiting:** OpenStreetMap Overpass servers periodically return HTTP 502 at peak capacity. SwasthyaSahayak handles this via a multi-mirror pool and an offline-verified ODbL snapshot fallback (`backend/imports/cache/osm_bhopal_snapshot.json`).
