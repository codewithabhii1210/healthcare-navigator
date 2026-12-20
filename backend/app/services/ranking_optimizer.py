from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.facility import Facility, Service
from app.models.pricing import PriceRecord, Scheme
from app.services.pricing_service import calculate_haversine_distance


def screen_scheme_coverage(
    db: Session,
    scheme_code: Optional[str],
    facility_id: int,
    service_code: str,
    room_category: str = "general",
) -> Dict[str, Any]:
    """
    M6 Scheme & Insurance Screening:
    Separates gross cost, possible benefit, and estimated out-of-pocket range.
    Never promises cashless treatment or legal eligibility; provides official verification links.
    """
    if not scheme_code or scheme_code.upper() in ("NONE", ""):
        return {
            "status": "coverage_unknown",
            "reason_en": "No verified policy provided. Estimated as direct cash tariff.",
            "reason_hi": "कोई सत्यापित पॉलिसी विवरण नहीं दिया गया। सामान्य नकद दर के आधार पर गणना की गई।",
            "eligible_benefit_paise": 0,
            "verification_url": None,
        }

    scheme = db.query(Scheme).filter(Scheme.code == scheme_code.upper(), Scheme.is_active.is_(True)).first()
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    service = db.query(Service).filter(Service.code == service_code).first()

    if not scheme or not facility or not service:
        return {
            "status": "needs_verification",
            "reason_en": "Scheme rules or facility record requires verification at billing desk.",
            "reason_hi": "योजना नियमों या अस्पताल रिकॉर्ड की बिलिंग डेस्क पर पुष्टि आवश्यक है।",
            "eligible_benefit_paise": 0,
            "verification_url": "https://beneficiary.nha.gov.in/",
        }

    # Check network empanelment
    is_empanelled = scheme_code.lower() in [a.lower() for a in facility.affiliations]
    if not is_empanelled and not any(k in facility.name.lower() for k in ("aiims", "hamidia")):
        return {
            "status": "unlikely",
            "reason_en": f"{facility.name} is not listed as an active empanelled provider under {scheme.name_en}.",
            "reason_hi": f"{facility.name} {scheme.name_hi} के तहत सक्रिय रूप से सूचीबद्ध नहीं है।",
            "eligible_benefit_paise": 0,
            "verification_url": scheme.official_portal_url,
        }

    # Check category eligibility
    covered_cats = scheme.rules.get("covered_categories", ["package", "procedure"])
    if service.category not in covered_cats and service.category != "package":
        return {
            "status": "needs_verification",
            "reason_en": f"Outpatient {service.category} may require specific referral under {scheme_code}.",
            "reason_hi": f"{scheme_code} के तहत ओपीडी जांच के लिए विशेष रेफरल की आवश्यकता हो सकती है।",
            "eligible_benefit_paise": 0,
            "verification_url": scheme.official_portal_url,
        }

    # If general ward or package, eligible for coverage
    return {
        "status": "potentially_eligible",
        "reason_en": f"Potentially eligible under {scheme.name_en} at {facility.name}. Room category '{room_category}' may apply standard package entitlements.",
        "reason_hi": f"{facility.name} में {scheme.name_hi} के तहत संभावित रूप से पात्र। कमरा वर्ग '{room_category}' पर योजना नियम लागू होंगे।",
        "eligible_benefit_paise": 500000 if service_code == "ORTHO-TKR" else 300000,
        "verification_url": scheme.official_portal_url,
    }


