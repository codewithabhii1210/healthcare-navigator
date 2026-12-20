# Public Data Source Register

This register documents every public, licensed, or authorized data source used by **SwasthyaSahayak** (Healthcare Navigator & Medical Cost Optimizer), in compliance with terms of use, licensing, and provenance tracking.

---

## Source Summary Table

| Source Key | Source Name & URL | License | Geographic Scope | Effective Dates | Refresh Schedule | Limitations & Handling |
|---|---|---|---|---|---|---|
| `osm_facilities` | **OpenStreetMap**<br>[overpass-api.de](https://overpass-api.de) / [openstreetmap.org](https://www.openstreetmap.org) | Open Database License (ODbL) 1.0 | Bhopal Metropolitan Region, MP (bbox: 23.05, 77.25, 23.40, 77.60) | Current (continuous updates) | Weekly (168h) | Community-mapped data; contact phone numbers and specialty coverage may be incomplete. Mirror pool + snapshot fallback used when upstream Overpass returns HTTP 502/rate-limit. Facility presence does not guarantee current doctor availability. |
| `nhp_facilities` | **Hospital Directory — National Health Portal**<br>[data.gov.in](https://data.gov.in/catalog/hospital-directory-national-health-portal) | National Data Sharing and Accessibility Policy (NDSAP) | National / Madhya Pradesh (Bhopal) | 2022–2026 | Monthly | Directory of government and public hospitals. Used for facility verification and administrative system verification. |
| `nha_pmjay` | **Ayushman Bharat PM-JAY Health Benefit Packages**<br>[nha.gov.in/PackagesAndRates](https://nha.gov.in/PackagesAndRates) | Official Government Publication / NHA | National & MP (State Health Agency empanelment) | HBP 2.2 / 2022–2026 | Quarterly | **STRICT DISTINCTION: Scheme reimbursement package rates are NEVER presented as hospital cash prices.** Used exclusively for M6 scheme screening and out-of-pocket benefit calculations. |
| `cghs_bhopal` | **CGHS Bhopal Empanelled Hospitals & Tariffs**<br>[cghs.nic.in](https://cghs.nic.in) / [nitttrbpl.ac.in](https://www.nitttrbpl.ac.in/files/CGHS22032024.pdf) | Official Government Publication / MoHFW | Bhopal, Madhya Pradesh | 2024–2026 | Quarterly | Empanelment and NABH/non-NABH ceiling tariff rates for central government employees and pensioners. Labeled explicitly as scheme reference rates. |
| `public_tariffs` | **Public Provider Published Tariffs**<br>AIIMS Bhopal, BMHRC, Chirayu, Bansal Hospital public tariffs | Provider Publicly Disclosed Tariffs | Bhopal, MP | 2025–2026 | Bi-monthly | Published clinical tariffs and package rates. Every estimate displays lower, typical, upper amounts with inclusion/exclusion itemization and an evidence-quality indicator. |
| `emergency_gov` | **National Emergency Number (112) & National Ambulance (108)**<br>[112.gov.in](https://112.gov.in) & [nhm.mp.gov.in](https://nhm.mp.gov.in) | Official Government Emergency Services | India-wide & Madhya Pradesh | Ongoing | Annual | **112** (All-in-one Emergency Support System under MHA) and **108** (Toll-free 24x7 Ambulance Service operated under National Health Mission MP). Both verified and cited. Unverified numbers are excluded. |

---

## Detailed Provenance & Attribution Rules

### 1. OpenStreetMap (ODbL)
- **Attribution:** Maps and facility listings derived from OpenStreetMap display `© OpenStreetMap contributors` with a link to `https://www.openstreetmap.org/copyright`.
- **Deduplication:** Facilities are matched on normalized lowercase name tokens and coordinate distance (< 50 meters).
- **Staleness:** Records not re-observed for > 90 days are flagged as `unverified_stale` in the admin review queue.

### 2. Ayushman Bharat PM-JAY & CGHS Schemes
- **Integrity Rule:** `PriceRecord.price_type` must equal `scheme_reimbursement`. Under no circumstances can a scheme reimbursement rate be inserted with `price_type = 'cash_indicative'` or `price_type = 'package'`.
- **Display Rule:** In search and estimates, gross hospital estimates are shown first. Potential scheme coverage is calculated in a distinct scenario breakdown and clamped at $\ge 0$.

### 3. Verification States
Every facility, doctor, price, and scheme displayed in the interface explicitly surfaces its verification status:
- `live`: Fetched and confirmed in current session.
- `last_synced`: Loaded from last successful snapshot with visible timestamp.
- `user_supplied`: Entered or corrected by user, requiring confirmation.
- `estimated`: Derived from statistical regression or quantile baseline.
- `unavailable`: Data not publicly available or unverified (never fabricated).
