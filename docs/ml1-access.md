# ML1 Access Register — Data & API Dependencies

> Checkpoint 05. Written **before training**, as required.
> Rule applied: a catalog page alone is **not** evidence of access to training
> rows. Every dependency below has an actual access test with its result.

Last tested: 2026-12-21 (UTC+05:30) from the dev machine (Windows, no VPN).

---

## A. Training-only downloads (episode rows)

### A1. NSS 75th round — Household Social Consumption: Health, 2017–18  **[PRIMARY]**

| Field | Value |
|---|---|
| Purpose | Episode-level inpatient expenditure rows → ML1 training target |
| Official URL | https://microdata.gov.in/nada/index.php/catalog/152 |
| Reference ID | `DDI-IND-MOSPI-NSSO-75Rnd-Sch25.0-July2017-June2018` |
| Producer | NSSO / MoSPI, Government of India |
| Status | **Public catalog, RESTRICTED microdata (login required)** |
| Actual access test | `GET /catalog/152/get-microdata` → **"Login to access data. To access data for this study, user must be logged in."** (HTTP 200, gate page; no file served) |
| Free tier / fee | Free account (registration required); no fee observed |
| Required account | microdata.gov.in (NADA) login |
| Env var | — (download is manual/one-time, not a runtime API) |
| Setup | Register → request study 152 → download the level files |
| **Precise feature blocked** | `scripts/train_ml1.py` cannot build the episode table; no model can be released; `POST /api/v1/ml1/estimate` stays in `unavailable` state |
| License / terms | MoSPI microdata dissemination terms — must be re-read at download time and recorded in the manifest (§D) |

**What WAS obtained without login (evidence of schema, not of rows):**

| Artifact | Path | Size | Proves |
|---|---|---|---|
| DDI codebook (XML) | `backend/imports/nss/ddi_75th.xml` | 3,221,640 B | target variable exists |
| DDI JSON | `backend/imports/nss/ddi_75th.json` | 14,158 B | machine-readable schema |
| Data layout | `backend/imports/nss/datalay75_250.xls` | 95,744 B | fixed-width record structure, 13 levels, byte positions |
| Questionnaire Sch 25.0 | `backend/imports/nss/Sch_25_questionnaire.pdf` | 913,390 B | collection instrument |
| README 75/25.0 | `backend/imports/nss/README75_25.pdf` | 36,571 B | release notes |
| Estimation procedure | `backend/imports/nss/Estimation_Procedure_NSS_75.pdf` | 1,454,777 B | weight usage (NSS/NSC/MULT) |

**Target definition verified from the DDI (independent check, checkpoint 04):**

- `Medical_expenditure_totalitem_Rs` (file `F23` = *Block 7, Level 6*, item 1–14)
  — label: *"expenditure for treatment during stay at hospital … Package + non-package"*.
  This is the **medical** total → matches ML1's "exclude travel and income loss".
- `Expenditure_Total_items_Rs` = `Medical_expenditureRs_total_item` +
  `Transport_for_patient_Rs` + `Other_non_medical_expenses_Rs` → **NOT** the
  target (contains transport/non-medical, which ML1 excludes).
- Join keys present: `FSU`, `Sample_hhld_No` (**Common-ID**), `Level`,
  `Srl_no_of_member_hospitalised` (F22), `Person_serial_no` (F19),
  `Sector` (rural/urban), `District`, `NSS-Region`.
- Available **pre-estimation** predictors (leakage-safe): `Age`, `Gender`,
  `Sector`, `Type_of_medical_institution`, `Type_of_ward`,
  `Place_of_hospitalisation_code`, `General_education`, `Duration_of_stay_*`
  (excluded by policy — see §E).
- Survey weights: `NSS`, `NSC`, `MULT` on level-01 records.

### A2. NSS 80th round — Health, Jan–Dec 2025  **[PREFERRED if suitable]**

| Field | Value |
|---|---|
| Purpose | Newer reference period; preferred over A1 per brief |
| Official URL | https://microdata.gov.in/nada/index.php/catalog/290 |
| Reference ID | `DDI-IND-NSO-HSCHealth80R-Jan2025-Dec2025` |
| Status | **Public catalog, RESTRICTED microdata (login required)** |
| Actual access test | `GET /catalog/290/get-microdata` → **login gate** (same as A1) |
| Free tier / fee | Free account; no fee observed |
| Required account | microdata.gov.in (NADA) login |
| **Precise feature blocked** | Same as A1 — newer price year for the same target |
| Coverage note (from catalog) | 17,520 FSUs, 139,732 households, 4 sub-rounds of 2025 |
| DDI obtained | `backend/imports/nss/ddi_80th.xml` (157,805 B) — schema only |

