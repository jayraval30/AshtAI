import React from 'react';
import { useTranslation } from 'react-i18next';
import { Compass, Sparkles, BookOpen, Clock, Users, ShieldCheck } from 'lucide-react';

export default function App() {
  const { t, i18n } = useTranslation();

  const changeLanguage = (lng: string) => {
    i18n.changeLanguage(lng);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-indigo-500 selection:text-white">
      {/* Top Navigation */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-xl bg-gradient-to-tr from-amber-500 to-indigo-600 text-white shadow-lg shadow-indigo-500/20">
              <Compass className="w-6 h-6 animate-spin-slow" />
            </div>
            <span className="text-xl font-bold tracking-tight bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent">
              Astro Platform
            </span>
          </div>

          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-1 bg-slate-800/80 rounded-lg p-1 border border-slate-700/50 text-xs">
              <button
                onClick={() => changeLanguage('en')}
                className={`px-2.5 py-1 rounded transition-colors ${i18n.language === 'en' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
              >
                EN
              </button>
              <button
                onClick={() => changeLanguage('gu')}
                className={`px-2.5 py-1 rounded transition-colors ${i18n.language === 'gu' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
              >
                GU
              </button>
              <button
                onClick={() => changeLanguage('hi')}
                className={`px-2.5 py-1 rounded transition-colors ${i18n.language === 'hi' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'}`}
              >
                HI
              </button>
            </div>
            <button className="px-4 py-2 text-sm font-medium rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white shadow-md shadow-indigo-600/30 transition-all">
              Sign In
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 max-w-7xl mx-auto px-6 py-16 flex flex-col justify-center">
        <div className="text-center max-w-3xl mx-auto space-y-6">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-950/60 border border-indigo-700/50 text-indigo-400 text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI-Powered Vedic Astrology & Classical RAG Engine</span>
          </div>
          <h1 className="text-5xl md:text-6xl font-extrabold tracking-tight text-white leading-tight">
            Astro Platform
          </h1>
          <p className="text-lg text-slate-400 leading-relaxed">
            {t('tagline', 'AI-Powered Vedic Astrology with Mathematical Precision and Classical Explanations')}
          </p>
          <div className="flex flex-wrap justify-center gap-4 pt-4">
            <button className="px-6 py-3 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 text-slate-950 font-semibold shadow-lg shadow-amber-500/20 hover:brightness-110 transition-all">
              Calculate Birth Chart
            </button>
            <button className="px-6 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 font-semibold text-slate-200 transition-all">
              Ask AI Astrologer
            </button>
          </div>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-20">
          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 hover:border-slate-700/80 transition-all">
            <div className="w-10 h-10 rounded-xl bg-indigo-900/40 border border-indigo-700/40 flex items-center justify-center text-indigo-400 mb-4">
              <Compass className="w-5 h-5" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Deterministic Math</h3>
            <p className="text-sm text-slate-400">
              High-precision Swiss Ephemeris sidereal planetary longitudes, Whole Sign house cusps, and Vimshottari dasha hierarchy.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 hover:border-slate-700/80 transition-all">
            <div className="w-10 h-10 rounded-xl bg-amber-900/40 border border-amber-700/40 flex items-center justify-center text-amber-400 mb-4">
              <BookOpen className="w-5 h-5" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Traceable Citations</h3>
            <p className="text-sm text-slate-400">
              Every interpretation cites explicit Parashari rule IDs and canonical classical texts with zero ungrounded hallucination.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 hover:border-slate-700/80 transition-all">
            <div className="w-10 h-10 rounded-xl bg-emerald-900/40 border border-emerald-700/40 flex items-center justify-center text-emerald-400 mb-4">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Honest & Private</h3>
            <p className="text-sm text-slate-400">
              No claims of absolute certainty. Strict safety guardrails and fully encrypted, exportable, and deletable user birth data.
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-6 text-center text-xs text-slate-500">
        © 2026 Astro Platform. All rights reserved. Vedic calculations powered by Swiss Ephemeris.
      </footer>
    </div>
  );
}
