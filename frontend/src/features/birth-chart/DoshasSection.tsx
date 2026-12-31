/**
 * Doshas view section displaying Mangal Dosha, Kaal Sarp Dosha, and
 * Sade Sati + Shani Dhaiya with calm, hedged descriptions, evidence rows,
 * a birth-to-age-90 Sade Sati timeline bar with "Today" marked, and disclaimer.
 */
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  Calendar,
  Compass,
  Flame,
  Hourglass,
  Orbit,
  RotateCcw,
  ShieldAlert,
} from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import { getPlanetName, getSignLabel } from '../../lib/astroLocale.ts';
import type {
  DoshaBadgeStatus,
  DoshaEvidenceRow,
  DoshasResponse,
  SadeSatiPhaseInterval,
} from '../../types/doshas.ts';

interface DoshasSectionProps {
  profileId: string;
}

function getTodayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function badgeClass(status: DoshaBadgeStatus): string {
  switch (status) {
    case 'not_present':
      return 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/60';
    case 'cancelled':
      return 'bg-sky-100 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300 border border-sky-200 dark:border-sky-800/60';
    case 'partial':
      return 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800/60';
    case 'present':
      return 'bg-indigo-100 dark:bg-indigo-950/60 text-indigo-800 dark:text-indigo-200 border border-indigo-200 dark:border-indigo-800/60';
  }
}

function phaseSegmentClass(phase: SadeSatiPhaseInterval['phase'], isReentry: boolean): string {
  const border = isReentry ? 'ring-1 ring-inset ring-white/80 dark:ring-slate-900/80 opacity-90' : '';
  switch (phase) {
    case 'rising':
      return `bg-sky-500 dark:bg-sky-400 ${border}`;
    case 'peak':
      return `bg-amber-500 dark:bg-amber-400 ${border}`;
    case 'setting':
      return `bg-indigo-500 dark:bg-indigo-400 ${border}`;
  }
}

function toMs(isoDate: string): number {
  return new Date(`${isoDate}T12:00:00Z`).getTime();
}

