# Requirement Traceability & Coverage Matrix

This document maps every Core Functional Requirement (A–F), each of the nine Advanced Challenges (C1–C9), and all seven Expected Deliverables (D1–D7) to its corresponding screen, implementation file, automated test, and status.

Evaluation weights: **Innovation 25% · Engineering 25% · AI/ML 25% · UX 15% · Feasibility & Scalability 10%**.

---

## 1. Core Requirements (A – F)

| Req ID | Requirement Description | Primary Screen / UI Component | Implementation File(s) | Automated Test(s) | Status |
|---|---|---|---|---|---|
| **A** | **User Accounts, Consent & Guest Discovery**<br>Patient/Admin roles, consent tracking, optional health profile, permanent guest search bypass. | `src/pages/patient/Login.tsx`<br>`src/components/Header.tsx` | `backend/app/api/v1/auth.py`<br>`backend/app/models/user.py` | `test_auth.py`<br>`test_isolation_security.py` | **100% Implemented & Verified** |
| **B** | **Bilingual Healthcare Assistant**<br>Natural language Hindi/English queries, intent & specialty classifier, clarification trigger, emergency escalation bypass. | `src/pages/patient/AssistantChat.tsx` | `backend/app/api/v1/assistant.py`<br>`backend/app/ml/intent/classifier.py` | `test_assistant.py` | **100% Implemented & Verified** |
| **C** | **Document Understanding & Grounded Summary**<br>Prescription/report text extraction (PDF/image), snippet & page provenance, grounded summary separating facts vs doctor questions. | `src/pages/patient/DocumentUpload.tsx` | `backend/app/api/v1/documents.py`<br>`backend/app/services/document_service.py` | `test_documents.py` | **100% Implemented & Verified** |
| **D** | **Nearby Care & 24x7 Emergency Search**<br>Geolocation + manual search, verified hospital directory, emergency mode with verified numbers (112, 108), straight-line distance. | `src/pages/patient/NearbyCare.tsx` | `backend/app/api/v1/journey.py`<br>`backend/imports/osm_importer.py` | `test_journey.py`<br>`test_importers.py` | **100% Implemented & Verified** |
| **E** | **Transparent Cost Estimates & ML Model**<br>Integer paise calculations, lower/typical/upper ranges, package itemization, trained cost regression vs median baseline with GroupKFold. | `src/pages/patient/Discovery.tsx` | `backend/app/services/pricing_service.py`<br>`backend/app/ml/cost/regressor.py` | `test_acceptance_fixture.py`<br>`test_ml_and_optimizer.py` | **100% Implemented & Verified** |
| **F** | **Scheme Screening, Optimization & Plan Tracking**<br>Versioned scheme screening (PM-JAY, CGHS), multi-criteria ranking, budget optimizer, saved plan timeline with reminders, bill audit. | `src/pages/patient/PlanTracker.tsx`<br>`src/pages/patient/Discovery.tsx` | `backend/app/services/ranking_optimizer.py`<br>`backend/app/services/bill_audit_service.py` | `test_audit_and_reliability.py`<br>`test_journey.py` | **100% Implemented & Verified** |

---

## 2. Nine Advanced Challenges (C1 – C9)

