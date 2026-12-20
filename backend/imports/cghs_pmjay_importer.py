from datetime import datetime, timezone
from typing import Dict, Any
from sqlalchemy.orm import Session

from app.models.source import SourceRegister
from app.models.facility import Specialty, Service
from app.models.pricing import Scheme


def utcnow():
    return datetime.now(timezone.utc)


def seed_specialties_and_services(db: Session) -> Dict[str, Service]:
    specialties_data = [
        {
            "code": "orthopedics",
            "name_en": "Orthopedics & Joint Replacement",
            "name_hi": "हड्डी एवं जोड़ रोग (ऑर्थोपेडिक्स)",
            "description_en": "Care for bones, joints, ligaments, tendons, and joint replacements.",
            "description_hi": "हड्डियों, जोड़ों, लिगामेंट्स और जोड़ प्रत्यारोपण से संबंधित उपचार।",
            "keywords": ["knee pain", "joint replacement", "fracture", "arthritis", "घुटने का दर्द", "हड्डी", "जोड़"],
        },
        {
            "code": "ophthalmology",
            "name_en": "Ophthalmology (Eye Care)",
            "name_hi": "नेत्र रोग (आई केयर)",
            "description_en": "Comprehensive eye care, cataract surgery, and vision correction.",
            "description_hi": "आँखों की देखभाल, मोतियाबिंद ऑपरेशन और दृष्टि सुधार।",
            "keywords": ["cataract", "eye surgery", "vision", "मोतियाबिंद", "आँख की सर्जरी"],
        },
        {
            "code": "radiology",
            "name_en": "Radiology & Diagnostic Imaging",
            "name_hi": "रेडियोलॉजी एवं इमेजिंग जांच",
            "description_en": "MRI, CT scans, Ultrasound, and X-ray diagnostics.",
            "description_hi": "एमआरआई, सीटी स्कैन, अल्ट्रासाउंड और एक्स-रे जांच।",
            "keywords": ["mri", "ct scan", "ultrasound", "x-ray", "एमआरआई", "सीटी स्कैन", "अल्ट्रासाउंड"],
        },
        {
            "code": "cardiology",
            "name_en": "Cardiology (Heart Care)",
            "name_hi": "हृदय रोग (कार्डियोलॉजी)",
            "description_en": "Heart diagnostics, angiography, angioplasty, and cardiac consultations.",
            "description_hi": "हृदय रोग, एंजियोग्राफी, एंजियोप्लास्टी और हृदय परामर्श।",
            "keywords": ["chest pain", "heart", "angioplasty", "ecg", "सीने में दर्द", "हार्ट", "दिल"],
        },
        {
            "code": "general_surgery",
            "name_en": "General & Laparoscopic Surgery",
            "name_hi": "सामान्य एवं लेप्रोस्कोपिक सर्जरी",
            "description_en": "Appendectomy, hernia repair, gallbladder removal.",
            "description_hi": "अपेंडिक्स, हर्निया और पित्त की थैली का ऑपरेशन।",
            "keywords": ["appendix", "hernia", "gallbladder", "stone", "अपेंडिक्स", "पथरी"],
        },
        {
            "code": "pathology",
            "name_en": "Pathology & Clinical Laboratory",
            "name_hi": "पैथोलॉजी एवं लैब जांच",
            "description_en": "Complete blood counts, metabolic profiles, lipid tests.",
            "description_hi": "रक्त परीक्षण, सीबीसी, लिपिड प्रोफाइल और यूरिन जांच।",
            "keywords": ["blood test", "cbc", "lipid profile", "खू़न जांच", "सीबीसी"],
        },
    ]

    specialty_map = {}
    for spec in specialties_data:
        existing = db.query(Specialty).filter(Specialty.code == spec["code"]).first()
        if not existing:
            existing = Specialty(**spec)
            db.add(existing)
            db.flush()
        specialty_map[spec["code"]] = existing

    services_data = [
        # Ortho headline package & test fixture
        {
            "code": "ORTHO-TKR",
            "specialty_code": "orthopedics",
            "category": "package",
            "name_en": "Total Knee Replacement (Unilateral)",
            "name_hi": "टोटल नी रिप्लेसमेंट (एक घुटना)",
            "description_en": "Complete unilateral knee joint replacement package with implant, OT, hospital stay and routine post-op care.",
            "description_hi": "एक घुटने का सम्पूर्ण जोड़ प्रत्यारोपण पैकेज, जिसमें इम्प्लांट, ऑपरेशन थिएटर और नियमित अस्पताल देखभाल शामिल है।",
        },
        {
            "code": "ORTHO-CONSULT",
            "specialty_code": "orthopedics",
            "category": "consultation",
            "name_en": "Senior Orthopedic Specialist Consultation",
            "name_hi": "वरिष्ठ हड्डी रोग विशेषज्ञ परामर्श",
            "description_en": "Specialist assessment of joints, pain, and surgical suitability.",
            "description_hi": "हड्डी व जोड़ विशेषज्ञ द्वारा जांच एवं परामर्श।",
        },
        # Ophthalmology
        {
            "code": "EYE-CATARACT-PHACO",
            "specialty_code": "ophthalmology",
            "category": "package",
            "name_en": "Cataract Surgery with Foldable IOL (Phacoemulsification)",
            "name_hi": "मोतियाबिंद सर्जरी (फेको पद्धति, फोल्डेबल लेंस सहित)",
            "description_en": "Day-care sutureless cataract extraction with intraocular lens.",
            "description_hi": "डे-केयर फेको मोतियाबिंद ऑपरेशन, आधुनिक इंट्राऑकुलर लेंस के साथ।",
        },
        # Diagnostic Imaging
        {
            "code": "DIAG-MRI-KNEE",
            "specialty_code": "radiology",
            "category": "test",
            "name_en": "MRI Scan — Knee Joint (Single)",
            "name_hi": "एमआरआई स्कैन — घुटना जोड़",
            "description_en": "High-resolution 1.5T/3T MRI of the knee joint with contrast if needed.",
            "description_hi": "घुटने के जोड़ का उच्च-रिज़ॉल्यूशन एमआरआई स्कैन।",
        },
        {
            "code": "DIAG-CBC",
            "specialty_code": "pathology",
            "category": "test",
            "name_en": "Complete Blood Count (CBC with ESR)",
            "name_hi": "कम्प्लीट ब्लड काउंट (सीबीसी जांच)",
            "description_en": "Essential routine blood work including hemoglobin, TLC, DLC and platelets.",
            "description_hi": "नियमित रक्त जांच, हीमोग्लोबिन, टीएलसी और प्लेटलेट्स सहित।",
        },
        # Laparoscopy
        {
            "code": "SURG-LAP-CHOLE",
            "specialty_code": "general_surgery",
            "category": "package",
            "name_en": "Laparoscopic Cholecystectomy (Gallbladder Stone)",
            "name_hi": "लेप्रोस्कोपिक गॉलब्लैडर सर्जरी (दूरबीन द्वारा पित्त की थैली की पथरी)",
            "description_en": "Minimally invasive keyhole surgical removal of the gallbladder.",
            "description_hi": "दूरबीन पद्धति द्वारा पित्त की थैली का ऑपरेशन।",
        },
    ]

    service_map = {}
    for svc in services_data:
        spec = specialty_map.get(svc["specialty_code"])
        existing = db.query(Service).filter(Service.code == svc["code"]).first()
        if not existing:
            existing = Service(
                code=svc["code"],
                specialty_id=spec.id if spec else None,
                category=svc["category"],
                name_en=svc["name_en"],
                name_hi=svc["name_hi"],
                description_en=svc.get("description_en"),
                description_hi=svc.get("description_hi"),
            )
            db.add(existing)
            db.flush()
        service_map[svc["code"]] = existing

    db.commit()
    return service_map


