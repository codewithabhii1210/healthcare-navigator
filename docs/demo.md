# Three-Minute Demo Walkthrough Script

**Project:** SwasthyaSahayak (Healthcare Navigator & Medical Cost Optimizer)  
**Target User:** Patient or family caregiver in a Tier 2/3 Indian city (e.g., Bhopal, MP)  
**Headline Question Answered:** *"Where can I get this service, what could I actually pay, and what should I do next?"*

---

## Demo Schedule & Timeline (Total: 3 Minutes)

### Minute 0:00 – 0:30 · Problem & The Single Connected Journey
1. **Open Application** at `http://localhost:5173`.
2. **Visual Ease:** Point to the slim white header, one-tap language switch (`हिंदी` / `English`), and the prominent **Emergency 112 / 108** action.
3. **Guest Access:** Click **"Continue as Guest (No login required)"** — explain that first-time users in Tier 2/3 cities can immediately explore transparent prices without mandatory account creation or tutorial walls.
4. **The 3 Entry Points:** Show the 3 distinct paths on the Home dashboard:
   - *1. Describe my symptoms*
   - *2. Upload report or prescription*
   - *3. I know the service*

---

### Minute 0:30 – 1:15 · Symptom Assistant & Bilingual Voice Input
1. Tap **"1. Describe my symptoms"** (opens `AssistantChat`).
2. **Bilingual Speech Input:**
   - Tap the accessible microphone icon on the input bar.
   - Speak in Hindi: *"मेरे घुटने में बहुत तेज दर्द है और चलने में परेशानी हो रही है"* (or type the query).
   - Show the editable transcript preview and tap **Apply**.
3. **Local AI Intent Classifier:**
   - The offline classifier analyzes the complaint and maps it to **Orthopedics & Joint Replacement (`ORTHO-TKR`)**.
   - Emphasize the clinical notice: *"Informational navigation guidance only; does not replace a clinical consultation."*
4. Click the action button: **"Find Orthopedics Facilities in Bhopal"** $\to$ transitions immediately to Discovery.

---

### Minute 1:15 – 2:00 · Transparent Cost Comparison & Scheme Screening
1. In **Discovery**, highlight the verified Bhopal hospital tariff cards (Chirayu Health City, Bansal Hospital, AIIMS Bhopal, Narmada Trauma Centre).
2. **The ₹30,000 Budget Fixture:**
   - Notice the Chirayu Health City card:
     - **Gross Typical Cost:** ₹27,000 (Base package ₹24,000 + Medicines ₹2,000 + Follow-up ₹1,000).
   - Under **Scheme Screening**, change dropdown from *Direct Cash* to **Ayushman Bharat (PM-JAY)**:
     - The estimate recalculates dynamically to show:
       - Gross Estimate: ₹27,000
       - Scheme Coverage: -₹5,000
       - **Estimated Out-of-Pocket:** ₹22,000 (clamped at $\ge 0$).
3. **Room Category Sensitivity:** Switch from *General Ward* to *Semi-Private*:
   - Watch the price range adjust transparently to ₹32,000 – ₹42,000 with clear explanation of room surcharge exclusions.
4. Click **"Select & Save Plan"** on Chirayu Health City.

---

### Minute 2:00 – 2:35 · Personalized Care Plan & DB Persistence
1. The app assigns a shared **Case ID** (e.g. `CASE-BHOPAL-TKR`) and opens **My Plan**.
2. **Financial Overview:**
   - Shows Target Budget (₹30,000), Gross Estimate (₹27,000), Scheme Benefit (-₹5,000), and Out-of-Pocket (₹22,000).
3. **Step-by-Step Confirmed Journey:**
   - Step 1: Pre-procedure specialist consultation (₹800)
   - Step 2: Routine diagnostic workup (₹1,500)
   - Step 3: Hospital admission & TKR procedure (₹24,700)
   - Step 4: Post-discharge physiotherapy & rehabilitation review (₹1,000)
4. **Database Reload Test:**
   - Click the **"Reload from DB"** button (or refresh the browser).
   - Point out that the plan reloads from PostgreSQL/SQLite without losing any confirmed data or requiring retyping.

---

### Minute 2:35 – 3:00 · Medical Bill Audit & Administration
1. **Simulate Hospital Discharge Bill:**
   - Demonstrate the Bill Audit engine with a sample ₹29,000 hospital bill.
   - Show how the audit detects:
     - **Package Inclusion Double-Charge:** *"Routine diagnostics was already included in the all-inclusive package tariff."*
     - **Polite Billing Desk Question:** *"Since our accepted estimate includes diagnostics, should this be charged as an extra line?"*
     - **Gross vs Gross Rule:** Compares the ₹29,000 actual gross bill against the ₹27,000 gross estimate (₹2,000 difference), strictly avoiding comparing gross actuals to net estimates.
2. **Data Reliability & Governance:**
   - Switch to the **Admin Portal** $\to$ point to the **Automated Reliability Scanner** detecting implausible prices and contradictory claims.
   - Mention the measured ML evaluation: Model MAE ₹54,899.36 vs baseline ₹55,932.00 on held-out Bhopal cases.
3. **Conclusion:** Close on the single connected answer: *"Where can I get this service, what could I actually pay, and what should I do next?"*