**Decision rule recorded now:** prefer **A2 (2025)** if its episode +
expenditure blocks are complete on download; fall back to **A1 (2017–18)**.
Never pool the two years without harmonising definitions and price years;
historical rupees are labelled with their reference period.

### A3. Alternative authorized de-identified provider records

| Field | Value |
|---|---|
| Purpose | Procedure / city / room detail the survey may lack |
| Status | **Not yet located with a verifiable training+deployment+redistribution license** |
| Access test | No candidate found that passes the license check as of 2026-12-21 |
| **Precise feature blocked** | Facility-level and room-level granularity beyond what the survey provides |
| Rule | Published hospital tariffs in `price_records` stay **separately sourced quotes** — never converted into patient bills, never used as fake episode rows |

---

## B. Runtime APIs (served by this app — no external key)

| Dependency | Purpose | Status | Access test |
|---|---|---|---|
| `POST /api/v1/ml1/estimate` | typed inference endpoint | implemented, returns `unavailable` until a validated artifact exists | live-tested in `tests/api/test_ml1.py` |
| `GET /api/v1/ml1/readiness` | readiness/artifact status | implemented | live-tested |
| `GET /api/v1/ml1/model-card` | model version, metrics, scope | implemented | live-tested |
| Local artifact store `backend/app/ml/artifacts/ml1/` | trusted artifact loading w/ checksum | implemented; empty until training | verified by tests |
| Existing tariff APIs (`/services/search`, `/journey/*`) | untouched ML2–5 behaviour | healthy (54/54 endpoint sweep) | `scripts/audit_full_system.py` |

**No paid AI key is required.** Local training and local inference only.
No external LLM is called by ML1.

---

## C. Accounts / secrets needed from the user

| Need | Where it goes | Never |
|---|---|---|
| microdata.gov.in login **or** an authorized export of study 152/290 | export → `backend/imports/nss/raw/` (gitignored); login → user's own browser session | **never paste passwords or API keys in chat** |
| (none other) | — | — |

**Exact file layout requested for the export** (drop files here, nothing else needed):

```
backend/imports/nss/raw/
├── README.txt                  # which study, which level, download date
├── R75250L01.*                 # level 01  (household/FSU, weights)
├── R75250L04.*  or L05.*       # person roster (age, gender, education)
├── R75250L06.*                 # Block 7 Level 6 → Medical_expenditure_totalitem_Rs
├── R75250L07.*                 # Block 7 Level 7 (place of hospitalisation)
└── ... (other levels as released)
```

For study 290 (2025) use the same layout with its own file names. Fixed-width
text, CSV or `.sav` are all accepted — the importer auto-detects.

---

## D. Manifest (filled at download; raw data stays out of Git)

| key | value |
|---|---|
| source_url | *pending — A1 or A2* |
| release | *pending* |
| retrieved_at | *pending* |
| license | *pending — MoSPI terms re-read at download* |
| checksum_sha256 | *pending* |
| refresh_instruction | one-time survey release; re-check catalog yearly |
| rows_imported | *pending* |
| importer | `python scripts/import_nss.py --validate` (idempotent, run twice) |

`backend/imports/nss/raw/` is gitignored (covered by `backend/imports/raw/`
rule + explicit `backend/imports/nss/raw/`).

---

## E. Information-leakage policy frozen for ML1 (checkpoint 07)

Allowed at estimation time: age band, sex, state/region, rural–urban sector,
planned facility category, confirmed service group, ward category **only if**
collected pre-admission.

Never used as predictors: actual length of stay, final diagnosis, final bill
components, reimbursements, insurance payouts, household/person IDs, patient
budget, survey weights as a feature, any post-treatment field.

Partitions keep households together (Common-ID); newer period held out when
both years are available; encoders/imputers fit on training data only.

---

## F. Summary

| | |
|---|---|
| Legally usable episode rows in hand? | **NO — BLOCKED at login gate** |
| Schema/target verified? | **YES** (DDI + layout + questionnaire) |
| Reproducible import counts? | pending rows |
| Smallest next action | User provides authorized export (A1/A2) into `backend/imports/nss/raw/`, or a NADA login via a local secret — **not chat** |
