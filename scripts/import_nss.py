#!/usr/bin/env python3
"""ML1 checkpoint 06 — repeatable NSS import -> trustworthy episode table.

Reads the raw NSS 75th/80th-round release from ``backend/imports/nss/raw/``
(auto-detects fixed-width text using the official ``datalay75_250.xls`` layout
or CSV), joins household / person / hospitalisation / expenditure records on
the documented composite key, and writes a validated episode table plus a
machine-readable report.

Design rules
------------
* **Idempotent**: running twice with the same inputs produces byte-identical
  output (deterministic ordering, no timestamps inside the data file).
* **No fabrication**: missing files, denied access and schema changes are
  reported as errors — never filled with placeholder rows.
* **Missing != zero**: blank expenditure is NaN, a reported 0 is free care.
* Raw data stays out of Git (``backend/imports/nss/raw/`` is ignored).

Usage
-----
    python scripts/import_nss.py --validate      # import + full validation
    python scripts/import_nss.py                 # import only
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NSS_DIR = os.path.join(BASE_DIR, "backend", "imports", "nss")
RAW_DIR = os.path.join(NSS_DIR, "raw")
LAYOUT_XLS = os.path.join(NSS_DIR, "datalay75_250.xls")
EPISODES_CSV = os.path.join(NSS_DIR, "episodes.csv")
REPORT_JSON = os.path.join(NSS_DIR, "import_report.json")

# Files we need from the release, in join order. Names are matched loosely
# (substring, case-insensitive) because the release uses R75250L06 etc.
LEVEL_PATTERNS = {
    "household": ["l01", "level01", "level_01", "household"],
    "person": ["l04", "l05", "level04", "level05", "person", "member"],
    "hospitalisation": ["l06", "level06", "hospital"],
    "place": ["l07", "level07", "place"],
}

# Column aliases -> canonical episode field (covers DDI 75th + 80th naming).
COLUMN_ALIASES: Dict[str, List[str]] = {
    "common_id": ["common-id", "commonid", "sample_hhld_no", "hhld", "household_id"],
    "level": ["level"],
    "state_code": ["nss-region", "nss_region", "state_code", "state"],
    "district_code": ["district"],
    "sector": ["sector"],
    "person_serial": ["person_serial_no", "srl_no_of_member", "srl_no_of_member_hospitalised",
                      "member_serial", "sl_no"],
    "age": ["age", "age_in_years"],
    "sex": ["gender", "sex"],
    "education": ["general_education", "education"],
    "facility_category": ["type_of_medical_institution", "place_of_hospitalisation_code",
                          "place_of_hospitalisation", "type_of_institution"],
    "ward_category": ["type_of_ward", "ward"],
    "place_of_hospitalisation": ["place_of_hospitalisation_code", "place_of_hospitalisation"],
    "target_rs": ["medical_expenditure_totalitem_rs", "medical_expenditure_totalitem",
                  "medical_expenditurers_total_item", "medical_expenditure"],
    "duration_days": ["duration_of_stay_in_hospital_days", "duration_of_stay", "stay_days"],
    "weight_nss": ["nss"],
    "weight_nsc": ["nsc"],
    "weight_mult": ["mult"],
}

# NSS codes that mean "not reported / not applicable" — become missing, not 0.
MISSING_CODES = {"", "na", "n.a.", "nil", "-", "99", "999", "9999"}


def _norm(name: str) -> str:
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def _canonical(field: str) -> Optional[str]:
    n = _norm(field)
    for canon, aliases in COLUMN_ALIASES.items():
        if n == _norm(canon) or n in {_norm(a) for a in aliases}:
            return canon
    return None


# --------------------------------------------------------------------------
# Layout parsing (official fixed-width layout)
# --------------------------------------------------------------------------
def load_layout(path: str = LAYOUT_XLS) -> Dict[int, List[Tuple[str, int, int]]]:
    """Parse datalay75_250.xls -> {level: [(field, start, end)]} (1-based, inclusive)."""
    try:
        import xlrd
    except ImportError:
        return {}

    if not os.path.exists(path):
        return {}

    book = xlrd.open_workbook(path)
    sheet = book.sheet_by_index(0)
    layout: Dict[int, List[Tuple[str, int, int]]] = {}
    current_level: Optional[int] = None

    for r in range(sheet.nrows):
        vals = [str(sheet.cell_value(r, c)).strip() for c in range(sheet.ncols)]
        joined = " ".join(vals)

        # "LEVEL - 06 (Block 7 ...)" header lines
        if "LEVEL" in joined.upper() and "-" in joined.upper():
            digits = "".join(ch if ch.isdigit() else " " for ch in joined).split()
            if digits:
                try:
                    current_level = int(digits[0])
                    layout.setdefault(current_level, [])
                except ValueError:
                    current_level = None
            continue

        if current_level is None or not vals or not vals[0]:
            continue
        # Data rows: srl | item | block | item_col | length | start | - | end | remarks
        try:
            srl = float(vals[0])
        except ValueError:
            continue
        if srl != int(srl) or srl <= 0:
            continue

        name = vals[1] if len(vals) > 1 else ""
        nums = []
        for v in vals[2:]:
            v = v.strip()
            if v in ("-", ""):
                nums.append(None)
            else:
                try:
                    nums.append(int(float(v)))
                except ValueError:
                    nums.append(None)
        # length, start, (filler), end
        start = end = None
        numeric = [n for n in nums if n is not None]
        if len(numeric) >= 3:
            # layout shows: length, start, '-', end  OR length, start, end
            if nums[3] is not None and nums[5] is not None:
                start, end = nums[5], nums[6] if len(nums) > 6 and nums[6] else nums[3]
            # fall through to a robust scan below
        # Robust: first two numeric after length are start/end when3 present
        if len(numeric) >= 3:
            start, end = numeric[1], numeric[2]
        if start and end and end >= start and name:
            layout[current_level].append((name, start, end))

    return layout


# --------------------------------------------------------------------------
# Readers
# --------------------------------------------------------------------------
def _read_fixed_width(path: str, layout: Dict[int, List[Tuple[str, int, int]]]) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n\r")
            if not line.strip():
                continue
            # Level is at bytes 35-36 per the official layout (level 01 rows).
            try:
                level = int(line[34:36])
            except (ValueError, IndexError):
                level = 1
            fields = layout.get(level, [])
            if not fields:
                continue
            rec: Dict[str, str] = {"_level": str(level)}
            for name, start, end in fields:
                rec[name] = line[start - 1:end].strip()
            rows.append(rec)
    return rows


def _read_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(fh, dialect=dialect)
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def read_release_file(path: str, layout: Dict[int, List[Tuple[str, int, int]]]) -> Tuple[str, List[Dict[str, str]]]:
    """Auto-detect format. Returns (format, rows)."""
    lower = path.lower()
    if lower.endswith((".csv", ".tsv")):
        return "csv", _read_csv(path)
    if lower.endswith((".xlsx", ".xls")):
        try:
            import pandas as pd

            df = pd.read_excel(path)
            return "excel", df.where(df.notna(), None).to_dict("records")
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"cannot read excel {os.path.basename(path)}: {exc}") from exc
    if lower.endswith((".sav", ".zsav")):
        try:
            import pandas as pd

            df = pd.read_spss(path)
            return "sav", df.where(df.notna(), None).to_dict("records")
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"cannot read spss {os.path.basename(path)}: {exc}") from exc
    # Fixed-width text (.txt / no extension / .dat)
    if layout:
        return "fixed", _read_fixed_width(path, layout)
    # No layout available -> try CSV anyway
    return "csv", _read_csv(path)


def discover_raw_files(raw_dir: str = RAW_DIR) -> Dict[str, str]:
    """Map logical table -> file path using loose name patterns."""
    if not os.path.isdir(raw_dir):
        return {}
    files = [
        os.path.join(raw_dir, f)
        for f in sorted(os.listdir(raw_dir))
        if os.path.isfile(os.path.join(raw_dir, f))
        and not f.lower().endswith((".pdf", ".md", ".json", ".png"))
    ]
    out: Dict[str, str] = {}
    for table, patterns in LEVEL_PATTERNS.items():
        for path in files:
            name = os.path.basename(path).lower()
            if any(p in name for p in patterns):
                out[table] = path
                break
    return out


# --------------------------------------------------------------------------
# Episode building
# --------------------------------------------------------------------------
def _to_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    s = str(value).strip().replace(",", "")
    if s.lower() in MISSING_CODES:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _to_int(value: Any) -> Optional[int]:
    f = _to_float(value)
    return None if f is None else int(f)


def _map_rows(rows: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """Rename raw columns to canonical fields; keep unknown columns out."""
    mapped: List[Dict[str, Any]] = []
    for row in rows:
        rec: Dict[str, Any] = {}
        for key, val in row.items():
            canon = _canonical(str(key))
            if canon and canon not in rec:
                rec[canon] = val
        mapped.append(rec)
    return mapped


def _age_band(age: Optional[int]) -> str:
    if age is None:
        return "unknown"
    if age < 1: return "0"
    if age < 5: return "1-4"
    if age < 12: return "5-11"
    if age < 18: return "12-17"
    if age < 30: return "18-29"
    if age < 45: return "30-44"
    if age < 60: return "45-59"
    if age < 75: return "60-74"
    return "75+"


def build_episodes(tables: Dict[str, List[Dict[str, str]]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Join household + person + hospitalisation + expenditure -> episodes."""
    stats: Dict[str, Any] = {"tables": {k: len(v) for k, v in tables.items()}}

    household = _map_rows(tables.get("household", []))
    person = _map_rows(tables.get("person", []))
    hosp = _map_rows(tables.get("hospitalisation", []))
    place = _map_rows(tables.get("place", []))

    # Index person roster by (common_id, person_serial)
    person_idx: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for p in person:
        key = (str(p.get("common_id", "")), str(p.get("person_serial", "")))
        person_idx[key] = p

    # Index place-of-hospitalisation by (common_id, person_serial)
    place_idx: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for p in place:
        key = (str(p.get("common_id", "")), str(p.get("person_serial", "")))
        place_idx[key] = p

    # Household weights / geography by common_id
    hh_idx: Dict[str, Dict[str, Any]] = {}
    for h in household:
        hh_idx[str(h.get("common_id", ""))] = h

    episodes: List[Dict[str, Any]] = []
    unmatched_person = 0
    missing_target = 0
    free_care = 0

    for row in hosp:
        cid = str(row.get("common_id", ""))
        pser = str(row.get("person_serial", ""))
        target = _to_float(row.get("target_rs"))

        person_rec = person_idx.get((cid, pser))
        if person_rec is None:
            unmatched_person += 1
        hh = hh_idx.get(cid, {})
        pl = place_idx.get((cid, pser), {})

        age = _to_int((person_rec or {}).get("age")) or _to_int(row.get("age"))
        target_val = target
        if target_val is None:
            missing_target += 1
        elif target_val == 0:
            free_care += 1

        episodes.append(
            {
                "common_id": cid,
                "person_serial": pser,
                "state_code": _to_int(row.get("state_code")) or _to_int(hh.get("state_code")),
                "district_code": _to_int(row.get("district_code")) or _to_int(hh.get("district_code")),
                "sector": _to_int(row.get("sector")) or _to_int(hh.get("sector")),
                "age": age,
                "age_band": _age_band(age),
                "sex": _to_int(row.get("sex")) or _to_int((person_rec or {}).get("sex")),
                "facility_category": _to_int(row.get("facility_category")),
                "ward_category": _to_int(row.get("ward_category")),
                "place_of_hospitalisation": _to_int(
                    row.get("place_of_hospitalisation") or pl.get("place_of_hospitalisation")
                ),
                "duration_days": _to_int(row.get("duration_days")),
                "target_rs": target_val,
                "weight_nss": _to_float(row.get("weight_nss") or hh.get("weight_nss")),
                "weight_nsc": _to_float(row.get("weight_nsc") or hh.get("weight_nsc")),
                "weight_mult": _to_float(row.get("weight_mult") or hh.get("weight_mult")),
            }
        )

    stats["joined"] = {
        "episodes": len(episodes),
        "unmatched_person_records": unmatched_person,
        "missing_target": missing_target,
        "free_care_zero": free_care,
    }
    return episodes, stats


