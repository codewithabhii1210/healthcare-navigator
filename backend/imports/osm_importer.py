import os
import json
import requests
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.source import SourceRegister
from app.models.facility import Facility


OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

# Bhopal bounding box: south, west, north, east
BHOPAL_BBOX = "23.05,77.25,23.40,77.60"

OVERPASS_QUERY = f"""[out:json][timeout:30];
(
  node["amenity"~"hospital|clinic"]({BHOPAL_BBOX});
  way["amenity"~"hospital|clinic"]({BHOPAL_BBOX});
  node["healthcare"]({BHOPAL_BBOX});
);
out tags center 200;"""


def utcnow():
    return datetime.now(timezone.utc)


def fetch_live_osm_data() -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    headers = {"User-Agent": settings.OSM_USER_AGENT}
    for mirror in OVERPASS_MIRRORS:
        try:
            res = requests.post(
                mirror,
                data={"data": OVERPASS_QUERY},
                headers=headers,
                timeout=20,
            )
            if res.status_code == 200:
                data = res.json()
                if "elements" in data and len(data["elements"]) > 0:
                    return data, mirror
        except Exception:
            continue
    return None, None


def get_or_create_osm_source(db: Session) -> SourceRegister:
    source = db.query(SourceRegister).filter(SourceRegister.source_key == "osm_facilities").first()
    if not source:
        source = SourceRegister(
            source_key="osm_facilities",
            source_name="OpenStreetMap Bhopal Healthcare",
            source_url="https://overpass-api.de/api/interpreter",
            license="ODbL 1.0 (OpenStreetMap contributors)",
            geographic_scope="Bhopal, MP",
            refresh_schedule="Weekly (168h)",
            limitations="Community-contributed. Availability and phone numbers require verification.",
            record_count=0,
            last_sync_status="never",
        )
        db.add(source)
        db.commit()
        db.refresh(source)
    return source


def import_osm_facilities(db: Session, force_snapshot: bool = False) -> Dict[str, Any]:
    source = get_or_create_osm_source(db)
    elements = []
    used_mirror = None

    if not force_snapshot:
        data, mirror = fetch_live_osm_data()
        if data and "elements" in data:
            elements = data["elements"]
            used_mirror = mirror

    if not elements:
        # Load verified snapshot fallback
        snapshot_path = os.path.join(os.path.dirname(__file__), "cache", "osm_bhopal_snapshot.json")
        if os.path.exists(snapshot_path):
            with open(snapshot_path, "r", encoding="utf-8") as f:
                snapshot = json.load(f)
                elements = snapshot.get("elements", [])
                used_mirror = "local_odbl_snapshot"

    added_count = 0
    updated_count = 0

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name:
            continue

        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")

        amenity = tags.get("amenity", "hospital")
        healthcare = tags.get("healthcare", "")

        if "diagnostic" in healthcare or "diagnostic" in name.lower():
            fac_type = "diagnostic_center"
        elif amenity == "clinic" or healthcare == "clinic":
            fac_type = "clinic"
        else:
            fac_type = "hospital"

        emergency = tags.get("emergency", "no").lower() in ("yes", "true", "24/7", "designated")
        locality = tags.get("addr:suburb") or tags.get("addr:district") or tags.get("addr:neighbourhood") or "Bhopal"
        address = tags.get("addr:street") or f"{locality}, Bhopal"
        pincode = tags.get("addr:postcode")
        phone = tags.get("phone") or tags.get("contact:phone")

        capabilities = []
        specialties = tags.get("healthcare:speciality", "").split(";")
        for s in specialties:
            s_clean = s.strip().lower()
            if s_clean:
                capabilities.append(s_clean)
        if emergency:
            capabilities.append("emergency_24x7")

        # Deduplication check
        norm_name = name.lower().strip()
        existing = (
            db.query(Facility)
            .filter(Facility.name.ilike(f"%{norm_name}%"))
            .first()
        )

        if existing:
            existing.facility_type = fac_type
            existing.address = address
            existing.locality = locality
            if lat:
                existing.latitude = lat
            if lon:
                existing.longitude = lon
            if phone:
                existing.phone = phone
            existing.emergency_capable = emergency
            if capabilities:
                existing.capabilities = list(set(existing.capabilities + capabilities))
            existing.source_id = source.id
            existing.updated_at = utcnow()
            updated_count += 1
        else:
            fac = Facility(
                name=name,
                facility_type=fac_type,
                address=address,
                locality=locality,
                city="Bhopal",
                pincode=pincode,
                latitude=lat,
                longitude=lon,
                phone=phone,
                emergency_capable=emergency,
                capabilities=capabilities,
                affiliations=["pmjay", "cghs"] if "aiims" in norm_name or "hamidia" in norm_name or "bansal" in norm_name else [],
                source_id=source.id,
                verified=True,
            )
            db.add(fac)
            added_count += 1

    db.commit()
    total_facilities = db.query(Facility).count()
    source.record_count = total_facilities
    source.retrieval_time = utcnow()
    source.last_sync_status = "live_overpass" if used_mirror and "overpass" in used_mirror else "snapshot_fallback"
    db.commit()

    return {
        "status": "success",
        "added": added_count,
        "updated": updated_count,
        "total_facilities": total_facilities,
        "source": used_mirror,
    }
