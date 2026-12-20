import React, { useState } from 'react';
import { useLanguage } from '../../i18n/LanguageContext';
import { useAuth } from '../../lib/AuthContext';
import {
  Lock,
  User as UserIcon,
  MapPin,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  Search,
  Sparkles,
  ShieldCheck,
  Languages,
  ArrowLeft,
} from 'lucide-react';
import { VoiceField } from '../../components/VoiceField';

export interface LoginProps {
  onBack?: () => void;
}

export const Login: React.FC<LoginProps> = ({ onBack }) => {
  const { t } = useLanguage();
  const { login, register, setGuestMode } = useAuth();

  const [isRegister, setIsRegister] = useState(false);
  const [role, setRole] = useState<'patient' | 'admin'>('patient');

  // Form fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [city, setCity] = useState('Bhopal');
  const [termsAccepted, setTermsAccepted] = useState(true);

  // Status
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleQuickDemo = (demoRole: 'patient' | 'admin') => {
    setIsRegister(false);
    setError(null);
    if (demoRole === 'patient') {
      setRole('patient');
      setEmail('demo.patient@swasthya.local');
      setPassword('DemoPatient123!');
    } else {
      setRole('admin');
      setEmail('admin@navigator.local');
      setPassword('AdminSecurePass2026!');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      if (isRegister) {
        if (!termsAccepted) {
          setError(t.label_terms);
          setLoading(false);
          return;
        }
        const res = await register({
          email,
          password,
          display_name: displayName,
          city,
          terms_accepted: termsAccepted,
          role,
        });
        if (!res.success) {
          setError(res.error || 'Registration failed');
        } else if (onBack) {
          onBack();
        }
      } else {
        const res = await login(email, password);
        if (!res.success) {
          setError(res.error || 'Login failed');
        } else if (onBack) {
          onBack();
        }
      }
    } catch (err: any) {
      setError(err?.message || 'An unexpected error occurred');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[calc(100vh-4rem)] bg-gradient-to-br from-emerald-50/70 via-teal-50/40 to-sky-50/70 flex items-center justify-center py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        {/* Left column: Hero presentation */}
        <div className="lg:col-span-6 space-y-6 text-center lg:text-left order-2 lg:order-1">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-teal-100/80 text-teal-800 text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5 text-teal-600" />
            <span>AI-Powered Medical Optimizer</span>
          </div>

          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-slate-900 tracking-tight leading-tight">
            {t.hero_headline.split('&')[0]}
            <span className="text-teal-600"> & Transparent Care</span>
          </h1>

          <p className="text-base sm:text-lg text-slate-600 max-w-xl mx-auto lg:mx-0 leading-relaxed">
            {t.hero_subheadline}
          </p>

          {/* SVG Healthcare family illustration */}
          <div className="relative py-2">
            <div className="w-full max-w-md mx-auto lg:mx-0 bg-white/80 backdrop-blur-sm rounded-2xl p-6 border border-teal-100 shadow-md shadow-teal-900/5">
              <svg viewBox="0 0 400 220" className="w-full h-auto" fill="none" xmlns="http://www.w3.org/2000/svg">
                {/* Background medical room gradient */}
                <rect width="400" height="220" rx="16" fill="#f0fdfa" />
                <circle cx="340" cy="50" r="40" fill="#ccfbf1" opacity="0.6" />
                <circle cx="60" cy="170" r="50" fill="#e0f2fe" opacity="0.6" />
                
                {/* Cross motif */}
                <path d="M340 35v30M325 50h30" stroke="#0d9488" strokeWidth="4" strokeLinecap="round" opacity="0.4" />

                {/* Doctor figure */}
                <circle cx="270" cy="80" r="22" fill="#0d9488" />
                <rect x="245" y="110" width="50" height="70" rx="14" fill="#0f766e" />
                <path d="M260 110v35a10 10 0 0020 0v-35" stroke="#f8fafc" strokeWidth="3" />
                {/* Stethoscope */}
                <path d="M262 130a8 8 0 0016 0" stroke="#f8fafc" strokeWidth="2.5" fill="none" />
                <circle cx="270" cy="142" r="3.5" fill="#38bdf8" />

                {/* Patient parent figure */}
                <circle cx="160" cy="90" r="20" fill="#0284c7" />
                <rect x="138" y="118" width="44" height="65" rx="12" fill="#0369a1" />

                {/* Child patient figure */}
                <circle cx="110" cy="120" r="15" fill="#f59e0b" />
                <rect x="95" y="140" width="30" height="45" rx="8" fill="#d97706" />

                {/* Clinic desk & transparent tariff sheet */}
                <rect x="80" y="175" width="240" height="18" rx="6" fill="#cbd5e1" />
                <rect x="180" y="140" width="45" height="36" rx="4" fill="#ffffff" stroke="#0d9488" strokeWidth="2" />
                <path d="M188 150h20M188 158h28M188 166h15" stroke="#64748b" strokeWidth="2" strokeLinecap="round" />
                <circle cx="215" cy="166" r="3" fill="#10b981" />
              </svg>

              <div className="mt-3 flex items-center justify-between text-xs text-slate-600 font-medium">
                <span className="flex items-center text-teal-700">
                  <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                  Bhopal Clinics & Hospitals
                </span>
                <span className="text-slate-500">Tier 2/3 Navigator</span>
              </div>
            </div>
          </div>

          {/* Trust badges */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
            <div className="flex items-center space-x-2 text-xs font-medium text-slate-700 bg-white/60 p-2.5 rounded-xl border border-slate-200/60">
              <ShieldCheck className="w-4 h-4 text-teal-600 shrink-0" />
              <span>{t.badge_verified}</span>
            </div>
            <div className="flex items-center space-x-2 text-xs font-medium text-slate-700 bg-white/60 p-2.5 rounded-xl border border-slate-200/60">
              <Languages className="w-4 h-4 text-teal-600 shrink-0" />
              <span>{t.badge_bilingual}</span>
            </div>
            <div className="flex items-center space-x-2 text-xs font-medium text-slate-700 bg-white/60 p-2.5 rounded-xl border border-slate-200/60">
              <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0" />
              <span>{t.badge_privacy}</span>
            </div>
          </div>
        </div>

        {/* Right column: Rounded Sign-in / Registration card */}
        <div className="lg:col-span-6 w-full max-w-md mx-auto order-1 lg:order-2">
          <div className="bg-white rounded-2xl shadow-xl shadow-teal-900/5 border border-slate-200/90 p-6 sm:p-8">
            {onBack && (
              <button
                type="button"
                onClick={onBack}
                className="touch-target mb-4 inline-flex items-center space-x-1.5 text-xs font-semibold text-teal-700 hover:text-teal-900 bg-teal-50 hover:bg-teal-100 px-3 py-1.5 rounded-lg border border-teal-200 transition"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>{t.back_to_home}</span>
              </button>
            )}

            {/* Card Header & Tabs */}
            <div className="space-y-4 mb-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-bold text-slate-900">{t.portal_access}</h2>
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200">
                  {role === 'patient' ? t.role_patient : t.role_admin}
                </span>
              </div>

              {/* Sign In vs Register tabs */}
              <div className="flex p-1 bg-slate-100 rounded-xl">
                <button
                  type="button"
                  onClick={() => { setIsRegister(false); setError(null); }}
                  className={`touch-target flex-1 py-2 text-xs sm:text-sm font-semibold rounded-lg transition ${
                    !isRegister
                      ? 'bg-white text-slate-900 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {t.tab_signin}
                </button>
                <button
                  type="button"
                  onClick={() => { setIsRegister(true); setError(null); }}
                  className={`touch-target flex-1 py-2 text-xs sm:text-sm font-semibold rounded-lg transition ${
                    isRegister
                      ? 'bg-white text-slate-900 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {t.tab_register}
                </button>
              </div>

              {/* Patient vs Admin role selector */}
              <div className="flex items-center justify-between text-xs text-slate-600 px-1">
                <span>Select Portal:</span>
                <div className="space-x-3">
                  <button
                    type="button"
                    onClick={() => setRole('patient')}
                    className={`font-semibold transition ${
                      role === 'patient' ? 'text-teal-700 underline underline-offset-4' : 'text-slate-500'
                    }`}
                  >
                    {t.role_patient}
                  </button>
                  <span>|</span>
                  <button
                    type="button"
                    onClick={() => setRole('admin')}
                    className={`font-semibold transition ${
                      role === 'admin' ? 'text-teal-700 underline underline-offset-4' : 'text-slate-500'
                    }`}
                  >
                    {t.role_admin}
                  </button>
                </div>
              </div>
            </div>

            {/* Error display */}
            {error && (
              <div className="mb-4 p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-start space-x-2 text-xs text-rose-800">
                <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {/* Form */}
            <form onSubmit={handleSubmit} className="space-y-4">
              {isRegister && (
                <VoiceField
                  label={t.label_display_name}
                  value={displayName}
                  onChange={setDisplayName}
                  placeholder={t.placeholder_name}
                  required
                  icon={<UserIcon className="w-4 h-4" />}
                />
              )}

              {/* Email / Mobile Identifier with Voice Enabled */}
              <VoiceField
                label={t.label_email}
                type="identifier"
                value={email}
                onChange={setEmail}
                placeholder={t.placeholder_email}
                required
              />

              {/* Password - Speech Strictly Excluded */}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  {t.label_password}
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3.5" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={t.placeholder_password}
                    className="touch-target w-full pl-9 pr-3 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500"
                  />
                </div>
              </div>

              {isRegister && (
                <VoiceField
                  label={t.label_city}
                  value={city}
                  onChange={setCity}
                  icon={<MapPin className="w-4 h-4" />}
                />
              )}

              {/* Consent checkbox */}
              {isRegister && (
                <div className="flex items-start space-x-2 pt-1">
                  <input
                    type="checkbox"
                    id="terms"
                    checked={termsAccepted}
                    onChange={(e) => setTermsAccepted(e.target.checked)}
                    className="mt-1 h-4 w-4 text-teal-600 rounded border-slate-300 focus:ring-teal-500"
                  />
                  <label htmlFor="terms" className="text-xs text-slate-600 leading-tight">
                    {t.label_terms}
                  </label>
                </div>
              )}

              {/* Quick Demo Autofill */}
              {!isRegister && (
                <div className="pt-1 pb-1">
                  <span className="block text-[11px] font-semibold text-slate-500 mb-1.5">
                    {t.demo_accounts}
                  </span>
                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => handleQuickDemo('patient')}
                      className="touch-target px-2.5 py-2 text-xs font-semibold rounded-xl bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200 transition text-center shadow-xs"
                    >
                      👤 {t.demo_patient_btn}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleQuickDemo('admin')}
                      className="touch-target px-2.5 py-2 text-xs font-semibold rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 transition text-center shadow-xs"
                    >
                      🛡️ {t.demo_admin_btn}
                    </button>
                  </div>
                </div>
              )}

              {/* Primary action button */}
              <button
                type="submit"
                disabled={loading}
                className="touch-target w-full mt-2 py-3.5 px-4 bg-teal-600 hover:bg-teal-700 active:bg-teal-800 text-white font-semibold rounded-xl shadow-sm transition flex items-center justify-center space-x-2 disabled:opacity-50"
              >
                <span>{loading ? '...' : isRegister ? t.btn_register : t.btn_signin}</span>
              </button>
            </form>

            {/* Guest access shortcut */}
            <div className="mt-5 pt-5 border-t border-slate-100 text-center space-y-2">
              <p className="text-xs text-slate-500">{t.guest_hint}</p>
              <button
                type="button"
                onClick={() => {
                  setGuestMode(true);
                  if (onBack) onBack();
                }}
                className="touch-target w-full py-2.5 px-4 bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs sm:text-sm font-semibold rounded-xl transition flex items-center justify-center space-x-2"
              >
                <Search className="w-4 h-4 text-slate-600" />
                <span>{t.btn_guest_search}</span>
              </button>
            </div>

            {/* Help callout */}
            <div className="mt-4 p-3 bg-slate-50 rounded-xl flex items-center space-x-2 text-xs text-slate-600">
              <HelpCircle className="w-4 h-4 text-slate-400 shrink-0" />
              <div>
                <span className="font-semibold text-slate-700">{t.need_help} </span>
                <span>{t.help_text}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