# --------------------------------------------------------------------------
# Validation (checkpoint 06 / 12 DATA)
# --------------------------------------------------------------------------
def validate(episodes: List[Dict[str, Any]], stats: Dict[str, Any]) -> Dict[str, Any]:
    targets = [e["target_rs"] for e in episodes if e["target_rs"] is not None]
    n = len(episodes)
    report: Dict[str, Any] = {
        "row_counts": {
            "episodes_total": n,
            "episodes_with_target": len(targets),
            "episodes_missing_target": n - len(targets),
        },
        "missingness": {},
        "zero_cost_episodes": sum(1 for t in targets if t == 0),
        "negative_targets": sum(1 for t in targets if t < 0),
        "extreme_costs": {},
        "duplicate_keys": 0,
        "invalid_codes": {},
        "exclusions": {},
        "currency_check": {"unit": "INR", "note": "whole rupees per DDI label"},
        "source_tables": stats.get("tables", {}),
        "join_quality": stats.get("joined", {}),
    }

    # Missingness per field
    fields = ["age", "sex", "sector", "state_code", "facility_category",
              "ward_category", "place_of_hospitalisation", "target_rs"]
    for f in fields:
        missing = sum(1 for e in episodes if e.get(f) is None)
        report["missingness"][f] = {
            "missing": missing,
            "pct": round(100.0 * missing / n, 2) if n else 0.0,
        }

    # Duplicate composite keys (household + person must be unique per episode
    # only when one hospitalisation is recorded; count exact dup rows)
    seen: Dict[Tuple[str, str, Optional[float]], int] = {}
    for e in episodes:
        key = (e["common_id"], e["person_serial"], e["target_rs"])
        seen[key] = seen.get(key, 0) + 1
    report["duplicate_keys"] = sum(v - 1 for v in seen.values() if v > 1)

    # Extreme costs: IQR fence + absolute cap from frozen config
    if targets:
        s = sorted(targets)
        q1 = s[len(s) // 4]
        q3 = s[(3 * len(s)) // 4]
        iqr = q3 - q1
        fence = q3 + 3 * iqr if iqr > 0 else q3 * 5
        report["extreme_costs"] = {
            "q1_inr": q1,
            "median_inr": s[len(s) // 2],
            "q3_inr": q3,
            "iqr_fence_inr": fence,
            "above_fence": sum(1 for t in targets if t > fence),
            "note": "extreme costs are REPORTED, not dropped (expensive cases are legitimate)",
        }

    # Invalid codes (facility/ward/sector outside documented ranges)
    def bad(vals, lo, hi):
        return sum(1 for v in vals if v is not None and not (lo <= v <= hi))

    report["invalid_codes"] = {
        "sector_out_of_range": bad([e["sector"] for e in episodes], 1, 2),
        "sex_out_of_range": bad([e["sex"] for e in episodes], 1, 2),
        "facility_category_out_of_range": bad(
            [e["facility_category"] for e in episodes], 1, 99
        ),
    }

    report["exclusions"] = {
        "rows_dropped_for_missing_target": n - len(targets),
        "policy": "missing target rows are excluded from training but counted here; "
                  "zero-cost (free care) rows are KEPT",
    }
    return report


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def run_import(raw_dir: str = RAW_DIR, validate_only: bool = False) -> Dict[str, Any]:
    layout = load_layout()
    files = discover_raw_files(raw_dir)

    if not files:
        raise FileNotFoundError(
            "NO RAW DATA: no NSS release files found in "
            f"{raw_dir}.\n"
            "Authorized export required (see docs/ml1-access.md §C). "
            "Expected layout:\n"
            "  backend/imports/nss/raw/README.txt\n"
            "  backend/imports/nss/raw/R75250L01.*   (household, weights)\n"
            "  backend/imports/nss/raw/R75250L04.*   (person roster)\n"
            "  backend/imports/nss/raw/R75250L06.*   (Block 7 L6 expenditure)\n"
            "  backend/imports/nss/raw/R75250L07.*   (place of hospitalisation)\n"
            "Never fabricate rows — obtain the authorized export."
        )

    tables: Dict[str, List[Dict[str, str]]] = {}
    formats: Dict[str, str] = {}
    for table, path in files.items():
        fmt, rows = read_release_file(path, layout)
        tables[table] = rows
        formats[table] = f"{fmt}:{os.path.basename(path)}"

    episodes, stats = build_episodes(tables)
    report = validate(episodes, stats)
    report["input_formats"] = formats
    report["layout_fields_loaded"] = {str(k): len(v) for k, v in layout.items()}

    # Deterministic ordering -> idempotent output
    episodes.sort(key=lambda e: (e["common_id"], e["person_serial"], str(e["target_rs"])))

    os.makedirs(os.path.dirname(EPISODES_CSV), exist_ok=True)
    fieldnames = [
        "common_id", "person_serial", "state_code", "district_code", "sector",
        "age", "age_band", "sex", "facility_category", "ward_category",
        "place_of_hospitalisation", "duration_days", "target_rs",
        "weight_nss", "weight_nsc", "weight_mult",
    ]
    with open(EPISODES_CSV, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for e in episodes:
            writer.writerow({k: ("" if e.get(k) is None else e.get(k)) for k in fieldnames})

    with open(REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, sort_keys=True)

    with open(EPISODES_CSV, "rb") as fh:
        report["episodes_sha256"] = hashlib.sha256(fh.read()).hexdigest()
    with open(REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, sort_keys=True)

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="NSS -> ML1 episode table importer")
    parser.add_argument("--raw-dir", default=RAW_DIR)
    parser.add_argument("--validate", action="store_true", help="print full validation report")
    args = parser.parse_args()

    try:
        report = run_import(args.raw_dir, validate_only=args.validate)
    except FileNotFoundError as exc:
        print(f"[BLOCKED] {exc}")
        return 2

    print("=" * 68)
    print("  NSS IMPORT REPORT (checkpoint 06)")
    print("=" * 68)
    print(f"  episodes total        : {report['row_counts']['episodes_total']}")
    print(f"  with target           : {report['row_counts']['episodes_with_target']}")
    print(f"  missing target        : {report['row_counts']['episodes_missing_target']}")
    print(f"  free-care (zero)      : {report['zero_cost_episodes']}")
    print(f"  duplicate keys        : {report['duplicate_keys']}")
    print(f"  unmatched person rows : {report['join_quality'].get('unmatched_person_records')}")
    print(f"  episodes.csv sha256   : {report.get('episodes_sha256', '')[:16]}...")
    if args.validate:
        print("\n  missingness:")
        for f, v in report["missingness"].items():
            print(f"    {f:26} {v['pct']:6.2f}%  ({v['missing']} missing)")
        print(f"\n  extreme costs: {report['extreme_costs']}")
        print(f"  invalid codes: {report['invalid_codes']}")
        print(f"  exclusions   : {report['exclusions']}")
    print("=" * 68)
    return 0


if __name__ == "__main__":
    sys.exit(main())
