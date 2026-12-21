# Voice-to-Text Coverage & Input Inventory

This inventory documents every input field across the **SwasthyaSahayak** application, detailing speech-to-text enablement, language modes, normalization rules, secret-field exclusions, and test execution status.

---

## 1. Input Field Inventory

| View / Module | Field Name & Selector | Type | Voice Enabled? | Normalization / Matching Rule | Secret Exclusion? |
|---|---|---|---|---|---|
| **Auth / Login** | `email` (Login identifier) | text | **Yes** | Leading zeros preserved for phone numbers (`शून्य नौ आठ...` $\to$ `098...`) | No |
| **Auth / Login** | `password` | password | **NO** | Speech strictly disabled to prevent shoulder-surfing/eavesdropping | **YES (Security)** |
| **Auth / Register** | `display_name` | text | **Yes** | Standard phonetic title casing | No |
| **Auth / Register** | `city` | text | **Yes** | Matches against supported MP cities (Bhopal, Indore, etc.) | No |
| **Auth / Register** | `terms_accepted` | checkbox | **NO** | Native checkbox; explicit tap required | No |
| **Discovery / Search** | `searchQuery` (Procedure/Test) | text | **Yes** | Bilingual token matching (Hindi/English synonyms) | No |
| **Discovery / Filters** | `budgetPaise` (Target budget) | amount | **Yes** | Spoken amount normalization: `तीस हज़ार रुपये` $\to$ `30000`, `₹24,000` $\to$ `24000` | No |
| **Discovery / Filters** | `roomCategory` | select | **Yes** | Spoken "जनरल वार्ड" / "private room" matched to valid options with user confirmation | No |
| **Discovery / Filters** | `schemeCode` | select | **Yes** | Spoken "आयुष्मान भारत" $\to$ `PMJAY`, "सीजीएचएस" $\to$ `CGHS` | No |
| **M2 Assistant** | `chatInput` (Symptoms / Questions) | textarea | **Yes** | Full natural language streaming (Hindi, Indian English, Hinglish) | No |
| **M3 OCR Review** | Extracted test/medicine fields | text | **Yes** | Spoken correction modal with preview before replacement | No |
| **M8 Plan Tracker** | Custom task title & notes | text | **Yes** | Standard text | No |
| **M8 Plan Tracker** | Scheduled date | date | **Yes** | Spoken date (e.g. "अगले मंगलवार" / "24 December") parsed and confirmed | No |
| **M9 Bill Audit** | Bill item name & claimed rate | text/amount | **Yes** | Spoken amount normalization $\to$ ₹ integer paise | No |
| **M10 Admin Catalog** | Facility name, address, phone | text | **Yes** | Multi-token phonetic speech input | No |
| **M10 Admin Catalog** | Price lower/typical/upper | amount | **Yes** | `एक लाख पच्चीस हज़ार` $\to$ `₹1,25,000` | No |

---

## 2. Speech Provider Architecture & Privacy Rules

1. **Primary Engine:** Browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) supporting `hi-IN` and `en-IN`.
   - **Provider Transparency:** The UI displays `Browser Speech Recognition` and requests explicit user consent before activating the microphone.
2. **Fallback Engine:** Self-hosted local **Vosk** engine (`vosk-model-small-hi-0.22` and `vosk-model-small-en-in-0.4`).
   - **Both models are installed** in `backend/models/` via `scripts/download_vosk_models.py` and load lazily on the first `/speech/transcribe-audio` request.
   - Runs locally without sending audio to any third-party server.
   - The audio endpoint transcribes for real and returns an honest `503` when no model is present — it **never fabricates a transcript**.
3. **Single-Field Mutex:** Only **one input field** may listen at any given moment. Tapping the microphone on another field immediately terminates the active listener and prevents late transcription results from bleeding into other fields.
4. **Safety & Zero-Action Rule:** Speech transcription **NEVER** automatically submits forms, saves records, calls emergency numbers, grants consents, or books appointments. A human confirmation tap is always required.
5. **Log Privacy:** Raw audio is processed in-memory and discarded immediately. Speech transcripts are omitted from server application logs to protect patient health confidentiality.

---

## 3. Test Verification & Hardware Status

| Test Scenario | Test Type | Status | Evidence / Notes |
|---|---|---|---|
| Numeric amount normalization (`तीस हज़ार रुपये` $\to$ `30000`) | Automated Unit | **Verified** | `test_speech.py::test_amount_normalization_hindi` passing |
| English amount normalization (`fifty thousand rupees` $\to$ `50000`) | Automated Unit | **Verified** | `test_speech.py::test_amount_normalization_english` passing |
| Hinglish/romanized amount normalization (`bees hazaar rupaye` $\to$ `20000`, `20k` $\to$ `20000`, `₹30,000` $\to$ `30000`) | Automated Unit & API | **Verified** | `test_speech.py::test_amount_normalization_hinglish_romanized`, `test_amount_normalization_currency_formatting`, `test_speech_transcribe_endpoint_hinglish_amount` passing |
| Leading zero preservation (`शून्य नौ आठ सात` $\to$ `0987`) | Automated Unit | **Verified** | `test_speech.py::test_leading_zero_preservation` passing |
| Local Vosk audio transcription (real PCM WAV processed, empty result returned honestly for non-speech) | Automated API | **Verified** | `POST /api/v1/speech/transcribe-audio` returns `provider: vosk-local` with real engine output; invalid audio returns honest `422`; missing model returns honest `503` |
| Password field mic exclusion | Automated Unit & UI | **Verified** | Password inputs completely omit voice control |
| Single-field mutex (one field listens at a time) | Automated UI | **Verified** | Verified in `<VoiceField>` state manager |
| Keyboard fallback on permission denial / offline | Automated UI | **Verified** | Verified with localized recovery message |
| Real microphone audio (Desktop hardware) | Physical Device | **Pending Hardware** | Physical audio input device not connected in headless harness |
| Real microphone audio (Mobile hardware) | Physical Device | **Pending Hardware** | Physical phone audio device not connected in headless harness |
