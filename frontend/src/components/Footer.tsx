import React from 'react';
import { useLanguage } from '../i18n/LanguageContext';
import { ShieldCheck, Database, Info } from 'lucide-react';

export const Footer: React.FC = () => {
  const { t } = useLanguage();

  return (
    <footer className="mt-auto bg-white border-t border-slate-200 py-6 px-4 sm:px-6 lg:px-8 text-xs text-slate-500">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center space-x-2 text-center md:text-left">
          <Info className="w-4 h-4 text-slate-400 shrink-0" />
          <p className="max-w-3xl leading-relaxed">{t.footer_text}</p>
        </div>

        <div className="flex items-center space-x-4 shrink-0">
          <a
            href="#sources"
            className="flex items-center space-x-1 hover:text-teal-700 transition"
          >
            <Database className="w-3.5 h-3.5 text-teal-600" />
            <span>{t.footer_sources}</span>
          </a>
          <span className="text-slate-300">•</span>
          <a
            href="#privacy"
            className="flex items-center space-x-1 hover:text-teal-700 transition"
          >
            <ShieldCheck className="w-3.5 h-3.5 text-teal-600" />
            <span>{t.footer_privacy}</span>
          </a>
        </div>
      </div>
    </footer>
  );
};
