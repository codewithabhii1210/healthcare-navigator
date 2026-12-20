import React, { useState } from 'react';
import { LanguageProvider } from './i18n/LanguageContext';
import { AuthProvider, useAuth } from './lib/AuthContext';
import { Header } from './components/Header';
import { Footer } from './components/Footer';
import { Login } from './pages/patient/Login';
import { Discovery } from './pages/patient/Discovery';
import { PlanTracker } from './pages/patient/PlanTracker';
import { AssistantChat } from './pages/patient/AssistantChat';
import { DocumentUpload } from './pages/patient/DocumentUpload';
import { NearbyCare } from './pages/patient/NearbyCare';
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
} from 'lucide-react';

interface PatientHomeProps {
  onNavigate: (view: string) => void;
}

const PatientHome: React.FC<PatientHomeProps> = ({ onNavigate }) => {
  const { user, isGuest } = useAuth();

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Welcome banner */}
      <div className="bg-gradient-to-r from-teal-600 to-emerald-700 text-white rounded-2xl p-6 sm:p-8 shadow-sm">
        <div className="max-w-2xl">
          <span className="text-xs uppercase tracking-wider font-semibold text-teal-100">
            {isGuest ? 'Guest Access' : 'Patient Dashboard'}
          </span>
          <h2 className="text-2xl sm:text-3xl font-bold mt-1">
            {isGuest ? 'Welcome to Healthcare Navigator' : `Namaste, ${user?.profile?.display_name || 'Patient'}`}
          </h2>
          <p className="mt-2 text-sm sm:text-base text-teal-50 leading-relaxed">
            Where can you get medical care, what could you actually pay, and what should you do next? Start with one of the three paths below.
          </p>
        </div>
      </div>

      {/* The Three Main Starting Actions */}
      <div>
        <h3 className="text-sm uppercase tracking-wider font-bold text-slate-500 mb-4">
          Choose How to Start / शुरुआत कैसे करें
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Entry 1 */}
          <div
            onClick={() => onNavigate('assistant')}
            className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm hover:border-teal-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-teal-50 flex items-center justify-center text-teal-600">
                <Stethoscope className="w-6 h-6" />
              </div>
              <h4 className="text-lg font-bold text-slate-900">
                1. Describe my symptoms
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                लक्षण बताएं — Speak or type your symptoms. Our local clinical assistant suggests an appropriate specialty for consultation without guessing diagnoses.
              </p>
            </div>
            <button className="touch-target mt-6 w-full py-2.5 px-4 bg-teal-50 hover:bg-teal-100 text-teal-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              Start Consultation Assistant →
            </button>
          </div>

          {/* Entry 2 */}
          <div
            onClick={() => onNavigate('upload')}
            className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm hover:border-teal-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-sky-50 flex items-center justify-center text-sky-600">
                <FileText className="w-6 h-6" />
              </div>
              <h4 className="text-lg font-bold text-slate-900">
                2. Upload report or prescription
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                पर्चा या रिपोर्ट अपलोड करें — Scans prescriptions and bills using local OCR. Review and confirm extracted tests, procedures, and items before search.
              </p>
            </div>
            <button className="touch-target mt-6 w-full py-2.5 px-4 bg-sky-50 hover:bg-sky-100 text-sky-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              Upload Document →
            </button>
          </div>

          {/* Entry 3 */}
          <div
            onClick={() => onNavigate('discovery')}
            className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm hover:border-teal-500 hover:shadow-md transition cursor-pointer flex flex-col justify-between"
          >
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-xl bg-emerald-50 flex items-center justify-center text-emerald-600">
                <Search className="w-6 h-6" />
              </div>
              <h4 className="text-lg font-bold text-slate-900">
                3. I know the service
              </h4>
              <p className="text-xs text-slate-600 leading-relaxed">
                सीधी सेवा खोजें — Direct search for consultations, diagnostic tests, surgeries or hospital packages (e.g. Knee Replacement, Cataract, MRI).
              </p>
            </div>
            <button className="touch-target mt-6 w-full py-2.5 px-4 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-xs sm:text-sm font-semibold rounded-xl transition">
              Search Services Directly →
            </button>
          </div>
        </div>
      </div>

      {/* Emergency fast-action alert */}
      <div id="emergency" className="bg-rose-50 border border-rose-200 rounded-2xl p-6 flex items-start space-x-4">
        <AlertCircle className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
        <div>
          <h4 className="text-sm font-bold text-rose-900 uppercase tracking-wide">
            Verified Emergency Assistance / आपातकालीन सहायता
          </h4>
          <p className="text-xs text-rose-700 mt-1 leading-relaxed">
            In medical emergencies, bypass all planning and pricing steps. Call <strong>112</strong> (National Emergency) or <strong>108</strong> (State Ambulance).
            Emergency discovery operates 24x7 without registration or profile setup.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <a
              href="tel:112"
              className="touch-target inline-flex items-center px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold rounded-lg shadow-xs"
            >
              Call 112
            </a>
            <a
              href="tel:108"
              className="touch-target inline-flex items-center px-4 py-2 bg-rose-100 hover:bg-rose-200 text-rose-800 text-xs font-bold rounded-lg"
            >
              Call 108 Ambulance
            </a>
            <button
              onClick={() => onNavigate('emergency')}
              className="touch-target inline-flex items-center px-4 py-2 bg-rose-200/80 hover:bg-rose-300 text-rose-900 text-xs font-bold rounded-lg"
            >
              Find Emergency Centers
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
}> = ({ currentView, onNavigate, activeCaseId, isAdmin }) => {
  return (
    <nav className="bg-white border-b border-slate-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center space-x-1 sm:space-x-4 h-12 overflow-x-auto">
        <button
          onClick={() => onNavigate('home')}
          className={`touch-target flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-semibold transition ${
            currentView === 'home'
              ? 'text-teal-700 bg-teal-50 border border-teal-200'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          <Home className="w-4 h-4" />
          <span>Home</span>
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
          <span>Assistant</span>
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
          <span>Find Care</span>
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
          <span>Facilities</span>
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
            <span>My Plan</span>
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
            <span>Admin</span>
          </button>
        )}
      </div>
    </nav>
  );
};

const MainContent: React.FC = () => {
  const { user, isGuest } = useAuth();
  const [currentView, setCurrentView] = useState('home');
  const [initialServiceCode, setInitialServiceCode] = useState('ORTHO-TKR');
  const [activeCaseId, setActiveCaseId] = useState<string | null>(() => {
    return localStorage.getItem('hcn_active_case_id');
  });

  if (!user && !isGuest) {
    return <Login />;
  }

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
    <div>
      <NavigationBar
        currentView={currentView}
        onNavigate={setCurrentView}
        activeCaseId={activeCaseId}
        isAdmin={user?.role === 'admin'}
      />
      {currentView === 'home' && <PatientHome onNavigate={setCurrentView} />}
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
      {currentView === 'emergency' && <NearbyCare initialEmergency={true} />}
      {currentView === 'admin' && user?.role === 'admin' && <AdminDashboard />}
      {currentView === 'plan' && activeCaseId && (
        <PlanTracker
          caseId={activeCaseId}
          onBackToSearch={() => setCurrentView('discovery')}
        />
      )}
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <LanguageProvider>
      <AuthProvider>
        <div className="min-h-screen flex flex-col bg-slate-50">
          <Header />
          <main className="flex-1">
            <MainContent />
          </main>
          <Footer />
        </div>
      </AuthProvider>
    </LanguageProvider>
  );
};

export default App;
