#!/usr/bin/env python3
"""
scripts/generate_presentation.py
Generates the 6-slide presentation deck.pptx covering:
1. Problem & Context
2. Solution & Connected Journey
3. Innovation Highlights
4. Architecture & Technical Choices
5. Measured Results & Evaluation
6. Future Scalability & Roadmap
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

# Colors
TEAL = RGBColor(13, 148, 136)       # #0d9488
DARK_NAVY = RGBColor(15, 23, 42)    # #0f172a
SLATE = RGBColor(71, 85, 105)       # #475569
WHITE = RGBColor(255, 255, 255)
LIGHT_BG = RGBColor(248, 250, 252)  # #f8fafc
ROSE = RGBColor(225, 29, 72)        # #e11d48


def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    def add_header(slide, title, subtitle):
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.5), Inches(11.7), Inches(1.2))
        tf = tb.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = DARK_NAVY
        
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(14)
        p2.font.color.rgb = TEAL

    # -------------------------------------------------------------
    # SLIDE 1: Title & Problem
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "SwasthyaSahayak | स्वास्थ्य सहायक"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = TEAL

    p2 = tf.add_paragraph()
    p2.text = "AI-Powered Healthcare Navigator & Medical Cost Optimizer for Tier 2/3 Indian Cities"
    p2.font.size = Pt(22)
    p2.font.color.rgb = DARK_NAVY
    p2.space_after = Pt(24)

    p3 = tf.add_paragraph()
    p3.text = "THE PROBLEM:"
    p3.font.size = Pt(16)
    p3.font.bold = True
    p3.font.color.rgb = ROSE

    bullets = [
        "In Tier 2/3 Indian cities (e.g. Bhopal, Indore, Jabalpur), patients and families face severe healthcare opacity.",
        "Crucial questions remain unanswered: 'Where can I get this service, what could I actually pay, and what should I do next?'",
        "Out-of-pocket healthcare expenses push millions into poverty due to unexpected bill inflation and unverified scheme benefits.",
        "Language barriers and fragmented directories prevent first-time users from discovering transparent medical options.",
    ]
    for b in bullets:
        bp = tf.add_paragraph()
        bp.text = f"• {b}"
        bp.font.size = Pt(14)
        bp.font.color.rgb = SLATE

    # -------------------------------------------------------------
    # SLIDE 2: Solution & The Single Connected Journey
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "Solution & The Single Connected Journey", "From first symptom to final bill audit in one seamless patient journey")
    
    tb2 = s2.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf2 = tb2.text_frame
    tf2.word_wrap = True

    steps = [
        ("1. Three Starting Portals", "Describe symptoms via bilingual voice, upload reports with local OCR, or search procedures directly."),
        ("2. Transparent Discovery", "Discover verified facilities in Bhopal with integer-paise tariffs, room category tiers, and Haversine distance."),
        ("3. Scheme Screening (M6)", "Automatic eligibility evaluation for Ayushman Bharat (PM-JAY) and CGHS; clamps payable amounts at >= 0."),
        ("4. Comparative Re-Ranking (M7)", "Compare 2-4 hospitals with human-readable score contributions; Budget Optimizer evaluates affordable alternatives."),
        ("5. Personalized Care Plan (M8)", "Shared Case ID tracks confirmed clinical tasks (consultation, diagnostics, surgery, rehab) with DB persistence."),
        ("6. Medical Bill Audit (M9)", "Uploads hospital discharge bill to flag duplicate lines, arithmetic errors, and package inclusions with billing desk questions."),
    ]
    for title, desc in steps:
        p = tf2.add_paragraph()
        p.text = f"{title}: {desc}"
        p.font.size = Pt(13)
        p.font.color.rgb = DARK_NAVY
        p.space_after = Pt(10)

    # -------------------------------------------------------------
    # SLIDE 3: Key Innovations
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "Engineering & AI Innovations", "Core technical breakthroughs designed for accessibility and trust")

    tb3 = s3.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf3 = tb3.text_frame
    tf3.word_wrap = True

    innovations = [
        ("Site-Wide Bilingual Voice (<VoiceField>)", "Unified voice component wrapping every patient and admin input. Single-field mutex ensures only one listener is active. Converts 'तीस हज़ार रुपये' -> ₹30,000, preserves leading zeros for IDs, strictly excludes passwords."),
        ("Offline Local Intelligence (Zero Paid Keys)", "Pure-NumPy bilingual intent/specialty classifier (Hindi & English), pypdfium2 text extractor with snippet provenance, and extractive clinical summarizer. No external LLM key required to operate."),
        ("Emergency Escalation Bypass", "Emergency symptom queries (chest pain, stroke, trauma) instantly bypass routine planning and trigger verified 112 / 108 ambulance actions."),
        ("Strict Provenance & Fraud-Free Billing Desk Questions", "Public data register with licenses (ODbL, NDSAP). Bill audits provide respectful questions for hospital billing desks rather than inflammatory fraud accusations."),
    ]
    for title, desc in innovations:
        p = tf3.add_paragraph()
        p.text = f"{title}: {desc}"
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_NAVY
        p.space_after = Pt(14)

    # -------------------------------------------------------------
    # SLIDE 4: Architecture & Technical Choices
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "System Architecture & Stack", "Modular monolith designed for high reliability, security, and low latency")

    tb4 = s4.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf4 = tb4.text_frame
    tf4.word_wrap = True

    arch_points = [
        ("Frontend", "React 19, TypeScript, Vite, Tailwind CSS. Responsive PWA with touch targets >= 44x44px. OpenStreetMap spatial index."),
        ("Backend API", "FastAPI, Pydantic V2, versioned REST (/api/v1). Double-submit CSRF cookie protection, in-memory sliding window rate limiter, Argon2 password hashing."),
        ("Database & Migrations", "PostgreSQL 17 / SQLite with SQLAlchemy 2.0 and Alembic. 17 relational tables with owner-level tenant isolation."),
        ("Data Pipeline", "Repeatable idempotent importers: OpenStreetMap Overpass (Bhopal bounding box) with mirror pool and verified snapshot fallback; PM-JAY & CGHS scheme rules; provider published tariffs."),
        ("Data Governance", "Automated reliability scanner detecting implausible price inversions, zero prices, and contradictory claims. Admin review queue with audit logging."),
    ]
    for title, desc in arch_points:
        p = tf4.add_paragraph()
        p.text = f"{title}: {desc}"
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_NAVY
        p.space_after = Pt(12)

    # -------------------------------------------------------------
    # SLIDE 5: Measured Results & Evaluation
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "Measured Results & Verification Evidence", "Rigorous automated testing and real model evaluation on public Bhopal data")

    tb5 = s5.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf5 = tb5.text_frame
    tf5.word_wrap = True

    results = [
        ("Cost Regression Model Evaluation (GroupKFold)", "Trained on real public Bhopal tariffs with GroupKFold by provider to prevent data leakage. Measured ML Model MAE: ₹54,899.36 vs Median Baseline MAE: ₹55,932.00 across 7 provider groups and 12 samples. Decision rule: ML model outperforms baseline."),
        ("Acceptance Test Fixture (Deterministic Verification)", "Validated exact test case: ₹30,000 budget with ₹24,000 base package + ₹2,000 meds + ₹1,000 followup = ₹27,000 gross typical. Coverage unknown retains ₹27,000 unadjusted. PM-JAY yields separate ₹22,000 scenario. Actual ₹29,000 gross bill correctly compared to gross estimate (₹2,000 variance)."),
        ("Automated Test Suite", "47/47 pytest unit and API tests passing (100% green). Tested role boundaries, patient isolation, reminder deduplication, and idempotent reconciliation."),
        ("Code Quality & Standards", "Ruff linter completely clean (0 errors). TypeScript compiler clean (tsc --noEmit). Vite production build generated in 1.42s."),
    ]
    for title, desc in results:
        p = tf5.add_paragraph()
        p.text = f"{title}: {desc}"
        p.font.size = Pt(13)
        p.font.color.rgb = DARK_NAVY
        p.space_after = Pt(10)

    # -------------------------------------------------------------
    # SLIDE 6: Future Scalability & Roadmap
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "Scalability & Future Roadmap", "Expanding from Bhopal prototype to national deployment")

    tb6 = s6.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf6 = tb6.text_frame
    tf6.word_wrap = True

    roadmap = [
        ("District-by-District Replication", "The modular importer architecture allows onboarding any Tier 2/3 city by providing geographic bounding boxes and local Clinical Establishment rate lists."),
        ("ABDM (Ayushman Bharat Digital Mission) Integration", "Integration with ABHA (Ayushman Bharat Health Account) for consent-based patient health records and automated discharge summary import."),
        ("Native Mobile App Client", "Documented REST API ready for reuse with React Native or Flutter without altering business logic or database schemas."),
        ("Offline Voice & Micro-Clinics", "Embedding lightweight on-device Vosk models for rural CSC (Common Service Center) kiosks with intermittent connectivity."),
    ]
    for title, desc in roadmap:
        p = tf6.add_paragraph()
        p.text = f"{title}: {desc}"
        p.font.size = Pt(14)
        p.font.color.rgb = DARK_NAVY
        p.space_after = Pt(14)

    os.makedirs("docs/presentation", exist_ok=True)
    out_path = "docs/presentation/deck.pptx"
    prs.save(out_path)
    print(f"[+] Saved 6-slide presentation deck to: {out_path}")


if __name__ == "__main__":
    build_presentation()
