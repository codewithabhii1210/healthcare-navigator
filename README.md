# healthcare-navigator

AI-powered healthcare navigator and medical cost optimizer for Tier 2 / Tier 3
Indian cities. A patient or family member asks one question —
*"Where can I get this service, what could I actually pay, and what should I do next?"*
— and gets one connected answer.

**Status: project setup only. Application code has not been written yet.**

- Original branding. This project does **not** reuse SehatSaarthi code, assets,
  credentials, data, government affiliation, badges, integration claims,
  statistics or emergency numbers.
- Bilingual (English `en-IN` default, Hindi `hi-IN` one tap away).
- Real public data only. Nothing is fabricated — missing sources show an
  actionable empty state instead.

---

## Stack (planned)

| Layer | Choice |
|---|---|
| Frontend | React + Vite + TypeScript + Tailwind, installable PWA, mobile nav |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic |
| Database | PostgreSQL (Docker Compose canonical; no-Docker local path for this machine) |
| ML | scikit-learn — intent classifier, cost regression vs median baseline, action ranker |
| OCR | local Tesseract 5.5.6 with `hin` + `eng` traineddata |
| Speech | browser Web Speech API (hi-IN / en-IN / Hinglish) + local Vosk fallback |
| Maps | Leaflet with OpenStreetMap tiles (attributed) |
| Tests | pytest (unit + API) and Playwright (360 / 768 / 1440 px, both languages) |

---

## Repository layout

```
backend/
  app/api/v1/        versioned REST API
  app/models/        SQLAlchemy models
  app/schemas/       Pydantic schemas
  app/services/      importers, OCR, NLP, pricing, ranking, budget, audit, voice
  app/ml/            model training scripts + artifacts (binaries not committed)
  alembic/           migrations
  imports/           repeatable data importers + source register
  tests/             unit, api, live (tagged), fixtures (synthetic, test-only)
frontend/
  src/components/    shared UI, including the single voice-enabled form field
  src/pages/patient/ patient interface
  src/pages/admin/   administrator interface
  src/i18n/          English / Hindi strings
e2e/                 Playwright browser tests
docs/                coverage, voice inventory, source register, demo, deck
scripts/             setup, reset, first-admin, demo seed, model training
```

---

## Data sources

Every imported source is recorded in `docs/source-register.md` with its URL,
license, geographic scope, retrieval time, effective dates, refresh schedule
and limitations. Planned sources:

| Source | Use | Caveat |
|---|---|---|
| OpenStreetMap (Overpass) | facility locations, Bhopal first | ODbL — attribution required |
| data.gov.in — Hospital Directory (National Health Portal) | facility directory | NDSAP / OGD terms |
| NHA — Health Benefit Package rates | scheme coverage screening | **scheme rates, never shown as a hospital cash price** |
| CGHS Bhopal rate list | reference ranges | **scheme rates, same caveat** |
| Provider-published tariff lists | indicative price ranges | a listing does not confirm current availability |

---

## Setup

> Not yet verified — commands will be filled in and tested as each phase lands.
> See `docs/progress.md` for what is actually done.

```bash
# planned
./scripts/setup        # dependencies, database, migrations, first admin
./scripts/reset        # drop and recreate local schema
./scripts/import_all   # repeatable, idempotent data import
./scripts/train_all    # train and evaluate models
```

---

## Honest limitations

- **Docker is not available on the build machine.** `docker-compose.yml` is
  delivered as the canonical path but is **unverified here**; the no-Docker
  local path is what actually runs during development.
- **Device microphone tests** (real Hindi/English audio on desktop and mobile)
  require physical hardware. If unavailable they are marked *pending* in
  `docs/voice-coverage.md`; automated mocks are recorded separately.
- **No paid or external AI key is required.** An external LLM is an explicit
  opt-in only and is labelled in the UI whenever it is used.
- **No test, import or integration is reported as successful without a
  recorded run.**

---

## Privacy

Uploaded documents are stored privately and never committed. `.env` is
git-ignored; only `.env.example` (keys, no values) is tracked. Medical content
never appears in URLs, analytics or error logs. Synthetic records, mock
responses and seeded accounts are confined to isolated automated tests.
