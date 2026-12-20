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
- [x] `git init` on branch `main`, 34 files, commit `ca0ee98`
- [x] First commit made — `chore: project setup (Phase 0) - repo skeleton, git config, env template`
- [ ] First push to `github.com/codewithabhii1210/healthcare-navigator`
      — **blocked: remote repository not created yet (GitHub API returned 404
      on 2026-12-20). `git remote add` runs as soon as the empty repo exists.**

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

- [ ] pinned dependency files (backend + frontend)
- [ ] Alembic migrations for the full schema
- [ ] secure first-admin setup command
- [ ] patient / admin sessions, CSRF, rate limits
- [ ] admin catalog CRUD
- [ ] push

## Phase 2 — Real data and source register

- [ ] source register table + `docs/source-register.md`
- [ ] OSM Overpass importer (Bhopal first, mirror pool, backoff, snapshot)
- [ ] data.gov.in Hospital Directory importer
- [ ] NHA PM-JAY package rates importer (labelled scheme rates)
- [ ] CGHS Bhopal reference rates importer (labelled scheme rates)
- [ ] provider-published tariff importer
- [ ] validation, dedupe, idempotent refresh, admin status view
- [ ] `pytest -m live` real-data walkthrough
- [ ] push

## Phase 3 — Vertical journey

- [ ] guest search → estimate → compare → plan → reload from DB
- [ ] shared case ID + saved estimate versions
- [ ] push

## Phase 4 — Voice everywhere

- [ ] shared `<VoiceField>` component
- [ ] Web Speech (hi-IN / en-IN / Hinglish) + Vosk fallback, provider labelled
- [ ] consent, editable transcript, amount normalisation, secret-field exclusion
- [ ] `docs/voice-coverage.md` input inventory
- [ ] push

## Phase 5 — M2 assistant, M3 documents, M4 search

- [ ] bilingual intent/specialty classifier (offline path)
- [ ] OCR pipeline + extractive grounded summary
- [ ] linked list + map search, emergency mode
- [ ] push

## Phase 6 — M5 estimates, M6 schemes, M7 compare

- [ ] integer-paise estimator with ranges and evidence quality
- [ ] trained cost model vs median baseline (grouped CV, MAE in INR)
- [ ] scheme screening rules engine
- [ ] comparison ranking + budget optimizer
- [ ] push

## Phase 7 — M8 planning, M9 bill audit, M10 admin reliability

- [ ] journey planner + tz-aware deduplicated reminders
- [ ] bill audit with one-time expense import
- [ ] admin review queue, CSV import, audit log
- [ ] push

## Phase 8 — Verification and handoff

- [ ] pytest, lint, typecheck, build — all green, output recorded
- [ ] Playwright at 360 / 768 / 1440 px in both languages
- [ ] accessibility, privacy, error handling, mobile checks
- [ ] screenshots (personal details removed)
- [ ] `docs/coverage.md`, `docs/voice-coverage.md`
- [ ] 3-minute demo walkthrough + 6-slide deck
- [ ] final push

---

## Outstanding blockers

1. **Remote repository** `github.com/codewithabhii1210/healthcare-navigator` does
   not exist yet — user to create it empty (no README / .gitignore / license),
   then the first push can go out.

## Notes

- No application code written yet (per instruction).
