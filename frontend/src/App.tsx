import React, { useState } from 'react';
import { LanguageProvider, useLanguage } from './i18n/LanguageContext';
import { fmt } from './i18n/translations';
import { AuthProvider, useAuth } from './lib/AuthContext';
import { Header } from './components/Header';
import { Footer } from './components/Footer';
import { Login } from './pages/patient/Login';
import { Discovery } from './pages/patient/Discovery';
import { PlanTracker } from './pages/patient/PlanTracker';
import { AssistantChat } from './pages/patient/AssistantChat';
import { DocumentUpload } from './pages/patient/DocumentUpload';
import { NearbyCare } from './pages/patient/NearbyCare';
import { CostReference } from './pages/patient/CostReference';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import {
  Stethoscope,
  FileText,
  Search,
  AlertCircle,
  Home,
  Compass,
  CalendarCheck,
  MapPin,
  Bot,
  ShieldCheck,
  Sparkles,
  Phone,
  ArrowRight,
  LogIn,
  Building2,
  Calculator,
} from 'lucide-react';
import { VoiceField } from './components/VoiceField';

interface PatientHomeProps {
  onNavigate: (view: string) => void;
  onLaunchSearch: (serviceCode: string) => void;
}

const PatientHome: React.FC<PatientHomeProps> = ({ onNavigate, onLaunchSearch }) => {
  const { user, isGuest } = useAuth();
  const { t, language } = useLanguage();
  const [quickSymptom, setQuickSymptom] = useState('');

  const handleQuickSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickSymptom.trim()) return;
    onNavigate('assistant');
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-6 sm:space-y-8">
      {/* Welcome banner */}
      <div className="bg-gradient-to-r from-teal-700 via-teal-600 to-emerald-700 text-white rounded-2xl p-6 sm:p-8 shadow-sm">
        <div className="max-w-3xl space-y-2">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-teal-800/60 text-teal-100 text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5 text-teal-300" />
            <span>
              {language === 'hi'
                ? 'गाँव और छोटे शहरों के लिए आसान स्वास्थ्य साथी'
                : 'Accessible Healthcare Navigation for Tier 2/3 Cities'}
            </span>
          </div>

          <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            {isGuest
              ? language === 'hi'
                ? 'नमस्ते! अपनी बीमारी या सेवा बताएं, सही डॉक्टर और पक्का खर्च जानें।'
                : 'Namaste! Tell your illness or service, find the right doctor & transparent cost.'
              : fmt(t.welcome_patient, { name: user?.profile?.display_name || 'Patient' })}
          </h2>

          <p className="text-xs sm:text-sm text-teal-100 leading-relaxed">
            {language === 'hi'
              ? 'भोपाल के सरकारी (AIIMS, हमीदिया) और प्राइवेट (चिरायु, बंसल) अस्पतालों की असली दरें — बिना किसी एजेंट या दलाल के।'
              : 'Verified public and private tariffs across Bhopal hospitals (AIIMS, Chirayu, Hamidia, Bansal) — zero hidden charges.'}
          </p>
        </div>
      </div>

      {/* Hero Voice & Quick Action Bar (बोलकर या टैप करके पूछें) */}
      <div className="bg-white rounded-2xl p-5 sm:p-6 border-2 border-teal-500 shadow-md space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="w-9 h-9 rounded-xl bg-teal-100 flex items-center justify-center text-teal-700">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-sm sm:text-base text-slate-900">
                {t.quick_voice_label}
              </h3>
              <p className="text-xs text-slate-500">
                {t.quick_voice_hint}
              </p>
            </div>
          </div>
        </div>

        <form onSubmit={handleQuickSubmit} className="space-y-3">
          <VoiceField
            label=""
            value={quickSymptom}
            onChange={setQuickSymptom}
            placeholder={
              language === 'hi'
                ? 'माइक दबाकर बोलें (उदा. घुटने में दर्द, मोतियाबिंद, एमआरआई)...'
                : 'Press mic and speak (e.g. knee joint pain, cataract surgery, MRI scan)...'
            }
          />
        </form>

        {/* Quick clickable chips for rural users */}
        <div>
          <span className="block text-[11px] font-semibold text-slate-500 mb-2">
            {language === 'hi' ? 'सीधे चुनें (Click to check cost):' : 'Popular services:'}
          </span>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onLaunchSearch('ORTHO-TKR')}
              className="touch-target px-3.5 py-2 rounded-xl bg-teal-50 hover:bg-teal-100 text-teal-900 border border-teal-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_knee}</span>
            </button>
            <button
              type="button"
              onClick={() => onLaunchSearch('EYE-CATARACT-PHACO')}
              className="touch-target px-3.5 py-2 rounded-xl bg-sky-50 hover:bg-sky-100 text-sky-900 border border-sky-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_cataract}</span>
            </button>
            <button
              type="button"
              onClick={() => onLaunchSearch('DIAG-MRI-KNEE')}
              className="touch-target px-3.5 py-2 rounded-xl bg-indigo-50 hover:bg-indigo-100 text-indigo-900 border border-indigo-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_mri}</span>
            </button>
            <button
              type="button"
              onClick={() => onLaunchSearch('DIAG-CBC')}
              className="touch-target px-3.5 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-900 border border-rose-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_blood}</span>
            </button>
            <button
              type="button"
              onClick={() => onLaunchSearch('SURG-LAP-CHOLE')}
              className="touch-target px-3.5 py-2 rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_gallbladder}</span>
            </button>
            <button
              type="button"
              onClick={() => onLaunchSearch('ORTHO-CONSULT')}
              className="touch-target px-3.5 py-2 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border border-emerald-200 text-xs font-bold transition flex items-center space-x-1.5 shadow-2xs"
            >
              <span>{t.chip_consult}</span>
            </button>
          </div>
        </div>
      </div>

      {/* The 4 Main Action Tiles (बड़ी और आसान सेवाएं) */}
      <div>
        <h3 className="text-sm uppercase tracking-wider font-bold text-slate-600 mb-4">
          {t.choose_start}
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
          {/* Tile 1: Assistant */}
          <div
            onClick={() => onNavigate('assistant')}
            className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200 shadow-xs hover:border-teal-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-teal-50 flex items-center justify-center text-teal-600">
                <Stethoscope className="w-6 h-6" />
              </div>
              <h4 className="text-base sm:text-lg font-bold text-slate-900">
                {t.home1_title}
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                {t.home1_desc}
              </p>
            </div>
            <button className="touch-target mt-5 w-full py-2.5 px-4 bg-teal-50 hover:bg-teal-100 text-teal-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              {t.home1_btn}
            </button>
          </div>

          {/* Tile 2: Cost & Hospital Discovery */}
          <div
            onClick={() => onNavigate('discovery')}
            className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200 shadow-xs hover:border-emerald-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-emerald-50 flex items-center justify-center text-emerald-600">
                <Search className="w-6 h-6" />
              </div>
              <h4 className="text-base sm:text-lg font-bold text-slate-900">
                {t.home3_title}
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                {t.home3_desc}
              </p>
            </div>
            <button className="touch-target mt-5 w-full py-2.5 px-4 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              {t.home3_btn}
            </button>
          </div>

          {/* Tile 3: Prescription Upload */}
          <div
            onClick={() => onNavigate('upload')}
            className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200 shadow-xs hover:border-sky-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-sky-50 flex items-center justify-center text-sky-600">
                <FileText className="w-6 h-6" />
              </div>
              <h4 className="text-base sm:text-lg font-bold text-slate-900">
                {t.home2_title}
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                {t.home2_desc}
              </p>
            </div>
            <button className="touch-target mt-5 w-full py-2.5 px-4 bg-sky-50 hover:bg-sky-100 text-sky-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              {t.home2_btn}
            </button>
          </div>

          {/* Tile 4: Nearby Hospitals & Centers */}
          <div
            onClick={() => onNavigate('nearby')}
            className="bg-white rounded-2xl p-5 sm:p-6 border border-slate-200 shadow-xs hover:border-rose-400 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-rose-50 flex items-center justify-center text-rose-600">
                <Building2 className="w-6 h-6" />
              </div>
              <h4 className="text-base sm:text-lg font-bold text-slate-900">
                {t.home4_title}
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                {t.home4_desc}
              </p>
            </div>
            <button className="touch-target mt-5 w-full py-2.5 px-4 bg-rose-50 hover:bg-rose-100 text-rose-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              {t.home4_btn}
            </button>
          </div>
        </div>
      </div>

      {/* Golden Ayushman Bharat Card Benefit Banner */}
      <div className="bg-gradient-to-r from-amber-50 via-yellow-50 to-amber-100 border-2 border-amber-300 rounded-2xl p-6 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <span className="text-[11px] font-bold uppercase tracking-wider text-amber-800 bg-amber-200/80 px-2.5 py-0.5 rounded-full">
            PM-JAY & CGHS
          </span>
          <h4 className="text-base sm:text-lg font-bold text-amber-950">
            {t.pmjay_banner_title}
          </h4>
          <p className="text-xs sm:text-sm text-amber-900 leading-relaxed max-w-2xl">
            {t.pmjay_banner_desc}
          </p>
        </div>
        <button
          onClick={() => onLaunchSearch('ORTHO-TKR')}
          className="touch-target shrink-0 py-3 px-5 bg-amber-600 hover:bg-amber-700 text-white text-xs sm:text-sm font-bold rounded-xl transition shadow-xs flex items-center space-x-1.5"
        >
          <span>{t.pmjay_banner_btn}</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Emergency fast-action alert */}
      <div id="emergency" className="bg-rose-50 border-2 border-rose-300 rounded-2xl p-6 flex items-start space-x-4">
        <AlertCircle className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
        <div className="space-y-2">
          <h4 className="text-sm font-bold text-rose-900 uppercase tracking-wide">
            {t.emergency_heading}
          </h4>
          <p className="text-xs sm:text-sm text-rose-800 leading-relaxed">
            {t.emergency_home_desc}
          </p>
          <div className="pt-1 flex flex-wrap gap-2.5">
            <a
              href="tel:112"
              className="touch-target inline-flex items-center px-4 py-2.5 bg-rose-600 hover:bg-rose-700 text-white text-xs sm:text-sm font-bold rounded-xl shadow-xs space-x-1.5"
            >
              <Phone className="w-4 h-4" />
              <span>{t.call_112}</span>
            </a>
            <a
              href="tel:108"
              className="touch-target inline-flex items-center px-4 py-2.5 bg-white hover:bg-rose-100 text-rose-800 border border-rose-300 text-xs sm:text-sm font-bold rounded-xl space-x-1.5"
            >
              <Phone className="w-4 h-4 text-rose-600" />
              <span>{t.call_108}</span>
            </a>
            <a
              href="tel:104"
              className="touch-target inline-flex items-center px-4 py-2.5 bg-white hover:bg-rose-100 text-rose-800 border border-rose-300 text-xs sm:text-sm font-bold rounded-xl space-x-1.5"
            >
              <Phone className="w-4 h-4 text-rose-600" />
              <span>{t.helpline_104}</span>
            </a>
            <button
              onClick={() => onNavigate('emergency')}
              className="touch-target inline-flex items-center px-4 py-2.5 bg-rose-200 hover:bg-rose-300 text-rose-950 text-xs sm:text-sm font-bold rounded-xl"
            >
              {t.find_emergency}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

