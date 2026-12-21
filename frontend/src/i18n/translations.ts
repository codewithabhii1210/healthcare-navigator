export type Language = 'en' | 'hi';

const en = {
  brand_name: 'SwasthyaSahayak',
  brand_subtitle: 'Healthcare Navigator & Cost Optimizer',
  emergency_call: 'Emergency 112 / 108',
  lang_toggle: 'हिंदी',

  // Auth
  hero_headline: 'Accessible & Transparent Healthcare for Every Family',
  hero_subheadline:
    'Know where to get care, what you will actually pay, and what to do next in Tier 2 and Tier 3 cities.',
  badge_verified: 'Real Verified Public Tariffs',
  badge_bilingual: 'Bilingual Speech-to-Text',
  badge_privacy: '100% Private & Locally Processed',

  portal_access: 'Portal Access',
  tab_signin: 'Sign In',
  tab_register: 'New Registration',

  role_patient: 'Patient Portal',
  role_admin: 'Admin Portal',

  label_email: 'Email or Mobile Number',
  placeholder_email: 'e.g. 9876543210 or name@example.com',
  label_password: 'Password',
  placeholder_password: 'Enter your password',
  label_display_name: 'Full Name',
  placeholder_name: 'e.g. Ramesh Kumar',
  label_city: 'City / District',
  label_terms:
    'I agree to the Terms of Service and data privacy notice for healthcare assistance.',

  btn_signin: 'Sign In to Portal',
  btn_register: 'Create Account & Continue',
  btn_guest_search: 'Continue as Guest (No login required)',
  guest_hint:
    "Looking for emergency care or quick price estimates? You don't need an account.",
  demo_accounts: 'Quick Demo Logins:',
  demo_patient_btn: 'Patient Demo',
  demo_admin_btn: 'Admin Demo',

  need_help: 'Need help navigating?',
  help_text:
    'Call local helpline 104 or consult your primary healthcare center directly.',

  // Footer
  footer_text:
    'SwasthyaSahayak is an independent public healthcare navigation tool. Transparent pricing estimates are indicative and based on published tariffs and official scheme rates.',
  footer_privacy: 'Privacy & Consent',
  footer_sources: 'Public Data Sources',

  // Header
  tier_badge: 'Tier 2/3',
  admin_badge: 'Admin',
  logout: 'Log out',

  // Navigation
  nav_home: 'Home',
  nav_assistant: 'Assistant',
  nav_find_care: 'Find Care',
  nav_cost_ref: 'Cost Estimate',
  nav_facilities: 'Facilities',
  nav_my_plan: 'My Plan',
  nav_admin: 'Admin',

  // Patient home
  guest_badge: 'Guest Access',
  patient_badge: 'Patient Dashboard',
  welcome_guest: 'Welcome to Healthcare Navigator',
  welcome_patient: 'Namaste, {name}',
  home_sub:
    'Where can you get medical care, what could you actually pay, and what should you do next? Start with one of the three paths below.',
  choose_start: 'Choose How to Start / शुरुआत कैसे करें',
  home1_title: '1. Describe my symptoms',
  home1_desc:
    'लक्षण बताएं — Speak or type your symptoms. Our local clinical assistant suggests an appropriate specialty for consultation without guessing diagnoses.',
  home1_btn: 'Start Consultation Assistant →',
  home2_title: '2. Upload report or prescription',
  home2_desc:
    'पर्चा या रिपोर्ट अपलोड करें — Scans prescriptions and bills using local OCR. Review and confirm extracted tests, procedures, and items before search.',
  home2_btn: 'Upload Document →',
  home3_title: '3. I know the service',
  home3_desc:
    'सीधी सेवा खोजें — Direct search for consultations, diagnostic tests, surgeries or hospital packages (e.g. Knee Replacement, Cataract, MRI).',
  home3_btn: 'Search Services Directly →',
  emergency_heading: 'Verified Emergency Assistance / आपातकालीन सहायता',
  emergency_home_desc:
    'In medical emergencies, bypass all planning and pricing steps. Call 112 (National Emergency) or 108 (State Ambulance). Emergency discovery operates 24x7 without registration or profile setup.',
  call_112: 'Call 112',
  call_108: 'Call 108 Ambulance',
  find_emergency: 'Find Emergency Centers',

  quick_voice_label: 'Ask by speaking or tapping common treatments:',
  quick_voice_hint: 'Speak or tap to check doctor fees and hospital packages instantly',
  chip_knee: '🦴 Knee Pain / Surgery',
  chip_cataract: '👁️ Cataract Eye Surgery',
  chip_mri: '🩻 MRI / CT Scan',
  chip_blood: '🩸 Blood Test (CBC)',
  chip_gallbladder: '🪨 Gallbladder Stones',
  chip_consult: '👨‍⚕️ Specialist Consultation',

  home4_title: '4. Nearby & Emergency Hospitals',
  home4_desc:
    'Find verified hospitals in Bhopal with 24x7 emergency, ICU, contact numbers, and road directions.',
  home4_btn: 'View Hospitals & Centers →',

  pmjay_banner_title: 'Have an Ayushman Bharat Card (PM-JAY)?',
  pmjay_banner_desc:
    'Get free treatment up to ₹5 Lakh at empaneled hospitals including Chirayu and AIIMS Bhopal. Check free package benefits.',
  pmjay_banner_btn: 'View Ayushman Packages →',
  helpline_104: 'Call 104 (Health Advice)',
  back_to_home: '← Back to Home',

  // Discovery
  disc_eyebrow: 'Discovery & Cost Comparison / अस्पताल एवं खर्च तुलना',
  disc_title: 'Find Facilities & Verified Pricing',
  target_budget: 'Target Budget:',
  search_label: 'Search Procedure, Test, or Symptoms / सेवा या लक्षण खोजें',
  search_placeholder:
    'Search by procedure, test or surgery (e.g. Knee Replacement, Cataract, MRI)...',
  room_category: 'Room Category / कमरा वर्ग',
  room_general: 'General Ward / सामान्य वार्ड',
  room_semi: 'Semi-Private / सेमी-प्राइवेट',
  room_private: 'Private Room / प्राइवेट कमरा',
  scheme_screening: 'Scheme Screening / योजना लाभ',
  scheme_none: 'Direct Cash / सामान्य नकद दर',
  scheme_pmjay: 'Ayushman Bharat (PM-JAY) Card',
  scheme_cghs: 'CGHS Bhopal Beneficiary',
  city_region: 'City / Region',
  city_bhopal: 'Bhopal, Madhya Pradesh',
  indicative_prices: 'Indicative prices from published tariffs and scheme rates.',
  available_facilities: 'Available Facilities in Bhopal ({count})',
  sorted_by_cost: 'Sorted by typical cost (lowest first)',
  loading_tariffs: 'Loading verified facility tariffs...',
  no_facility: 'No matching facility tariff found',
  no_facility_hint: 'Try selecting a different room category or procedure.',
  emergency_247: '24x7 Emergency',
  quality_suffix: 'QUALITY',
  gross_typical: 'Gross Typical Cost:',
  range_label: 'Range:',
  scheme_benefit: 'Scheme Benefit:',
  est_out_of_pocket: 'Est. Out-of-Pocket:',
  budget_comparison: 'Budget Comparison:',
  within_budget: 'Within ₹{amount}',
  exceeds_by: 'Exceeds by {amount}',
  view_inclusions: 'View package inclusions & extras',
  hide_breakdown: 'Hide package breakdown',
  inclusions: 'Inclusions:',
  exclusions: 'Exclusions:',
  creating_plan: 'Creating plan...',
  select_save_plan: 'Select & Save Plan',

  // Nearby care
  nc_eyebrow: 'Directory & Nearby Care / भोपाल अस्पताल एवं क्लीनिक',
  nc_title: 'Verified Healthcare Facilities in Bhopal',
  emergency_mode: 'Emergency Mode',
  exit_emergency: 'Exit Emergency Mode',
  critical_escalation: 'CRITICAL CARE ESCALATION / 24x7 आपातकालीन सहायता',
  emergency_hospitals: 'Emergency Hospitals & Trauma Centers',
  emergency_desc:
    'In life-threatening situations, dial verified emergency numbers directly. Only hospitals with verified 24x7 emergency medical officers, trauma response, and ICU capability are listed below.',
  call_112_national: 'Call 112 (National Emergency)',
  call_108_state: 'Call 108 (State Ambulance)',
  filter_placeholder:
    'Filter by hospital or locality (e.g. Arera Colony, MP Nagar)...',
  location_active: 'Location Active',
  use_my_location: 'Use My Location',
  list_view: 'List View',
  map_view: 'Map View',
  loading_facilities: 'Loading facilities...',
  no_facilities: 'No facilities match your search criteria.',
  osm_index: 'OpenStreetMap Interactive Spatial Index',
  osm_copyright: '© OpenStreetMap contributors (ODbL 1.0)',
  map_grid: 'Bhopal Healthcare Map Grid ({count} Facilities Mapped)',
  map_coords:
    'Spatial coordinates verified via OpenStreetMap Overpass (Bhopal Bounding Box: 23.05N, 77.25E to 23.40N, 77.60E).',
  straight_line: '{distance} km (straight-line distance)',
  call_facility: 'Call Facility',
  phone_unavailable: 'Phone unavailable',
  directions: 'Directions',

  // Assistant
  asst_title: 'Clinical Navigation Assistant',
  asst_sub: 'Bilingual symptom guidance grounded in Bhopal medical facilities.',
  asst_disclaimer: 'Informational only; does not diagnose.',
  asst_greeting_en:
    'Namaste! I am your local healthcare navigation assistant. You can describe your symptoms or ask about a medical service (e.g., "Severe knee pain when walking" or "Cataract surgery package").',
  asst_greeting_hi:
    'नमस्ते! मैं आपका स्थानीय स्वास्थ्य नेविगेटर सहायक हूँ। आप अपने लक्षण बता सकते हैं या किसी चिकित्सीय सेवा के बारे में पूछ सकते हैं। (उदा. "मेरे घुटने में तेज दर्द है" या "मोतियाबिंद का ऑपरेशन")',
  asst_input_label: 'Speak or Type Your Medical Query / बोलकर या लिखकर पूछें',
  asst_placeholder_hi: 'अपने लक्षण बताएं (उदा. घुटने में दर्द, मोतियाबिंद, एमआरआई)...',
  asst_placeholder_en:
    'Describe your symptoms or service (e.g. knee joint pain, cataract, MRI scan)...',
  asst_loading: 'Analyzing symptoms with local classifier...',
  asst_error:
    'Could not connect to clinical assistant. Please check your network or search directly.',
  asst_send: 'Send message',

  // Plan tracker
  loading_plan: 'Loading saved care plan...',
  plan_not_found: 'Plan Not Found',
  plan_not_found_hint: 'Case ID: {caseId} does not exist in the database.',
  back_to_search: 'Back to Search',
  active_plan: 'ACTIVE PLAN / सक्रिय योजना',
  copy_case_id: 'Copy Case ID',
  ward_label: '{room} Ward',
  reload_db: 'Reload from DB',
  your_budget: 'Your Budget',
  target_allocation: 'Target allocation',
  gross_estimate: 'Gross Estimate',
  scheme_coverage: 'Scheme Coverage',
  direct_cash: '₹0 (Direct Cash)',
  official_deduction: 'Official scheme deduction',
  est_out_of_pocket_short: 'Est. Out-of-Pocket',
  within_budget_short: 'Within budget',
  shortfall_review: 'Shortfall review',
  journey_title: 'Step-by-Step Healthcare Journey / आपकी स्वास्थ्य यात्रा',
  journey_sub: 'Confirmed tasks grounded in your selected package at {facility}.',
  date_label: 'Date: {date}',
  reminder_scheduled: 'Reminder scheduled',

  // Document upload
  du_title: 'Medical Report & Prescription Review',
  du_sub:
    'Extracts tests and procedures with page and snippet provenance for review before search.',
  du_ocr_note: 'Local OCR processing; never shared externally without consent.',
  du_upload_title: 'Upload prescription, discharge summary or lab report',
  du_upload_sub: 'Supports authorized PDF, PNG, and JPG files (Maximum size: 10 MB).',
  du_extracting: 'Extracting text & readings...',
  du_extract_btn: 'Extract & Review Readings',
  grounded_summary: 'Grounded Document Summary / सारांश',
  stated_facts: 'Stated Clinical Facts / रिपोर्ट के मुख्य तथ्य:',
  questions_to_ask: 'Questions to Ask Doctor / डॉक्टर से पूछने के सवाल:',
  confirm_info: 'Confirm Extracted Information / जानकारी की पुष्टि करें',
  confirm_hint:
    'Only confirmed readings will be used to search hospital packages and transparent prices.',
  service_label: 'Service / Procedure to Search',
  page_label: 'Page {page}',
  presc_tests: 'Prescribed Tests (With Source Snippet):',
  scan_another: 'Scan Another',
  confirm_search: 'Confirm Readings & Search Care',

  // Admin dashboard
  admin_center: 'Administrative Control Center',
  admin_title: 'Data Reliability & Catalog Governance',
  admin_sub:
    'Manage provider listings, tariffs, automated reliability checks, and data refresh cycles.',
  refresh_view: 'Refresh View',
  tab_queue: 'Reliability Review Queue',
  tab_facilities: 'Facilities Catalog',
  tab_sources: 'Source Register & Sync',
  tab_logs: 'Audit Logs',
  loading_admin: 'Loading administrative records...',
  scanner_title: 'Automated Integrity & Anomaly Scanner',
  scanner_desc:
    'Automated checks scan for implausible inverted prices, contradictory facility claims, and missing provenance. Rejected records are immediately removed from patient discovery.',
  all_passed:
    'All public records passed integrity checks. No anomalies detected in current active catalog.',
  entity_label: 'Entity: {type} #{id} ({facility})',
  approve: 'Approve',
  reject_deactivate: 'Reject & Deactivate',
  total_facilities: 'Total Facilities ({count})',
  th_id: 'ID',
  th_name: 'Name',
  th_type: 'Type',
  th_locality: 'Locality',
  th_emergency: 'Emergency',
  th_status: 'Status',
  th_actions: 'Actions',
  standard: 'Standard',
  active_verified: 'Active Verified',
  excluded: 'Excluded',
  deactivate: 'Deactivate',
  activate: 'Activate',
  source_register_title: 'Public Healthcare Source Register',
  source_register_sub: 'Real-time provenance, licenses, and on-demand refresh triggers.',
  license_label: 'License:',
  indexed_records: 'Indexed Records:',
  refresh_schedule: 'Refresh Schedule:',
  limitations_label: 'Limitations:',
  view_source: 'View Source Portal →',
  sync_now: 'Sync Now',
  audit_title: 'Security & Reliability Audit Trail ({count} Events)',
  th_timestamp: 'Timestamp',
  th_action: 'Action',
  th_entity_type: 'Entity Type',
  th_entity_id: 'Entity ID',
  th_admin_id: 'Admin ID',
  system_value: 'System',
};