def import_cghs_and_pmjay_schemes(db: Session) -> Dict[str, Any]:
    # 1. Register Source for PM-JAY
    pmjay_source = db.query(SourceRegister).filter(SourceRegister.source_key == "nha_pmjay").first()
    if not pmjay_source:
        pmjay_source = SourceRegister(
            source_key="nha_pmjay",
            source_name="National Health Authority (NHA) — PM-JAY Health Benefit Packages",
            source_url="https://nha.gov.in/PackagesAndRates",
            license="Official Government Publication / Open Public Guidance",
            geographic_scope="National / Madhya Pradesh Empanelment",
            effective_from="2022-04-01",
            refresh_schedule="Quarterly",
            limitations="Rates represent government scheme reimbursement ceilings to empanelled hospitals, NOT direct patient cash prices.",
            record_count=0,
            last_sync_status="never",
        )
        db.add(pmjay_source)
        db.flush()

    # 2. Register Source for CGHS
    cghs_source = db.query(SourceRegister).filter(SourceRegister.source_key == "cghs_bhopal").first()
    if not cghs_source:
        cghs_source = SourceRegister(
            source_key="cghs_bhopal",
            source_name="CGHS Bhopal Empanelled Hospital Tariff & Rates",
            source_url="https://www.nitttrbpl.ac.in/files/CGHS22032024.pdf",
            license="Official Government Health Scheme Publication",
            geographic_scope="Bhopal, Madhya Pradesh",
            effective_from="2024-03-22",
            refresh_schedule="Quarterly",
            limitations="Applicable to central government pensioners and employees at empanelled facilities.",
            record_count=0,
            last_sync_status="never",
        )
        db.add(cghs_source)
        db.flush()

    # 3. Seed Schemes
    pmjay_scheme = db.query(Scheme).filter(Scheme.code == "PMJAY").first()
    if not pmjay_scheme:
        pmjay_scheme = Scheme(
            code="PMJAY",
            name_en="Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (PM-JAY)",
            name_hi="आयुष्मान भारत प्रधानमंत्री जन आरोग्य योजना (पीएम-जय)",
            scheme_type="government",
            official_portal_url="https://beneficiary.nha.gov.in/",
            effective_from="2022-04-01",
            rules={
                "max_annual_family_cap_paise": 50000000,  # ₹5,00,000
                "copay_percent": 0,
                "deductible_paise": 0,
                "covered_categories": ["package", "procedure", "treatment"],
                "excluded_items": ["comfort_items", "private_room_upgrade", "special_implants_above_cap"],
                "empanelment_required": True,
            },
            source_id=pmjay_source.id,
            is_active=True,
        )
        db.add(pmjay_scheme)

    cghs_scheme = db.query(Scheme).filter(Scheme.code == "CGHS").first()
    if not cghs_scheme:
        cghs_scheme = Scheme(
            code="CGHS",
            name_en="Central Government Health Scheme (CGHS Bhopal)",
            name_hi="केन्द्रीय सरकार स्वास्थ्य योजना (सीजीएचएस भोपाल)",
            scheme_type="government",
            official_portal_url="https://cghs.nic.in/",
            effective_from="2024-03-22",
            rules={
                "max_annual_family_cap_paise": 0,  # No annual cap for valid cardholders
                "copay_percent": 0,
                "deductible_paise": 0,
                "covered_categories": ["consultation", "test", "procedure", "package"],
                "excluded_items": ["non_admissible_consumables"],
                "empanelment_required": True,
            },
            source_id=cghs_source.id,
            is_active=True,
        )
        db.add(cghs_scheme)

    db.commit()

    # Update source status and counts
    pmjay_source.record_count = db.query(Scheme).filter(Scheme.source_id == pmjay_source.id).count()
    pmjay_source.last_sync_status = "success"
    pmjay_source.retrieval_time = utcnow()

    cghs_source.record_count = db.query(Scheme).filter(Scheme.source_id == cghs_source.id).count()
    cghs_source.last_sync_status = "success"
    cghs_source.retrieval_time = utcnow()
    db.commit()

    return {"status": "success", "schemes_synced": ["PMJAY", "CGHS"]}
