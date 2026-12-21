import React from 'react';
import { useLanguage } from '../i18n/LanguageContext';
import { useAuth } from '../lib/AuthContext';
import { Activity, PhoneCall, Globe, LogOut, LogIn } from 'lucide-react';

interface HeaderProps {
  onOpenEmergency?: () => void;
  onOpenLogin?: () => void;
  onGoHome?: () => void;
}

export const Header: React.FC<HeaderProps> = ({ onOpenEmergency, onOpenLogin, onGoHome }) => {
  const { language, toggleLanguage, t } = useLanguage();
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-50 bg-white/95 backdrop-blur-sm border-b border-slate-200 shadow-xs">
      <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 py-2 sm:py-0 sm:h-16 flex items-center justify-between gap-2 flex-wrap sm:flex-nowrap">
        {/* Brand Left */}
        <div onClick={onGoHome} className="flex items-center space-x-3 cursor-pointer min-w-0 shrink-0">
          <div className="w-10 h-10 rounded-xl bg-teal-600 flex items-center justify-center text-white shadow-sm shadow-teal-700/20">
            <Activity className="w-6 h-6 stroke-[2.5]" />
          </div>
          <div>
            <div className="flex items-center space-x-1.5">
              <span className="font-bold text-slate-900 text-lg tracking-tight">
                {t.brand_name}
              </span>
              <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold bg-teal-50 text-teal-700 border border-teal-200">
                {t.tier_badge}
              </span>
            </div>
            <p className="text-xs text-slate-500 hidden sm:block">
              {t.brand_subtitle}
            </p>
          </div>
        </div>

        {/* Right actions: Language switch + Emergency action + User menu */}
        <div className="flex items-center justify-end gap-2 sm:gap-3 flex-wrap ml-auto">
          {/* Language Switch */}
          <button
            onClick={toggleLanguage}
            className="touch-target flex items-center space-x-1.5 px-3 py-2 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-100 border border-slate-200 transition"
            aria-label={`Switch language to ${language === 'en' ? 'Hindi' : 'English'}`}
            title="भाषा बदलें / Change Language"
          >
            <Globe className="w-4 h-4 text-slate-500" />
            <span>{t.lang_toggle}</span>
          </button>

          {/* Emergency Action */}
          <button
            onClick={onOpenEmergency || (() => window.location.href = '#emergency')}
            className="touch-target flex items-center space-x-1.5 px-3.5 py-2 rounded-lg text-sm font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 transition shadow-xs"
            aria-label={t.emergency_call}
          >
            <PhoneCall className="w-4 h-4 text-rose-600 animate-pulse" />
            <span className="whitespace-nowrap">{t.emergency_call}</span>
          </button>

          {/* Login button if guest / not logged in */}
          {!user && onOpenLogin && (
            <button
              onClick={onOpenLogin}
              className="touch-target flex items-center space-x-1 px-3 py-2 rounded-lg text-xs sm:text-sm font-semibold text-teal-800 bg-teal-50 hover:bg-teal-100 border border-teal-200 transition"
              title={t.tab_signin}
            >
              <LogIn className="w-4 h-4 text-teal-700" />
              <span>{t.tab_signin}</span>
            </button>
          )}

          {/* User state if logged in */}
          {user && (
            <div className="flex items-center pl-2 space-x-2 border-l border-slate-200">
              <span className="text-xs font-medium text-slate-700 hidden md:inline">
                {user.profile?.display_name || user.email.split('@')[0]}
              </span>
              {user.role === 'admin' && (
                <span className="px-2 py-0.5 text-[11px] font-bold bg-amber-100 text-amber-800 rounded">
                  {t.admin_badge}
                </span>
              )}
              <button
                onClick={logout}
                className="touch-target p-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-lg transition"
                title={t.logout}
                aria-label={t.logout}
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
