/**
 * AI Chart Reading Card displayed below the Dasha table on the Birth Chart page.
 * Loads cached readings automatically on mount/language/focus change without calling
 * the LLM, and generates new readings only when the user clicks "Generate reading".
 */
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Compass,
  HelpCircle,
  RotateCcw,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import type {
  ChartReadingResponse,
  ReadingClaim,
  ReadingFocus,
} from '../../types/reading.ts';
import type { LanguageCode } from '../../types/user.ts';

interface ChartReadingCardProps {
  profileId: string;
}

const FOCUS_OPTIONS: ReadingFocus[] = [
  'general',
  'career',
  'relationships',
  'health_wellness',
];

function normalizeLang(lang: string): LanguageCode {
  if (lang.startsWith('gu')) return 'gu';
  if (lang.startsWith('hi')) return 'hi';
  return 'en';
}

export const ChartReadingCard: React.FC<ChartReadingCardProps> = ({ profileId }) => {
  const { t, i18n } = useTranslation();
  const lang = normalizeLang(i18n.language);

  const [focus, setFocus] = useState<ReadingFocus>('general');
  const [reading, setReading] = useState<ChartReadingResponse | null>(null);
  const [checkingCache, setCheckingCache] = useState<boolean>(true);
  const [generating, setGenerating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [whyOpen, setWhyOpen] = useState<boolean>(false);

  // On load or (language, focus) change, check ONLY the DB cache (never invokes LLM)
  useEffect(() => {
    if (!profileId) return;
    let cancelled = false;
    setCheckingCache(true);
    setError(null);
    setWhyOpen(false);

    chartsApi
      .getCachedReading(profileId, { language: lang, focus })
      .then((res) => {
        if (!cancelled) {
          setReading(res ?? null);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setReading(null);
          setError(err instanceof Error ? err.message : t('reading_error'));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setCheckingCache(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [profileId, lang, focus, t]);

  const handleGenerate = async () => {
    if (!profileId || generating) return;
    const requestedLang = lang;
    const requestedFocus = focus;
    setGenerating(true);
    setError(null);

    try {
      const res = await chartsApi.generateReading(profileId, {
        language: requestedLang,
        focus: requestedFocus,
      });
      setReading(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('reading_error'));
    } finally {
      setGenerating(false);
    }
  };

  const isLoading = checkingCache || generating;

  const evidenceRows: { label: string; claim: ReadingClaim }[] = reading
    ? [
        { label: t('reading_summary'), claim: reading.summary },
        { label: t('reading_personality'), claim: reading.personality },
        { label: t('reading_current_period'), claim: reading.current_period },
        ...reading.strengths.map((item, idx) => ({
          label: `${t('reading_strengths')} #${idx + 1}`,
          claim: item,
        })),
        ...reading.challenges.map((item, idx) => ({
          label: `${t('reading_challenges')} #${idx + 1}`,
          claim: item,
        })),
        ...reading.suggestions.map((item, idx) => ({
          label: `${t('reading_suggestions')} #${idx + 1}`,
          claim: item,
        })),
      ]
    : [];

  return (
    <section className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-5">
      {/* Header & Focus Selector */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Sparkles className="w-5 h-5 text-indigo-500 shrink-0" />
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {t('reading_title')}
            </h2>
            {!isLoading && reading?.cached && (
              <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                {t('reading_cached')}
              </span>
            )}
            {!isLoading && reading?.is_fallback && (
              <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300">
                {t('reading_fallback_badge')}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {t('reading_subtitle')}
          </p>
        </div>

        <div
          className="flex flex-wrap items-center gap-1.5 bg-slate-100 dark:bg-slate-800/80 p-1 rounded-xl border border-slate-200 dark:border-slate-700"
          role="group"
          aria-label={t('reading_focus_label')}
        >
          {FOCUS_OPTIONS.map((opt) => {
            const active = focus === opt;
            return (
              <button
                key={opt}
                type="button"
                onClick={() => setFocus(opt)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                  active
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {t(`reading_focus_${opt}`)}
              </button>
            );
          })}
        </div>
      </div>

      {/* Loading Skeleton */}
      {isLoading && (
        <div
          className="space-y-4 animate-pulse"
          aria-busy="true"
          aria-label={generating ? t('reading_generating') : t('reading_loading')}
        >
          <div className="h-20 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
            <div className="h-28 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="h-32 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
            <div className="h-32 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
            <div className="h-32 rounded-xl bg-slate-200 dark:bg-slate-800/80" />
          </div>
        </div>
      )}

      {/* Error State with Retry */}
      {!isLoading && error && (
        <div className="p-4 sm:p-5 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-2.5 text-sm text-rose-700 dark:text-rose-300">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold">{t('reading_error_title')}</div>
              <p className="text-xs mt-0.5 opacity-90">{error}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white transition-colors shrink-0"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {t('reading_retry')}
          </button>
        </div>
      )}

      {/* Ready / Uncached Empty State (click button to generate) */}
      {!isLoading && !error && !reading && (
        <div className="p-5 sm:p-6 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-dashed border-slate-300 dark:border-slate-700 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="space-y-1">
            <div className="text-sm font-semibold text-slate-900 dark:text-white">
              {t('reading_empty_title')}
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              {t('reading_empty_desc')}
            </p>
          </div>
          <button
            type="button"
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-xs sm:text-sm font-semibold bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white shadow-sm transition-colors shrink-0"
          >
            <Sparkles className="w-4 h-4" />
            {t('reading_generate_btn')}
          </button>
        </div>
      )}

      {/* Reading Content */}
      {!isLoading && !error && reading && (
        <div className="space-y-4">
          {/* Summary */}
          <div className="p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800/60 space-y-1.5">
            <div className="text-xs font-semibold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
              {t('reading_summary')}
            </div>
            <p className="text-sm leading-relaxed text-slate-800 dark:text-slate-100">
              {reading.summary.text}
            </p>
          </div>

          {/* Personality & Current Period */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/80 space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                {t('reading_personality')}
              </div>
              <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
                {reading.personality.text}
              </p>
            </div>

            <div className="p-4 rounded-xl bg-amber-50/70 dark:bg-amber-950/25 border border-amber-200 dark:border-amber-800/50 space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-amber-800 dark:text-amber-300">
                {t('reading_current_period')}
              </div>
              <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
                {reading.current_period.text}
              </p>
            </div>
          </div>

          {/* Strengths, Challenges, Suggestions */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800/50 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
                <CheckCircle2 className="w-4 h-4" />
                {t('reading_strengths')}
              </div>
              <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-200 list-disc list-inside">
                {reading.strengths.map((item, idx) => (
                  <li key={idx} className="leading-relaxed">
                    {item.text}
                  </li>
                ))}
              </ul>
            </div>

            <div className="p-4 rounded-xl bg-amber-50/50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/50 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-300">
                <AlertCircle className="w-4 h-4" />
                {t('reading_challenges')}
              </div>
              <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-200 list-disc list-inside">
                {reading.challenges.map((item, idx) => (
                  <li key={idx} className="leading-relaxed">
                    {item.text}
                  </li>
                ))}
              </ul>
            </div>

            <div className="p-4 rounded-xl bg-sky-50/60 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-800/50 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-sky-700 dark:text-sky-300">
                <Compass className="w-4 h-4" />
                {t('reading_suggestions')}
              </div>
              <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-200 list-disc list-inside">
                {reading.suggestions.map((item, idx) => (
                  <li key={idx} className="leading-relaxed">
                    {item.text}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Expandable "Why this?" Evidence Panel */}
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden">
            <button
              type="button"
              onClick={() => setWhyOpen((prev) => !prev)}
              aria-expanded={whyOpen}
              className="w-full px-4 py-3 flex items-center justify-between text-left bg-slate-50 dark:bg-slate-800/60 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <span className="inline-flex items-center gap-2 text-xs font-semibold text-slate-800 dark:text-slate-200">
                <HelpCircle className="w-4 h-4 text-indigo-500" />
                {t('reading_why_this')}
              </span>
              {whyOpen ? (
                <ChevronDown className="w-4 h-4 text-slate-500" />
              ) : (
                <ChevronRight className="w-4 h-4 text-slate-500" />
              )}
            </button>

            {whyOpen && (
              <div className="p-4 bg-white dark:bg-slate-900 divide-y divide-slate-100 dark:divide-slate-800 space-y-3">
                {evidenceRows.map((row, idx) => (
                  <div key={idx} className={idx > 0 ? 'pt-3 space-y-1.5' : 'space-y-1.5'}>
                    <div className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                      {row.label}
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {row.claim.text}
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {row.claim.evidence.map((ev, evIdx) => {
                        const label = row.claim.evidence_labels?.[evIdx];
                        return (
                          <span
                            key={evIdx}
                            title={ev}
                            className="px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950/50 text-indigo-700 dark:text-indigo-300 border border-indigo-200/80 dark:border-indigo-800/70"
                          >
                            {label ? `${label} (${ev})` : ev}
                          </span>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Disclaimer */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/80 flex items-start gap-2 text-xs text-slate-600 dark:text-slate-400">
            <ShieldAlert className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-700 dark:text-slate-300 mr-1">
                {t('reading_disclaimer_label')}:
              </span>
              {reading.disclaimer}
            </div>
          </div>
        </div>
      )}
    </section>
  );
};