const NavigationBar: React.FC<{
  currentView: string;
  onNavigate: (view: string) => void;
  activeCaseId: string | null;
  isAdmin: boolean;
  isLoggedIn: boolean;
}> = ({ currentView, onNavigate, activeCaseId, isAdmin, isLoggedIn }) => {
  const { t } = useLanguage();
  return (
    <nav className="bg-white border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center space-x-1 sm:space-x-3 h-12 overflow-x-auto">
        <button
          onClick={() => onNavigate('home')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'home'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Home className="w-4 h-4" />
          <span>{t.nav_home}</span>
        </button>

        <button
          onClick={() => onNavigate('assistant')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'assistant'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Bot className="w-4 h-4" />
          <span>{t.nav_assistant}</span>
        </button>

        <button
          onClick={() => onNavigate('discovery')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'discovery'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Compass className="w-4 h-4" />
          <span>{t.nav_find_care}</span>
        </button>

        <button
          onClick={() => onNavigate('costref')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'costref'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Calculator className="w-4 h-4" />
          <span>{t.nav_cost_ref}</span>
        </button>

        <button
          onClick={() => onNavigate('nearby')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'nearby'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <MapPin className="w-4 h-4" />
          <span>{t.nav_facilities}</span>
        </button>

        <button
          onClick={() => onNavigate('upload')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'upload'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>{t.home2_btn.split('→')[0].trim()}</span>
        </button>

        {activeCaseId && (
          <button
            onClick={() => onNavigate('plan')}
            className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
              currentView === 'plan'
                ? 'text-teal-700 bg-teal-50 border border-teal-200'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <CalendarCheck className="w-4 h-4" />
            <span>{t.nav_my_plan}</span>
          </button>
        )}

        {isAdmin && (
          <button
            onClick={() => onNavigate('admin')}
            className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
              currentView === 'admin'
                ? 'text-amber-800 bg-amber-50 border border-amber-300'
                : 'text-amber-700 hover:text-amber-900'
            }`}
          >
            <ShieldCheck className="w-4 h-4" />
            <span>{t.nav_admin}</span>
          </button>
        )}

        {!isLoggedIn && (
          <button
            onClick={() => onNavigate('login')}
            className={`touch-target ml-auto flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
              currentView === 'login'
                ? 'text-teal-700 bg-teal-50 border border-teal-200'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <LogIn className="w-4 h-4" />
            <span>{t.tab_signin}</span>
          </button>
        )}
      </div>
    </nav>
  );
};

const AppLayout: React.FC = () => {
  const { user } = useAuth();
  const [currentView, setCurrentView] = useState('home');
  const [initialServiceCode, setInitialServiceCode] = useState('ORTHO-TKR');
  const [activeCaseId, setActiveCaseId] = useState<string | null>(() => {
    return localStorage.getItem('hcn_active_case_id');
  });

  const handleSelectPlan = (caseId: string) => {
    setActiveCaseId(caseId);
    localStorage.setItem('hcn_active_case_id', caseId);
    setCurrentView('plan');
  };

  const handleLaunchSearch = (_specialtyCode?: string, serviceCode?: string) => {
    if (serviceCode) {
      setInitialServiceCode(serviceCode);
    }
    setCurrentView('discovery');
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Header
        onOpenEmergency={() => setCurrentView('emergency')}
        onOpenLogin={() => setCurrentView('login')}
        onGoHome={() => setCurrentView('home')}
      />
      <main className="flex-1">
        {currentView === 'login' ? (
          <Login onBack={() => setCurrentView('home')} />
        ) : (
          <div>
            <NavigationBar
              currentView={currentView}
              onNavigate={setCurrentView}
              activeCaseId={activeCaseId}
              isAdmin={user?.role === 'admin'}
              isLoggedIn={!!user}
            />
            {currentView === 'home' && (
              <PatientHome
                onNavigate={setCurrentView}
                onLaunchSearch={(code) => handleLaunchSearch(undefined, code)}
              />
            )}
            {currentView === 'assistant' && (
              <AssistantChat
                onLaunchSearch={handleLaunchSearch}
                onOpenEmergency={() => setCurrentView('emergency')}
              />
            )}
            {currentView === 'upload' && (
              <DocumentUpload
                onConfirmedService={(code) => {
                  setInitialServiceCode(code);
                  setCurrentView('discovery');
                }}
              />
            )}
            {currentView === 'discovery' && (
              <Discovery
                onSelectPlan={handleSelectPlan}
                initialServiceCode={initialServiceCode}
              />
            )}
            {currentView === 'nearby' && <NearbyCare />}
            {currentView === 'costref' && (
              <CostReference onOpenDiscovery={() => setCurrentView('discovery')} />
            )}
            {currentView === 'emergency' && <NearbyCare initialEmergency={true} />}
            {currentView === 'admin' && user?.role === 'admin' && <AdminDashboard />}
            {currentView === 'plan' && activeCaseId && (
              <PlanTracker
                caseId={activeCaseId}
                onBackToSearch={() => setCurrentView('discovery')}
              />
            )}
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <LanguageProvider>
      <AuthProvider>
        <AppLayout />
      </AuthProvider>
    </LanguageProvider>
  );
};

export default App;