export type TranslationDict = typeof en;

const hi: TranslationDict = {
  brand_name: 'स्वास्थ्य सहायक',
  brand_subtitle: 'हेल्थकेयर नेविगेटर और मेडिकल खर्च ऑप्टिमाइज़र',
  emergency_call: 'आपातकालीन 112 / 108',
  lang_toggle: 'English',

  // Auth
  hero_headline: 'हर परिवार के लिए सुलभ और पारदर्शी स्वास्थ्य सेवा',
  hero_subheadline:
    'टियर 2 और टियर 3 शहरों में जानें कि सेवा कहाँ मिलेगी, वास्तविक खर्च क्या होगा, और आगे क्या करना है।',
  badge_verified: 'सत्यापित सार्वजनिक दरें',
  badge_bilingual: 'बोलकर खोजें (हिंदी/अंग्रेजी)',
  badge_privacy: 'पूर्णतः सुरक्षित और स्थानीय डेटा',

  portal_access: 'पोर्टल प्रवेश',
  tab_signin: 'लॉग इन करें',
  tab_register: 'नया पंजीकरण',

  role_patient: 'मरीज़ पोर्टल',
  role_admin: 'व्यवस्थापक पोर्टल',

  label_email: 'ईमेल या मोबाइल नंबर',
  placeholder_email: 'उदा. 9876543210 या नाम@example.com',
  label_password: 'पासवर्ड',
  placeholder_password: 'अपना पासवर्ड दर्ज करें',
  label_display_name: 'पूरा नाम',
  placeholder_name: 'उदा. रमेश कुमार',
  label_city: 'शहर / ज़िला',
  label_terms:
    'मैं स्वास्थ्य सहायता के लिए सेवा की शर्तों और डेटा गोपनीयता नीति से सहमत हूँ।',

  btn_signin: 'पोर्टल में प्रवेश करें',
  btn_register: 'खाता बनाएं और आगे बढ़ें',
  btn_guest_search: 'अतिथि के रूप में खोजें (लॉग इन की आवश्यकता नहीं)',
  guest_hint:
    'आपातकालीन देखभाल या त्वरित खर्च अनुमान चाहिए? खाते की आवश्यकता नहीं है।',
  demo_accounts: 'त्वरित डेमो लॉगिन:',
  demo_patient_btn: 'डेमो मरीज़',
  demo_admin_btn: 'डेमो एडमिन',

  need_help: 'सहायता चाहिए?',
  help_text:
    'स्थानीय हेल्पलाइन 104 पर कॉल करें या सीधे अपने प्राथमिक स्वास्थ्य केंद्र से संपर्क करें।',

  // Footer
  footer_text:
    'स्वास्थ्य सहायक एक स्वतंत्र सार्वजनिक स्वास्थ्य सेवा नेविगेटर है। प्रदर्शित खर्च अनुमान सांकेतिक हैं और प्रकाशित दरों व आधिकारिक योजनाओं पर आधारित हैं।',
  footer_privacy: 'गोपनीयता और सहमति',
  footer_sources: 'सार्वजनिक डेटा स्रोत',

  // Header
  tier_badge: 'टियर 2/3',
  admin_badge: 'एडमिन',
  logout: 'लॉग आउट',

  // Navigation
  nav_home: 'होम',
  nav_assistant: 'सहायक',
  nav_find_care: 'सेवा खोजें',
  nav_cost_ref: 'खर्च अनुमान',
  nav_facilities: 'अस्पताल',
  nav_my_plan: 'मेरी योजना',
  nav_admin: 'एडमिन',

  // Patient home
  guest_badge: 'अतिथि प्रवेश',
  patient_badge: 'मरीज़ डैशबोर्ड',
  welcome_guest: 'हेल्थकेयर नेविगेटर में आपका स्वागत है',
  welcome_patient: 'नमस्ते, {name}',
  home_sub:
    'चिकित्सा सेवा कहाँ मिलेगी, वास्तविक खर्च कितना होगा, और आगे क्या करना है? नीचे दिए तीन विकल्पों में से शुरू करें।',
  choose_start: 'शुरुआत कैसे करें',
  home1_title: '1. अपने लक्षण बताएं',
  home1_desc:
    'लक्षण बताएं — बोलकर या लिखकर अपने लक्षण बताएं। हमारा स्थानीय क्लिनिकल सहायक बिना कोई निदान अनुमान लगाए उचित विशेषज्ञता सुझाता है।',
  home1_btn: 'परामर्श सहायक शुरू करें →',
  home2_title: '2. रिपोर्ट या पर्चा अपलोड करें',
  home2_desc:
    'पर्चा या रिपोर्ट अपलोड करें — स्थानीय OCR से पर्चे और बिल स्कैन करें। खोज से पहले निकाले गए जांच, प्रक्रियाओं और आइटमों की पुष्टि करें।',
  home2_btn: 'दस्तावेज़ अपलोड करें →',
  home3_title: '3. मुझे सेवा पता है',
  home3_desc:
    'सीधी सेवा खोजें — परामर्श, नैदानिक जांच, सर्जरी या अस्पताल पैकेज की सीधी खोज (उदा. घुटना प्रत्यारोपण, मोतियाबिंद, एमआरआई)।',
  home3_btn: 'सीधे सेवाएँ खोजें →',
  emergency_heading: 'आपातकालीन सहायता',
  emergency_home_desc:
    'चिकित्सा आपातकाल में, सभी योजना और मूल्य चरण छोड़ें। 112 (राष्ट्रीय आपातकालीन) या 108 (राज्य एम्बुलेंस) पर कॉल करें। आपातकालीन खोज 24x7 बिना पंजीकरण के उपलब्ध है।',
  call_112: '112 पर कॉल करें',
  call_108: '108 एम्बुलेंस',
  find_emergency: 'आपातकालीन केंद्र खोजें',

  quick_voice_label: 'बोलकर पूछें या मुख्य इलाज चुनें:',
  quick_voice_hint: 'माइक दबाकर बोलें या नीचे दिए गए बटन पर टैप करें:',
  chip_knee: '🦴 घुटने का दर्द व ऑपरेशन',
  chip_cataract: '👁️ मोतियाबिंद ऑपरेशन',
  chip_mri: '🩻 एमआरआई / सीटी स्कैन',
  chip_blood: '🩸 खून की पूरी जांच (CBC)',
  chip_gallbladder: '🪨 पित्त की पथरी',
  chip_consult: '👨‍⚕️ डॉक्टर से सलाह',

  home4_title: '4. नज़दीकी व आपातकालीन अस्पताल',
  home4_desc:
    'भोपाल के सभी 24 घंटे खुले अस्पताल, आईसीयू, इमरजेंसी वार्ड, फ़ोन नंबर और सीधे रास्ते की जानकारी।',
  home4_btn: 'सभी अस्पताल देखें →',

  pmjay_banner_title: 'क्या आपके पास आयुष्मान भारत कार्ड (PM-JAY) है?',
  pmjay_banner_desc:
    'चिरायु, हमीदिया और एम्स अस्पताल में ₹5 लाख तक का इलाज पूरी तरह मुफ़्त है। जानें कौन से पैकेज उपलब्ध हैं।',
  pmjay_banner_btn: 'आयुष्मान पैकेज व अस्पताल देखें →',
  helpline_104: '104 पर कॉल करें (स्वास्थ्य सलाह)',
  back_to_home: '← होम पर वापस जाएँ',

  // Discovery
  disc_eyebrow: 'अस्पताल एवं खर्च तुलना',
  disc_title: 'सेवा एवं अस्पताल चुनें',
  target_budget: 'लक्षित बजट:',
  search_label: 'सेवा या लक्षण खोजें',
  search_placeholder:
    'प्रक्रिया, जांच या सर्जरी से खोजें (उदा. घुटना प्रत्यारोपण, मोतियाबिंद, एमआरआई)...',
  room_category: 'कमरा वर्ग',
  room_general: 'सामान्य वार्ड',
  room_semi: 'सेमी-प्राइवेट',
  room_private: 'प्राइवेट कमरा',
  scheme_screening: 'योजना लाभ',
  scheme_none: 'सामान्य नकद दर',
  scheme_pmjay: 'आयुष्मान भारत (PM-JAY) कार्ड',
  scheme_cghs: 'सीजीएचएस भोपाल लाभार्थी',
  city_region: 'शहर / क्षेत्र',
  city_bhopal: 'भोपाल, मध्य प्रदेश',
  indicative_prices: 'प्रकाशित दरों और योजना दरों से सांकेतिक मूल्य।',
  available_facilities: 'भोपाल में उपलब्ध सुविधाएँ ({count})',
  sorted_by_cost: 'सामान्य लागत के अनुसार क्रमबद्ध (सबसे कम पहले)',
  loading_tariffs: 'सत्यापित अस्पताल दरें लोड हो रही हैं...',
  no_facility: 'कोई मेल खाती अस्पताल दर नहीं मिली',
  no_facility_hint: 'कोई अन्य कमरा वर्ग या प्रक्रिया चुनकर देखें।',
  emergency_247: '24x7 आपातकालीन',
  quality_suffix: 'गुणवत्ता',
  gross_typical: 'सामान्य कुल लागत:',
  range_label: 'श्रेणी:',
  scheme_benefit: 'योजना लाभ:',
  est_out_of_pocket: 'अनुमानित नकद खर्च:',
  budget_comparison: 'बजट तुलना:',
  within_budget: '₹{amount} के भीतर',
  exceeds_by: '{amount} अधिक',
  view_inclusions: 'पैकेज शामिल व अतिरिक्त देखें',
  hide_breakdown: 'पैकेज विवरण छिपाएँ',
  inclusions: 'शामिल:',
  exclusions: 'शामिल नहीं:',
  creating_plan: 'योजना बन रही है...',
  select_save_plan: 'चुनें और योजना सहेजें',

  // Nearby care
  nc_eyebrow: 'भोपाल अस्पताल एवं क्लीनिक',
  nc_title: 'भोपाल में सत्यापित स्वास्थ्य सुविधाएँ',
  emergency_mode: 'आपातकालीन मोड',
  exit_emergency: 'आपातकालीन मोड बंद करें',
  critical_escalation: 'गंभीर देखभाल एस्केलेशन / 24x7 आपातकालीन सहायता',
  emergency_hospitals: 'आपातकालीन अस्पताल और ट्रॉमा केंद्र',
  emergency_desc:
    'जीवन-घातक स्थितियों में, सीधे सत्यापित आपातकालीन नंबरों पर कॉल करें। केवल उन्हीं अस्पतालों को सूचीबद्ध किया गया है जिनमें सत्यापित 24x7 आपातकालीन चिकित्सक, ट्रॉमा प्रतिक्रिया और ICU क्षमता है।',
  call_112_national: '112 पर कॉल करें (राष्ट्रीय आपातकालीन)',
  call_108_state: '108 पर कॉल करें (राज्य एम्बुलेंस)',
  filter_placeholder: 'अस्पताल या इलाके से छानें (उदा. अरेरा कॉलोनी, एमपी नगर)...',
  location_active: 'स्थान सक्रिय',
  use_my_location: 'मेरा स्थान उपयोग करें',
  list_view: 'सूची दृश्य',
  map_view: 'नक्शा दृश्य',
  loading_facilities: 'सुविधाएँ लोड हो रही हैं...',
  no_facilities: 'आपकी खोज से कोई सुविधा मेल नहीं खाती।',
  osm_index: 'OpenStreetMap इंटरैक्टिव स्थानांकन सूचकांक',
  osm_copyright: '© OpenStreetMap योगदानकर्ता (ODbL 1.0)',
  map_grid: 'भोपाल हेल्थकेयर मानचित्र ग्रिड ({count} सुविधाएँ मैप की गईं)',
  map_coords:
    'स्थानांकन OpenStreetMap Overpass से सत्यापित (भोपाल बाउंडिंग बॉक्स: 23.05N, 77.25E से 23.40N, 77.60E)।',
  straight_line: '{distance} किमी (सीधी दूरी)',
  call_facility: 'अस्पताल को कॉल करें',
  phone_unavailable: 'फ़ोन उपलब्ध नहीं',
  directions: 'दिशा-निर्देश',

  // Assistant
  asst_title: 'क्लीनिकल नेविगेशन सहायक',
  asst_sub: 'भोपाल की स्वास्थ्य सुविधाओं पर आधारित द्विभाषी लक्षण मार्गदर्शन।',
  asst_disclaimer: 'केवल सूचनात्मक; निदान नहीं करता।',
  asst_greeting_en:
    'नमस्ते! मैं आपका स्थानीय स्वास्थ्य नेविगेटर सहायक हूँ। आप अपने लक्षण बता सकते हैं या किसी चिकित्सीय सेवा के बारे में पूछ सकते हैं।',
  asst_greeting_hi:
    'नमस्ते! मैं आपका स्थानीय स्वास्थ्य नेविगेटर सहायक हूँ। आप अपने लक्षण बता सकते हैं या किसी चिकित्सीय सेवा के बारे में पूछ सकते हैं। (उदा. "मेरे घुटने में तेज दर्द है" या "मोतियाबिंद का ऑपरेशन")',
  asst_input_label: 'बोलकर या लिखकर पूछें',
  asst_placeholder_hi: 'अपने लक्षण बताएं (उदा. घुटने में दर्द, मोतियाबिंद, एमआरआई)...',
  asst_placeholder_en:
    'अपने लक्षण या सेवा बताएं (उदा. घुटने में दर्द, मोतियाबिंद, एमआरआई)...',
  asst_loading: 'स्थानीय क्लासिफ़ायर से लक्षण विश्लेषण हो रहा है...',
  asst_error:
    'क्लिनिकल सहायक से कनेक्ट नहीं हो सका। नेटवर्क जाँचें या सीधे खोजें।',
  asst_send: 'संदेश भेजें',

  // Plan tracker
  loading_plan: 'सहेजी गई देखभाल योजना लोड हो रही है...',
  plan_not_found: 'योजना नहीं मिली',
  plan_not_found_hint: 'केस आईडी: {caseId} डेटाबेस में मौजूद नहीं है।',
  back_to_search: 'खोज पर वापस जाएँ',
  active_plan: 'सक्रिय योजना',
  copy_case_id: 'केस आईडी कॉपी करें',
  ward_label: '{room} वार्ड',
  reload_db: 'डीबी से रीलोड करें',
  your_budget: 'आपका बजट',
  target_allocation: 'लक्षित आवंटन',
  gross_estimate: 'कुल अनुमान',
  scheme_coverage: 'योजना कवरेज',
  direct_cash: '₹0 (सामान्य नकद)',
  official_deduction: 'आधिकारिक योजना कटौती',
  est_out_of_pocket_short: 'अनुमानित नकद खर्च',
  within_budget_short: 'बजट के भीतर',
  shortfall_review: 'कमी की समीक्षा',
  journey_title: 'आपकी स्वास्थ्य यात्रा',
  journey_sub: '{facility} में आपके चुने पैकेज पर आधारित पुष्ट कार्य।',
  date_label: 'तारीख़: {date}',
  reminder_scheduled: 'रिमाइंडर निर्धारित',

  // Document upload
  du_title: 'दस्तावेज़ एवं पर्चा स्कैनर',
  du_sub: 'खोज से पहले समीक्षा के लिए पेज व स्निपेट सहित जांच और प्रक्रियाएँ निकालता है।',
  du_ocr_note: 'स्थानीय OCR प्रोसेसिंग; बिना सहमति कभी बाहर साझा नहीं।',
  du_upload_title: 'पर्चा, डिस्चार्ज सारांश या लैब रिपोर्ट अपलोड करें',
  du_upload_sub: 'PDF, PNG और JPG फ़ाइलें समर्थित (अधिकतम आकार: 10 MB)।',
  du_extracting: 'टेक्स्ट और मान निकाले जा रहे हैं...',
  du_extract_btn: 'मान निकालें और जाँचें',
  grounded_summary: 'सारांश',
  stated_facts: 'रिपोर्ट के मुख्य तथ्य:',
  questions_to_ask: 'डॉक्टर से पूछने के सवाल:',
  confirm_info: 'जानकारी की पुष्टि करें',
  confirm_hint: 'केवल पुष्ट मानों का उपयोग अस्पताल पैकेज व पारदर्शी मूल्य खोज के लिए होगा।',
  service_label: 'खोज के लिए सेवा / प्रक्रिया',
  page_label: 'पेज {page}',
  presc_tests: 'निर्धारित जांच (स्रोत स्निपेट सहित):',
  scan_another: 'दूसरा स्कैन करें',
  confirm_search: 'मान पुष्टि करें और सेवा खोजें',

  // Admin dashboard
  admin_center: 'प्रशासनिक नियंत्रण केंद्र',
  admin_title: 'डेटा विश्वसनीयता और सूची प्रबंधन',
  admin_sub: 'प्रदाता सूची, दरें, स्वचालित विश्वसनीयता जाँच और डेटा रीफ्रेश चक्र प्रबंधित करें।',
  refresh_view: 'दृश्य रीफ्रेश करें',
  tab_queue: 'विश्वसनीयता समीक्षा कतार',
  tab_facilities: 'सुविधा सूची',
  tab_sources: 'स्रोत रजिस्टर और सिंक',
  tab_logs: 'ऑडिट लॉग',
  loading_admin: 'प्रशासनिक रिकॉर्ड लोड हो रहे हैं...',
  scanner_title: 'स्वचालित अखंडता और विसंगति स्कैनर',
  scanner_desc:
    'स्वचालित जाँच असंभव उलटी कीमतों, विरोधाभासी दावों और गुम स्रोतों के लिए स्कैन करती है। अस्वीकृत रिकॉर्ड तुरंत मरीज़ खोज से हटा दिए जाते हैं।',
  all_passed: 'सभी सार्वजनिक रिकॉर्ड अखंडता जाँच में पास हुए। वर्तमान कैटलॉग में कोई विसंगति नहीं।',
  entity_label: 'इकाई: {type} #{id} ({facility})',
  approve: 'स्वीकृत करें',
  reject_deactivate: 'अस्वीकृत और निष्क्रिय करें',
  total_facilities: 'कुल सुविधाएँ ({count})',
  th_id: 'आईडी',
  th_name: 'नाम',
  th_type: 'प्रकार',
  th_locality: 'इलाका',
  th_emergency: 'आपातकालीन',
  th_status: 'स्थिति',
  th_actions: 'क्रियाएँ',
  standard: 'मानक',
  active_verified: 'सक्रिय सत्यापित',
  excluded: 'बाहर',
  deactivate: 'निष्क्रिय करें',
  activate: 'सक्रिय करें',
  source_register_title: 'सार्वजनिक स्वास्थ्य स्रोत रजिस्टर',
  source_register_sub: 'रीयल-टाइम प्रोवेनेंस, लाइसेंस और ऑन-डिमांड रीफ्रेश ट्रिगर।',
  license_label: 'लाइसेंस:',
  indexed_records: 'अनुक्रमित रिकॉर्ड:',
  refresh_schedule: 'रीफ्रेश अनुसूची:',
  limitations_label: 'सीमाएँ:',
  view_source: 'स्रोत पोर्टल देखें →',
  sync_now: 'अभी सिंक करें',
  audit_title: 'सुरक्षा और विश्वसनीयता ऑडिट ट्रेल ({count} इवेंट)',
  th_timestamp: 'टाइमस्टैम्प',
  th_action: 'क्रिया',
  th_entity_type: 'इकाई प्रकार',
  th_entity_id: 'इकाई आईडी',
  th_admin_id: 'एडमिन आईडी',
  system_value: 'सिस्टम',
};

export const translations = { en, hi };

/** Replace `{placeholder}` tokens in a translation string. */
export function fmt(template: string, vars: Record<string, string | number>): string {
  return Object.entries(vars).reduce(
    (acc, [key, value]) => acc.replaceAll(`{${key}}`, String(value)),
    template
  );
}