| Challenge ID | Challenge Focus | Implementation File | Verification Evidence | Status |
|---|---|---|---|---|
| **C1** | **Bilingual Speech-to-Text Across Whole Site** | `frontend/src/components/VoiceField.tsx`<br>`backend/app/services/speech_normalizer.py` | Tested on identifiers, search, symptoms, amounts. Passwords strictly excluded. Amount normalizer passes: `तीस हज़ार रुपये` $\to$ `30000`. Inventory in `docs/voice-coverage.md`. | **Verified** |
| **C2** | **Real Public Healthcare Data & Idempotence** | `backend/imports/osm_importer.py`<br>`backend/imports/cghs_pmjay_importer.py`<br>`backend/imports/provider_tariff_importer.py` | Overpass mirror pool with snapshot fallback; 12 real Bhopal facilities; 0 duplicates on re-run (`test_idempotent_import_creates_zero_duplicates`). | **Verified** |
| **C3** | **Trained ML Regressor vs Median Baseline** | `backend/app/ml/cost/regressor.py`<br>`scripts/train_all.py` | GroupKFold cross-validation; Model MAE ₹54,899.36 vs Baseline MAE ₹55,932.00; Labeled admin evaluation view at `/api/v1/admin/ml/evaluation`. | **Verified** |
| **C4** | **Bilingual Intent & Specialty Classifier** | `backend/app/ml/intent/classifier.py`<br>`examples_{hi,en}.json` | Offline Naive Bayes / char n-gram classifier; low confidence (<0.40) triggers clarification; emergency keywords trigger immediate 112/108 bypass. | **Verified** |
| **C5** | **Document Extraction with Snippet Provenance** | `backend/app/services/document_service.py` | `pypdfium2` text extraction; page number and snippet preserved for tests and medicines; human confirmation step before search. | **Verified** |
| **C6** | **Scheme Screening & Benefit Clamping** | `backend/app/services/ranking_optimizer.py` | Strictly enforces `price_type='scheme_reimbursement'` distinct from cash; gross vs net separated; coverage unknown retains gross; payable clamped at $\ge 0$. | **Verified** |
| **C7** | **Multi-Criteria Ranking & Budget Optimizer** | `backend/app/services/ranking_optimizer.py` | Normalizes cost, distance, availability; plain-language score contributions; never cuts required services; computes savings vs median baseline. | **Verified** |
| **C8** | **Medical Bill Audit & Anomaly Detection** | `backend/app/services/bill_audit_service.py` | Detects duplicate lines on same date, arithmetic multiplication errors, package double-charges; provides polite billing desk questions; idempotent expense import. | **Verified** |
| **C9** | **Data Reliability Scanner & Admin Governance** | `backend/app/services/reliability_service.py`<br>`src/pages/admin/AdminDashboard.tsx` | Scans implausible price inversions and zero prices; review queue with approve/reject actions; rejected facilities excluded from recommendations; historical estimates immutable. | **Verified** |

---

## 3. Seven Expected Deliverables (D1 – D7)

| Deliv ID | Deliverable | Location / Command | Verification | Status |
|---|---|---|---|---|
| **D1** | **Runnable Source Code & Modular Architecture** | `backend/` (FastAPI + SQLAlchemy)<br>`frontend/` (React + Vite + TS + Tailwind) | Clean TypeScript typecheck (`tsc --noEmit`), Vite build (1.42s), modular monolith. | **Delivered** |
| **D2** | **Database Migrations** | `backend/alembic/versions/902ccdeab7ad_initial_schema.py` | Applied via `alembic upgrade head`; 17 tables created. | **Delivered** |
| **D3** | **Reproducible Data Import Commands** | `python scripts/import_all.py [--force-snapshot]` | Idempotent multi-source import; documented in `docs/source-register.md`. | **Delivered** |
| **D4** | **Model Training & Evaluation Scripts** | `python scripts/train_all.py`<br>`backend/app/ml/artifacts/cost_model_metrics.json` | Trains regressor, computes GroupKFold MAE in INR vs median baseline. | **Delivered** |
| **D5** | **Empty Import Templates & Reset Commands** | `backend/imports/templates/`<br>`python scripts/reset.py`<br>`python scripts/create_admin.py` | CSV templates for facilities, prices, schemes; secure first admin creation. | **Delivered** |
| **D6** | **Three-Minute Demo Walkthrough Script** | `docs/demo.md` | Step-by-step click guide from symptom to bill audit with bilingual prompts. | **Delivered** |
| **D7** | **Six-Slide Presentation (PPTX & HTML)** | `docs/presentation/deck.html`<br>`docs/presentation/deck.pptx` | 6 slides: Problem, Solution & Journey, Innovation, Architecture, Measured Results, Scalability. | **Delivered** |
