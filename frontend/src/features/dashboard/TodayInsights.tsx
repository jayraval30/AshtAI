/**
 * Dashboard "Today" card combining today's Panchang summary and
 * the daily Gochara reading for the selected birth profile.
 */
import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  HelpCircle,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  Sun,
  Sunrise,
  Sunset,
} from 'lucide-react';
import { panchangApi } from '../../api/panchang.api.ts';
import type { DailyReadingResponse, PanchangResponse } from '../../types/panchang.ts';
import type { ReadingClaim } from '../../types/reading.ts';
import type { BirthProfile, LanguageCode } from '../../types/user.ts';

interface TodayInsightsProps {
  profiles: BirthProfile[];
}

function localTodayISO(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function formatWallTime(iso: string): string {
  if (!iso || iso.length < 16) return iso || '—';
  let hour = Number(iso.slice(11, 13));
  let minute = Number(iso.slice(14, 16));
  const second = iso.length >= 19 ? Number(iso.slice(17, 19)) : 0;
  if (!Number.isNaN(hour) && !Number.isNaN(minute) && !Number.isNaN(second) && second >= 30) {
    minute += 1;
    if (minute >= 60) {
      minute -= 60;
      hour = (hour + 1) % 24;
    }
  }
  return `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`;
}

function normLang(lang: string): LanguageCode {
  if (lang.startsWith('gu')) return 'gu';
  if (lang.startsWith('hi')) return 'hi';
  return 'en';
}

export const TodayInsights: React.FC<TodayInsightsProps> = ({ profiles }) => {
  const { t, i18n } = useTranslation();
  const lang = normLang(i18n.language);
  const today = localTodayISO();

  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [panchang, setPanchang] = useState<PanchangResponse | null>(null);
  const [panchangError, setPanchangError] = useState<string | null>(null);

  const [daily, setDaily] = useState<DailyReadingResponse | null>(null);
  const [checkingCache, setCheckingCache] = useState<boolean>(false);
  const [generating, setGenerating] = useState<boolean>(false);
  const [dailyError, setDailyError] = useState<string | null>(null);
  const [whyOpen, setWhyOpen] = useState<boolean>(false);

  // Sync default selected profile
  useEffect(() => {
    if (profiles.length === 0) {
      setSelectedProfileId('');
      return;
    }
    if (!selectedProfileId || !profiles.some((p) => p.id === selectedProfileId)) {
      setSelectedProfileId(profiles[0].id);
    }
  }, [profiles, selectedProfileId]);

  const activeProfile = profiles.find((p) => p.id === selectedProfileId) || null;

  // Fetch today's Panchang (using active profile's place name if available, else Ahmedabad)
  useEffect(() => {
    let cancelled = false;
    setPanchangError(null);
    const placeQuery = activeProfile?.place_name?.split(',')[0]?.trim() || 'Ahmedabad';
    panchangApi
      .get({ date: today, place: placeQuery })
      .then((res) => {
        if (!cancelled) setPanchang(res);
      })
      .catch((err) => {
        if (!cancelled) setPanchangError(err instanceof Error ? err.message : t('error_generic'));
      });
    return () => {
      cancelled = true;
    };
  }, [today, activeProfile?.place_name, t]);

  // Check cached daily reading on load / profile / language change (no LLM call)
  useEffect(() => {
    if (!selectedProfileId) {
      setDaily(null);
      return;
    }
    let cancelled = false;
    setCheckingCache(true);
    setDailyError(null);
    setWhyOpen(false);

    panchangApi
      .getCachedDaily(selectedProfileId, { date: today, language: lang })
      .then((res) => {
        if (!cancelled) setDaily(res ?? null);
      })
      .catch((err) => {
        if (!cancelled) {
          setDaily(null);
          setDailyError(err instanceof Error ? err.message : t('error_generic'));
        }
      })
      .finally(() => {
        if (!cancelled) setCheckingCache(false);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedProfileId, today, lang, t]);

  const handleGenerateDaily = async () => {
    if (!selectedProfileId || generating) return;
    setGenerating(true);
    setDailyError(null);
    try {
      const res = await panchangApi.generateDaily(selectedProfileId, {
        date: today,
        language: lang,
      });
      setDaily(res);
    } catch (err) {
      setDailyError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setGenerating(false);
    }
  };

  const localizedVara = (p: PanchangResponse) =>
    lang === 'gu' && p.vara.gu ? p.vara.gu : lang === 'hi' && p.vara.hi ? p.vara.hi : p.vara.en;
  const localizedNak = (p: PanchangResponse) =>
    lang === 'gu' && p.nakshatra.name_gu
      ? p.nakshatra.name_gu
      : lang === 'hi' && p.nakshatra.name_hi
        ? p.nakshatra.name_hi
        : p.nakshatra.name;

  const evidenceRows: { label: string; claim: ReadingClaim }[] = daily
    ? [
        { label: t('daily_overview'), claim: daily.overview },
        { label: t('daily_emotional_mind'), claim: daily.emotional_mind },
        { label: t('daily_energy_focus'), claim: daily.energy_focus },
        ...daily.opportunities.map((c, i) => ({ label: `${t('daily_opportunities')} #${i + 1}`, claim: c })),
        ...daily.cautions.map((c, i) => ({ label: `${t('daily_cautions')} #${i + 1}`, claim: c })),
        ...daily.suggestions.map((c, i) => ({ label: `${t('reading_suggestions')} #${i + 1}`, claim: c })),
      ]
    : [];

  const isLoadingDaily = checkingCache || generating;

  return (
    <section className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="space-y-0.5">
          <div className="flex items-center gap-2">
            <Sun className="w-5 h-5 text-amber-500" />
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {t('today_card_title')}
            </h2>
            <span className="text-xs font-mono px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
              {today}
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {t('today_card_subtitle')}
          </p>
        </div>

        <Link
          to="/panchang"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline self-start sm:self-auto"
        >
          {t('today_full_panchang')}
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Today's Panchang Strip */}
      {panchangError ? (
        <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-xs text-rose-700 dark:text-rose-300">
          {panchangError}
        </div>
      ) : panchang ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="p-3 rounded-xl bg-amber-50/70 dark:bg-amber-950/25 border border-amber-200/80 dark:border-amber-800/50">
            <div className="text-[11px] text-slate-500 dark:text-slate-400 flex items-center gap-1">
              <Sunrise className="w-3.5 h-3.5 text-amber-500" />
              {t('panchang_sunrise')} / <Sunset className="w-3.5 h-3.5 text-indigo-500" />
            </div>
            <div className="text-xs font-bold font-mono text-slate-900 dark:text-white mt-1">
              {formatWallTime(panchang.sunrise)} / {formatWallTime(panchang.sunset)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/70">
            <div className="text-[11px] text-slate-500 dark:text-slate-400">{t('panchang_vara')}</div>
            <div className="text-xs font-bold text-slate-900 dark:text-white mt-1 truncate">
              {localizedVara(panchang)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/70">
            <div className="text-[11px] text-slate-500 dark:text-slate-400">{t('panchang_tithi')}</div>
            <div className="text-xs font-bold text-slate-900 dark:text-white mt-1 truncate">
              {panchang.tithi.name}
            </div>
            <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400">
              {t('panchang_until')} {formatWallTime(panchang.tithi.end)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/70">
            <div className="text-[11px] text-slate-500 dark:text-slate-400">{t('panchang_nakshatra')}</div>
            <div className="text-xs font-bold text-slate-900 dark:text-white mt-1 truncate">
              {localizedNak(panchang)} ({panchang.nakshatra.pada})
            </div>
            <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400">
              {t('panchang_until')} {formatWallTime(panchang.nakshatra.end)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/25 border border-emerald-200/80 dark:border-emerald-800/50">
            <div className="text-[11px] text-emerald-700 dark:text-emerald-300">{t('panchang_abhijit')}</div>
            <div className="text-xs font-bold font-mono text-slate-900 dark:text-white mt-1">
              {formatWallTime(panchang.abhijit_muhurta.start)}–{formatWallTime(panchang.abhijit_muhurta.end)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-rose-50/70 dark:bg-rose-950/25 border border-rose-200/80 dark:border-rose-800/50">
            <div className="text-[11px] text-rose-700 dark:text-rose-300">{t('panchang_rahu_kalam')}</div>
            <div className="text-xs font-bold font-mono text-slate-900 dark:text-white mt-1">
              {formatWallTime(panchang.rahu_kalam.start)}–{formatWallTime(panchang.rahu_kalam.end)}
            </div>
          </div>
        </div>
      ) : (
        <div className="h-16 rounded-xl bg-slate-200/70 dark:bg-slate-800/60 animate-pulse" />
      )}

      {/* Daily Reading Section for Selected Profile */}
      {profiles.length > 0 && (
        <div className="pt-4 border-t border-slate-200 dark:border-slate-800 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-500" />
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                {t('daily_title')}
              </h3>
              {!isLoadingDaily && daily?.cached && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                  {t('reading_cached')}
                </span>
              )}
              {!isLoadingDaily && daily?.is_fallback && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300">
                  {t('reading_fallback_badge')}
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              <label htmlFor="daily-profile-select" className="text-xs text-slate-500 dark:text-slate-400">
                {t('daily_profile_label')}:
              </label>
              <select
                id="daily-profile-select"
                value={selectedProfileId}
                onChange={(e) => setSelectedProfileId(e.target.value)}
                className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {isLoadingDaily && (
            <div className="space-y-3 animate-pulse">
              <div className="h-16 rounded-xl bg-slate-200 dark:bg-slate-800/70" />
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="h-20 rounded-xl bg-slate-200 dark:bg-slate-800/70" />
                <div className="h-20 rounded-xl bg-slate-200 dark:bg-slate-800/70" />
              </div>
            </div>
          )}

          {!isLoadingDaily && dailyError && (
            <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-rose-700 dark:text-rose-300">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{dailyError}</span>
              </div>
              <button
                type="button"
                onClick={handleGenerateDaily}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white self-start sm:self-auto"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                {t('reading_retry')}
              </button>
            </div>
          )}

          {!isLoadingDaily && !dailyError && !daily && (
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-dashed border-slate-300 dark:border-slate-700 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <p className="text-xs text-slate-600 dark:text-slate-400">
                {t('daily_empty_desc')}
              </p>
              <button
                type="button"
                onClick={handleGenerateDaily}
                disabled={generating}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white shadow-sm shrink-0"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {t('daily_generate_btn')}
              </button>
            </div>
          )}

          {!isLoadingDaily && !dailyError && daily && (
            <div className="space-y-3">
              <div className="p-3.5 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800/60">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-indigo-700 dark:text-indigo-300 mb-1">
                  {t('daily_overview')}
                </div>
                <p className="text-sm text-slate-800 dark:text-slate-100 leading-relaxed">
                  {daily.overview.text}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/70">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                    {t('daily_emotional_mind')}
                  </div>
                  <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {daily.emotional_mind.text}
                  </p>
                </div>

                <div className="p-3.5 rounded-xl bg-amber-50/70 dark:bg-amber-950/25 border border-amber-200 dark:border-amber-800/50">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-amber-800 dark:text-amber-300 mb-1">
                    {t('daily_energy_focus')}
                  </div>
                  <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                    {daily.energy_focus.text}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div className="p-3.5 rounded-xl bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800/50 space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">
                    {t('daily_opportunities')}
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-200 list-disc list-inside">
                    {daily.opportunities.map((c, idx) => (
                      <li key={idx}>{c.text}</li>
                    ))}
                  </ul>
                </div>

                <div className="p-3.5 rounded-xl bg-amber-50/50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/50 space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-300">
                    {t('daily_cautions')}
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-200 list-disc list-inside">
                    {daily.cautions.map((c, idx) => (
                      <li key={idx}>{c.text}</li>
                    ))}
                  </ul>
                </div>

                <div className="p-3.5 rounded-xl bg-sky-50/60 dark:bg-sky-950/20 border border-sky-200 dark:border-sky-800/50 space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-700 dark:text-sky-300">
                    {t('reading_suggestions')}
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-200 list-disc list-inside">
                    {daily.suggestions.map((c, idx) => (
                      <li key={idx}>{c.text}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Expandable Why This */}
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden">
                <button
                  type="button"
                  onClick={() => setWhyOpen((prev) => !prev)}
                  className="w-full px-4 py-2.5 flex items-center justify-between text-left bg-slate-50 dark:bg-slate-800/60 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                >
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-slate-800 dark:text-slate-200">
                    <HelpCircle className="w-4 h-4 text-indigo-500" />
                    {t('reading_why_this')}
                  </span>
                  {whyOpen ? <ChevronDown className="w-4 h-4 text-slate-500" /> : <ChevronRight className="w-4 h-4 text-slate-500" />}
                </button>
                {whyOpen && (
                  <div className="p-3.5 bg-white dark:bg-slate-900 divide-y divide-slate-100 dark:divide-slate-800 space-y-2.5">
                    {evidenceRows.map((row, idx) => (
                      <div key={idx} className={idx > 0 ? 'pt-2.5 space-y-1' : 'space-y-1'}>
                        <div className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                          {row.label}
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {row.claim.evidence.map((ev, eIdx) => {
                            const lbl = row.claim.evidence_labels?.[eIdx];
                            return (
                              <span
                                key={eIdx}
                                title={ev}
                                className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-indigo-50 dark:bg-indigo-950/50 text-indigo-700 dark:text-indigo-300 border border-indigo-200/80 dark:border-indigo-800/70"
                              >
                                {lbl ? `${lbl} (${ev})` : ev}
                              </span>
                            );
                          })}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/80 flex items-start gap-2 text-xs text-slate-600 dark:text-slate-400">
                <ShieldAlert className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
                <span>{daily.disclaimer}</span>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
