/**
 * Language switcher control supporting English, Gujarati, and Hindi.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';

// TODO: Persist selected language preference to backend /api/v1/me

export const LanguageSwitcher: React.FC = () => {
  const { i18n } = useTranslation();

  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-3">
      <h3 className="text-lg font-semibold text-white">Preferred Language</h3>
      <div className="flex space-x-3">
        {[
          { code: 'en', label: 'English' },
          { code: 'gu', label: 'ગુજરાતી (Gujarati)' },
          { code: 'hi', label: 'हिन्दी (Hindi)' },
        ].map((lang) => (
          <button
            key={lang.code}
            onClick={() => i18n.changeLanguage(lang.code)}
            className={`px-4 py-2 rounded-lg text-xs font-semibold border transition-all ${
              i18n.language === lang.code
                ? 'bg-indigo-600 border-indigo-500 text-white'
                : 'bg-slate-800 border-slate-700 text-slate-300 hover:text-white'
            }`}
          >
            {lang.label}
          </button>
        ))}
      </div>
    </div>
  );
};