export const DoshasSection: React.FC<DoshasSectionProps> = ({ profileId }) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const todayIso = getTodayIso();

  const [evalDate, setEvalDate] = useState<string>(todayIso);
  const [data, setData] = useState<DoshasResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!profileId) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    chartsApi
      .computeDoshas(profileId, evalDate)
      .then((res) => {
        if (!cancelled) {
          setData(res);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : t('error_generic'));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [profileId, evalDate, t]);

  const renderEvidenceTable = (
    rows: DoshaEvidenceRow[],
    houseLabelKey: string = 'chart_house'
  ) => (
    <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
      <table className="w-full text-left border-collapse text-xs">
        <thead>
          <tr className="bg-slate-100 dark:bg-slate-800/80 text-[11px] font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
            <th className="py-2 px-3">{t('chart_planet')}</th>
            <th className="py-2 px-3">{t('chart_sign')}</th>
            <th className="py-2 px-3 text-center">{t(houseLabelKey)}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
          {rows.map((row, idx) => (
            <tr key={`${row.planet}-${idx}`} className="bg-white dark:bg-slate-900">
              <td className="py-2 px-3 font-semibold text-slate-900 dark:text-white">
                {getPlanetName(row.planet, lang)}
              </td>
              <td className="py-2 px-3 text-slate-700 dark:text-slate-200">
                <span className="font-mono text-[11px] text-amber-600 dark:text-amber-400 mr-1">
                  {row.sign_index + 1}.
                </span>
                {getSignLabel(row.sign_index, lang)}
              </td>
              <td className="py-2 px-3 text-center font-mono text-slate-700 dark:text-slate-200">
                {row.house}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );

  if (loading && !data) {
    return (
      <div className="space-y-5 animate-pulse" aria-busy="true">
        <div className="h-16 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-80 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
          <div className="h-80 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        </div>
        <div className="h-80 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="p-5 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-start gap-2.5 text-sm text-rose-700 dark:text-rose-300">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold">{t('doshas_error_title')}</div>
            <p className="text-xs mt-0.5 opacity-90">{error}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setEvalDate((d) => d)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          {t('reading_retry')}
        </button>
      </div>
    );
  }

  if (!data) return null;

  const { mangal, kaal_sarp: kaalSarp, sade_sati: sadeSati } = data;

  // Timeline bar geometry
  const tlStartMs = toMs(sadeSati.timeline_start_date);
  const tlEndMs = toMs(sadeSati.timeline_end_date);
  const tlSpanMs = Math.max(1, tlEndMs - tlStartMs);
  const todayMs = toMs(todayIso);
  const todayPct = ((todayMs - tlStartMs) / tlSpanMs) * 100;
  const todayInRange = todayPct >= 0 && todayPct <= 100;
  const evalMs = toMs(sadeSati.evaluation_date);
  const evalPct = ((evalMs - tlStartMs) / tlSpanMs) * 100;
  const showEvalMarker =
    sadeSati.evaluation_date !== todayIso && evalPct >= 0 && evalPct <= 100;

  const sadeSatiExplanation = sadeSati.sade_sati_active
    ? t(`dosha_sade_sati_desc_${sadeSati.sade_sati_phase}`)
    : sadeSati.dhaiya_active
      ? t('dosha_dhaiya_desc')
      : t('dosha_sade_sati_desc_none');

  const kaalSarpTypeKey = kaalSarp.kaal_sarp_type
    ? `dosha_ks_type_${kaalSarp.kaal_sarp_type.toLowerCase()}`
    : '';

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="p-4 sm:p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {t('doshas_title')}
            </h2>
            {data.cached && (
              <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                {t('reading_cached')}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            {t('doshas_subtitle')}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label
            htmlFor="dosha-eval-date"
            className="inline-flex items-center gap-1.5 font-medium text-slate-600 dark:text-slate-300"
          >
            <Calendar className="w-4 h-4 text-indigo-500" />
            {t('dosha_eval_date')}:
          </label>
          <input
            id="dosha-eval-date"
            type="date"
            value={evalDate}
            onChange={(e) => {
              if (e.target.value) setEvalDate(e.target.value);
            }}
            className="px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs font-medium"
          />
          {evalDate !== todayIso && (
            <button
              type="button"
              onClick={() => setEvalDate(todayIso)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 font-medium"
            >
              {t('dosha_today')}
            </button>
          )}
        </div>
      </div>

      {/* Three Cards Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Card 1: Mangal Dosha */}
        <article className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <Flame className="w-5 h-5 text-amber-500 shrink-0" />
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {t('dosha_mangal_title')}
                </h3>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  {t('dosha_mangal_method_hint')}
                </p>
              </div>
            </div>
            <span
              className={`px-2.5 py-1 rounded-full text-xs font-semibold ${badgeClass(mangal.status)}`}
            >
              {t(`dosha_status_${mangal.status}`)}
            </span>
          </div>

          <p className="text-xs sm:text-sm leading-relaxed text-slate-700 dark:text-slate-200">
            {t(`dosha_mangal_desc_${mangal.status}`)}
          </p>

          {/* Reference Check Table */}
          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-800/60 text-left text-[11px] text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                  <th className="py-2 px-3 font-medium">{t('match_ref_chart')}</th>
                  <th className="py-2 px-3 font-medium">{t('chart_sign')}</th>
                  <th className="py-2 px-3 font-medium text-center">{t('match_mars_house')}</th>
                  <th className="py-2 px-3 font-medium text-right">{t('match_status')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/70 dark:divide-slate-800">
                {(['lagna', 'moon', 'venus'] as const).map((refKey) => {
                  const ref = mangal.references[refKey];
                  return (
                    <tr key={refKey}>
                      <td className="py-2 px-3 font-medium text-slate-800 dark:text-slate-200">
                        {t(`match_ref_${refKey}`)}
                      </td>
                      <td className="py-2 px-3 text-slate-600 dark:text-slate-300">
                        {getSignLabel(ref.reference_sign_index, lang)}
                      </td>
                      <td className="py-2 px-3 text-center font-mono text-slate-700 dark:text-slate-200">
                        {ref.house}
                      </td>
                      <td className="py-2 px-3 text-right">
                        <span
                          className={`inline-block px-2 py-0.5 rounded text-[11px] font-medium ${
                            ref.is_manglik
                              ? 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300'
                              : 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300'
                          }`}
                        >
                          {ref.is_manglik ? t('dosha_ref_noted') : t('match_clear')}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {mangal.cancellation_notes.length > 0 && (
            <div className="p-3 rounded-xl bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800/70 text-xs text-sky-900 dark:text-sky-200 space-y-1">
              <p className="font-semibold">{t('match_cancellation_notes')}</p>
              <ul className="list-disc pl-4 space-y-0.5">
                {mangal.cancellation_notes.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="space-y-1.5">
            <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              {t('dosha_evidence_title')}
            </h4>
            {renderEvidenceTable(mangal.evidence)}
          </div>
        </article>

        {/* Card 2: Kaal Sarp Dosha */}
        <article className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <Compass className="w-5 h-5 text-indigo-500 shrink-0" />
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {t('dosha_kaal_sarp_title')}
                </h3>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  {t('dosha_kaal_sarp_subtitle')}
                </p>
              </div>
            </div>
            <span
              className={`px-2.5 py-1 rounded-full text-xs font-semibold ${badgeClass(kaalSarp.status)}`}
            >
              {t(`dosha_status_${kaalSarp.status}`)}
            </span>
          </div>

          <p className="text-xs sm:text-sm leading-relaxed text-slate-700 dark:text-slate-200">
            {t(`dosha_kaal_sarp_desc_${kaalSarp.status}`)}
          </p>

          {kaalSarp.kaal_sarp_type && (
            <div className="p-3 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800/60 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <span className="text-slate-500 dark:text-slate-400 mr-1.5">
                  {t('dosha_kaal_sarp_type_label')}:
                </span>
                <strong className="text-indigo-700 dark:text-indigo-300">
                  {t(kaalSarpTypeKey, { defaultValue: kaalSarp.kaal_sarp_type })}
                </strong>
              </div>
              <span className="text-slate-600 dark:text-slate-300">
                {getPlanetName('Rahu', lang)} — {t('chart_house')} {kaalSarp.rahu_house} ·{' '}
                {t(`dosha_arc_${kaalSarp.arc_direction}`)}
              </span>
            </div>
          )}

          {/* Planets inside vs outside arc */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-1.5">
              <div className="font-semibold text-slate-700 dark:text-slate-200">
                {t('dosha_planets_inside')} ({kaalSarp.planets_inside_arc.length}/7)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {kaalSarp.planets_inside_arc.length === 0 ? (
                  <span className="text-slate-400">—</span>
                ) : (
                  kaalSarp.planets_inside_arc.map((p) => (
                    <span
                      key={p}
                      className="px-2 py-0.5 rounded-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 font-medium"
                    >
                      {getPlanetName(p, lang)}
                    </span>
                  ))
                )}
              </div>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-1.5">
              <div className="font-semibold text-slate-700 dark:text-slate-200">
                {t('dosha_planets_outside')} ({kaalSarp.planets_outside_arc.length}/7)
              </div>
              <div className="flex flex-wrap gap-1.5">
                {kaalSarp.planets_outside_arc.length === 0 ? (
                  <span className="text-slate-400">—</span>
                ) : (
                  kaalSarp.planets_outside_arc.map((p) => (
                    <span
                      key={p}
                      className="px-2 py-0.5 rounded-md bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 font-medium"
                    >
                      {getPlanetName(p, lang)}
                    </span>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="space-y-1.5">
            <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              {t('dosha_evidence_title')}
            </h4>
            {renderEvidenceTable(kaalSarp.evidence)}
          </div>
        </article>
      </div>

      {/* Card 3: Sade Sati & Shani Dhaiya (Full width with Timeline Bar) */}
      <article className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex items-center gap-2">
            <Orbit className="w-5 h-5 text-sky-500 shrink-0" />
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                {t('dosha_sade_sati_title')}
              </h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                {t('dosha_sade_sati_subtitle')}
              </p>
            </div>
          </div>
          <span
            className={`px-2.5 py-1 rounded-full text-xs font-semibold ${badgeClass(sadeSati.status)}`}
          >
            {t(`dosha_status_${sadeSati.status}`)}
          </span>
        </div>

        <p className="text-xs sm:text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          {sadeSatiExplanation}
        </p>

        {/* Active Phase / Transit Summary Pills */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-slate-500 dark:text-slate-400 font-medium">
              {t('dosha_natal_moon')}
            </div>
            <div className="mt-1 font-bold text-slate-900 dark:text-white">
              {sadeSati.natal_moon_sign_index + 1}.{' '}
              {getSignLabel(sadeSati.natal_moon_sign_index, lang)}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-slate-500 dark:text-slate-400 font-medium">
              {t('dosha_transit_saturn')} ({sadeSati.evaluation_date})
            </div>
            <div className="mt-1 font-bold text-slate-900 dark:text-white">
              {sadeSati.saturn_sign_index + 1}.{' '}
              {getSignLabel(sadeSati.saturn_sign_index, lang)} · {sadeSati.saturn_deg_in_sign.toFixed(1)}°
              {sadeSati.saturn_retrograde ? ` (${t('chart_retro_yes')})` : ''}
            </div>
          </div>

          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-slate-500 dark:text-slate-400 font-medium">
              {t('dosha_current_phase')}
            </div>
            <div className="mt-1 font-bold text-slate-900 dark:text-white">
              {sadeSati.sade_sati_active && sadeSati.sade_sati_phase
                ? `${t(`dosha_phase_${sadeSati.sade_sati_phase}`)} (${t('chart_house')} ${sadeSati.saturn_house_from_moon})`
                : sadeSati.dhaiya_active && sadeSati.dhaiya_house
                  ? `${t('dosha_dhaiya_label')} (${t('chart_house')} ${sadeSati.dhaiya_house})`
                  : `${t('dosha_status_not_present')} (${t('chart_house')} ${sadeSati.saturn_house_from_moon})`}
            </div>
          </div>
        </div>

        {/* Sade Sati 90-Year Timeline Bar */}
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/80 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-slate-200">
              <Hourglass className="w-4 h-4 text-indigo-500" />
              {t('dosha_timeline_title')} ({sadeSati.timeline_start_date} – {sadeSati.timeline_end_date})
            </div>
            <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-600 dark:text-slate-300">
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-sm bg-sky-500 inline-block" />
                {t('dosha_phase_rising')}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-sm bg-amber-500 inline-block" />
                {t('dosha_phase_peak')}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-sm bg-indigo-500 inline-block" />
                {t('dosha_phase_setting')}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-0.5 h-3 bg-rose-500 inline-block" />
                {t('dosha_today')}
              </span>
            </div>
          </div>

          {/* Horizontal Bar */}
          <div className="pt-6 pb-2">
            <div className="relative h-7 w-full rounded-lg bg-slate-200 dark:bg-slate-700/80 overflow-visible">
              {sadeSati.cycles.map((cycle) =>
                cycle.phases.map((p, idx) => {
                  const pStart = Math.max(tlStartMs, toMs(p.start_date));
                  const pEnd = Math.min(tlEndMs, toMs(p.end_date));
                  if (pEnd <= pStart) return null;
                  const leftPct = ((pStart - tlStartMs) / tlSpanMs) * 100;
                  const widthPct = Math.max(0.4, ((pEnd - pStart) / tlSpanMs) * 100);
                  return (
                    <div
                      key={`${cycle.cycle_number}-${idx}`}
                      title={`${t(`dosha_phase_${p.phase}`)} · ${getSignLabel(p.saturn_sign_index, lang)} (${p.start_date} → ${p.end_date})${p.is_retrograde_reentry ? ` [${t('dosha_retro_reentry')}]` : ''}`}
                      style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                      className={`absolute top-1 bottom-1 rounded-sm ${phaseSegmentClass(p.phase, p.is_retrograde_reentry)}`}
                    />
                  );
                })
              )}

              {/* Today Marker */}
              {todayInRange && (
                <div
                  style={{ left: `${todayPct}%` }}
                  className="absolute -top-6 -bottom-1 z-10 flex flex-col items-center -translate-x-1/2 pointer-events-none"
                >
                  <span className="px-1.5 py-0.5 rounded bg-rose-600 text-white text-[10px] font-bold shadow-sm whitespace-nowrap">
                    {t('dosha_today')}
                  </span>
                  <div className="w-0.5 flex-1 bg-rose-600" />
                </div>
              )}

              {/* Selected Evaluation Date Marker (when different from today) */}
              {showEvalMarker && (
                <div
                  style={{ left: `${evalPct}%` }}
                  className="absolute top-0 bottom-0 z-10 w-0.5 bg-emerald-500 -translate-x-1/2 pointer-events-none"
                  title={sadeSati.evaluation_date}
                />
              )}
            </div>

            {/* Age Ticks */}
            <div className="flex justify-between text-[10px] font-mono text-slate-500 dark:text-slate-400 mt-1.5">
              <span>0y</span>
              <span>15y</span>
              <span>30y</span>
              <span>45y</span>
              <span>60y</span>
              <span>75y</span>
              <span>90y</span>
            </div>
          </div>

          {/* Cycle Breakdown List */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {sadeSati.cycles.map((cycle) => (
              <div
                key={cycle.cycle_number}
                className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-900 dark:text-white">
                    {t('dosha_cycle_label')} #{cycle.cycle_number}
                  </span>
                  <span className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                    {cycle.start_date} → {cycle.end_date}
                  </span>
                </div>
                <ul className="space-y-1">
                  {cycle.phases.map((p, idx) => (
                    <li
                      key={idx}
                      className="flex items-center justify-between gap-2 text-[11px] text-slate-600 dark:text-slate-300"
                    >
                      <span className="inline-flex items-center gap-1.5 font-medium">
                        <span
                          className={`w-2 h-2 rounded-full ${
                            p.phase === 'rising'
                              ? 'bg-sky-500'
                              : p.phase === 'peak'
                                ? 'bg-amber-500'
                                : 'bg-indigo-500'
                          }`}
                        />
                        {t(`dosha_phase_${p.phase}`)} ({getSignLabel(p.saturn_sign_index, lang)})
                        {p.is_retrograde_reentry && (
                          <span className="px-1 py-0.2 rounded bg-slate-100 dark:bg-slate-800 text-[10px] text-slate-500 dark:text-slate-400">
                            {t('dosha_retro_reentry')}
                          </span>
                        )}
                      </span>
                      <span className="font-mono text-[10px] text-slate-500 dark:text-slate-400 shrink-0">
                        {p.start_date} – {p.end_date}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* Evidence Rows */}
        <div className="space-y-1.5">
          <h4 className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {t('dosha_evidence_title')}
          </h4>
          {renderEvidenceTable(sadeSati.evidence, 'dosha_house_ref')}
        </div>
      </article>

      {/* Standard Disclaimer */}
      <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/80 flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-400">
        <ShieldAlert className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-slate-700 dark:text-slate-300 mr-1">
            {t('reading_disclaimer_label')}:
          </span>
          {t('dosha_disclaimer')}
        </div>
      </div>
    </div>
  );
};