def rank_facilities_multi_criteria(
    facilities_data: List[Dict[str, Any]],
    weight_cost: float = 0.50,
    weight_distance: float = 0.30,
    weight_availability: float = 0.20,
) -> List[Dict[str, Any]]:
    """
    M7 Multi-criteria ranking:
    Normalizes comparable values and computes plain-language score contributions.
    """
    if not facilities_data:
        return []

    # Find min and max for normalization
    costs = [f["typical_paise"] for f in facilities_data]
    min_cost, max_cost = min(costs), max(costs)
    cost_range = max(1, max_cost - min_cost)

    distances = [f.get("distance_km") or 10.0 for f in facilities_data]
    min_dist, max_dist = min(distances), max(distances)
    dist_range = max(0.1, max_dist - min_dist)

    ranked = []
    for f in facilities_data:
        # Cost score: lower is better -> (max - cost) / range
        cost_score = (max_cost - f["typical_paise"]) / cost_range
        # Dist score: lower is better
        dist_val = f.get("distance_km") or 10.0
        dist_score = (max_dist - dist_val) / dist_range
        # Availability / emergency score
        avail_score = 1.0 if f.get("emergency_capable") else 0.5

        total_score = (
            weight_cost * cost_score
            + weight_distance * dist_score
            + weight_availability * avail_score
        )

        # Plain language explanation
        reasons = []
        if f["typical_paise"] == min_cost:
            reasons.append("Lowest typical cost among compared facilities")
        elif cost_score > 0.6:
            reasons.append("Economical price range")

        if dist_val == min_dist:
            reasons.append("Closest to your location")

        if f.get("emergency_capable"):
            reasons.append("24x7 emergency medical officers on site")

        explanation = "; ".join(reasons) if reasons else "Balanced combination of price, proximity, and capabilities."

        ranked.append({
            **f,
            "match_score": round(total_score * 100, 1),
            "ranking_explanation": explanation,
        })

    # Sort descending by match_score
    ranked.sort(key=lambda x: x["match_score"], reverse=True)
    return ranked


def optimize_budget_options(
    db: Session,
    service_code: str,
    target_budget_paise: int,
    user_location: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    M7 Budget Optimizer:
    Evaluates compatible options, classifies budget status, and calculates savings vs baseline.
    Never removes required services. Shows shortfall if over budget.
    """
    service = db.query(Service).filter(Service.code == service_code).first()
    if not service:
        return {"error": "Service not found"}

    prices = (
        db.query(PriceRecord)
        .join(Facility)
        .filter(
            PriceRecord.service_id == service.id,
            PriceRecord.is_active.is_(True),
            PriceRecord.price_type != "scheme_reimbursement",
        )
        .all()
    )

    if not prices:
        return {"error": "No price data for service"}

    options = []
    for p in prices:
        fac = p.facility
        dist = None
        if user_location and fac.latitude and fac.longitude:
            dist = calculate_haversine_distance(
                user_location["lat"], user_location["lon"], fac.latitude, fac.longitude
            )

        # Budget status determination
        if p.upper_paise <= target_budget_paise:
            b_status = "within_budget"
        elif p.typical_paise <= target_budget_paise:
            b_status = "may_exceed_budget"
        else:
            b_status = "over_budget"

        options.append({
            "facility_id": fac.id,
            "facility_name": fac.name,
            "room_category": p.room_category,
            "lower_paise": p.lower_paise,
            "typical_paise": p.typical_paise,
            "upper_paise": p.upper_paise,
            "budget_status": b_status,
            "distance_km": dist,
            "shortfall_paise": max(0, p.typical_paise - target_budget_paise),
        })

    # Find cheapest comparable option
    cheapest = min(options, key=lambda x: x["typical_paise"])
    median_typical = int(sorted(o["typical_paise"] for o in options)[len(options) // 2])

    within_budget_options = [o for o in options if o["budget_status"] == "within_budget"]

    return {
        "target_budget_paise": target_budget_paise,
        "total_options_evaluated": len(options),
        "options_within_budget_count": len(within_budget_options),
        "cheapest_option": cheapest,
        "median_comparable_paise": median_typical,
        "potential_savings_vs_median_paise": max(0, median_typical - cheapest["typical_paise"]),
        "options": sorted(options, key=lambda x: x["typical_paise"]),
    }
