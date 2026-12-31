/**
 * Printable A4 Life Report page for a birth profile (/profiles/:id/report).
 * Reuses existing endpoints and NEVER triggers a new LLM call (only reads
 * a cached AI reading if one already exists in the current language).
 */
import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, Compass, Printer, ShieldAlert } from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import { profilesApi } from '../../api/profiles.api.ts';
import { NorthIndianChart } from '../../components/chart/NorthIndianChart.tsx';
import {
  formatDegreeDMS,
  getLocalizedNakshatra,
  getPlanetName,
  getSignLabel,
} from '../../lib/astroLocale.ts';
import type { ChartSnapshot, DashaPeriodOut, NatalPanchangOut, PlanetOut } from '../../types/chart.ts';
import type { DoshaBadgeStatus, DoshaEvidenceRow, DoshasResponse } from '../../types/doshas.ts';
import type { ChartReadingResponse } from '../../types/reading.ts';
import type { BirthProfile, LanguageCode } from '../../types/user.ts';

const PLANET_DISPLAY_ORDER = [
  'Sun',
  'Moon',
  'Mars',
  'Mercury',
  'Jupiter',
  'Venus',
  'Saturn',
  'Rahu',
  'Ketu',
];

function normLang(lang: string): LanguageCode {
  if (lang.startsWith('gu')) return 'gu';
  if (lang.startsWith('hi')) return 'hi';
  return 'en';
}

function getTodayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function cssStringEscape(value: string): string {
  return value.replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\r?\n/g, ' ');
}

function doshaBadgeClass(status: DoshaBadgeStatus): string {
  switch (status) {
    case 'not_present':
      return 'bg-emerald-100 text-emerald-800 border border-emerald-300';
    case 'cancelled':
      return 'bg-sky-100 text-sky-800 border border-sky-300';
    case 'partial':
      return 'bg-amber-100 text-amber-900 border border-amber-300';
    case 'present':
      return 'bg-indigo-100 text-indigo-900 border border-indigo-300';
  }
}

export const LifeReportPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t, i18n } = useTranslation();
  const lang = normLang(i18n.language);
  const reportDate = getTodayIso();

  const [profile, setProfile] = useState<BirthProfile | null>(null);
  const [snapshot, setSnapshot] = useState<ChartSnapshot | null>(null);
  const [doshas, setDoshas] = useState<DoshasResponse | null>(null);
  const [reading, setReading] = useState<ChartReadingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      profilesApi.get(id),
      chartsApi.computeForProfile(id),
      chartsApi.computeDoshas(id).catch(() => null),
      chartsApi.getCachedReading(id, { language: lang, focus: 'general' }).catch(() => undefined),
    ])
      .then(([prof, snap, doshaResp, cachedReading]) => {
        if (cancelled) return;
        setProfile(prof);
        setSnapshot(snap);
        setDoshas(doshaResp);
        setReading(cachedReading ?? null);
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
  }, [id, lang, t]);

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto p-8 space-y-4 animate-pulse">
        <div className="h-12 rounded-xl bg-slate-200 dark:bg-slate-800/70" />
        <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        <div className="h-64 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
      </div>
    );
  }

  if (error || !profile || !snapshot) {
    return (
      <div className="max-w-4xl mx-auto space-y-4 p-6">
        <Link
          to={id ? `/profiles/${id}/chart` : '/dashboard'}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('report_back_to_chart')}
        </Link>
        <div className="p-6 rounded-2xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
          {error || t('error_generic')}
        </div>
      </div>
    );
  }

  const chart = snapshot.chart_data;
  const orderedPlanets: PlanetOut[] = PLANET_DISPLAY_ORDER.map(
    (name) => chart.planets[name]
  ).filter((p): p is PlanetOut => Boolean(p));

  const d9Chart = chart.vargas?.D9;
  const d9PlanetsMap: Record<string, PlanetOut> = d9Chart
    ? Object.fromEntries(
        PLANET_DISPLAY_ORDER.map((pname) => {
          const body = d9Chart.bodies[pname];
          const base = chart.planets[pname];
          if (!body || !base) return null;
          return [
            pname,
            {
              ...base,
              sign_index: body.sign_index,
              sign: body.sign,
              sign_sa: body.sign_sa,
              house: body.house,
            },
          ];
        }).filter((entry): entry is [string, PlanetOut] => entry !== null)
      )
    : {};

  const ayanamsaRaw = String(chart.settings?.ayanamsa || 'lahiri');
  const ayanamsaLabel = ayanamsaRaw.charAt(0).toUpperCase() + ayanamsaRaw.slice(1);
  const houseSysRaw = String(chart.settings?.house_system || 'whole_sign');
  const houseSysLabel = t(`report_house_system_${houseSysRaw}`, {
    defaultValue: houseSysRaw.replace(/_/g, ' '),
  });

  const isSamePeriod = (a: DashaPeriodOut, b: DashaPeriodOut | null) =>
    Boolean(b && a.lord === b.lord && a.start === b.start && a.end === b.end);

  const printDisclaimer = cssStringEscape(t('footer_disclaimer'));
  const printRightMeta = cssStringEscape(`${t('report_generated_on')}: ${reportDate} · ${t('report_page_label')} `);

  const renderEvidenceTable = (rows: DoshaEvidenceRow[], houseLabelKey = 'chart_house') => (
    <table className="w-full text-left border-collapse text-xs border border-slate-300 mt-2">
      <thead>
        <tr className="bg-slate-100 text-slate-700 font-semibold border-b border-slate-300">
          <th className="py-1.5 px-2.5">{t('chart_planet')}</th>
          <th className="py-1.5 px-2.5">{t('chart_sign')}</th>
          <th className="py-1.5 px-2.5 text-center">{t(houseLabelKey)}</th>
        </tr>
      </thead>
      <tbody className="divide-y divide-slate-200">
        {rows.map((row, idx) => (
          <tr key={`${row.planet}-${idx}`}>
            <td className="py-1.5 px-2.5 font-medium text-slate-900">
              {getPlanetName(row.planet, lang)}
            </td>
            <td className="py-1.5 px-2.5 text-slate-700">
              {row.sign_index + 1}. {getSignLabel(row.sign_index, lang)}
            </td>
            <td className="py-1.5 px-2.5 text-center font-mono text-slate-700">
              {row.house}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );

  const localizedVara = (np: NatalPanchangOut) => {
    const v = np.at_sunrise.vara_at_sunrise;
    if (lang === 'gu' && v.gu) return v.gu;
    if (lang === 'hi' && v.hi) return v.hi;
    return v.en;
  };

  const localizedBirthNak = (np: NatalPanchangOut) => {
    const b = np.at_birth;
    if (lang === 'gu' && b.moon_nakshatra_gu) return b.moon_nakshatra_gu;
    if (lang === 'hi' && b.moon_nakshatra_hi) return b.moon_nakshatra_hi;
    return b.moon_nakshatra;
  };

  const natalPanchang = chart.natal_panchang ?? null;

  return (
    <div className="report-root max-w-4xl mx-auto space-y-6">
      {/* Dynamic print CSS for localized disclaimer, report date, and page numbers on every A4 page */}
      <style media="print">{`
        @page {
          size: A4;
          margin: 15mm 15mm 22mm 15mm;
          @bottom-left {
            content: "${printDisclaimer}";
            font-size: 7.5pt;
            color: #475569;
            max-width: 65%;
            vertical-align: top;
            padding-top: 4mm;
            border-top: 0.5pt solid #cbd5e1;
          }
          @bottom-right {
            content: "${printRightMeta}" counter(page) " / " counter(pages);
            font-size: 7.5pt;
            color: #475569;
            white-space: nowrap;
            vertical-align: top;
            padding-top: 4mm;
            border-top: 0.5pt solid #cbd5e1;
          }
        }
      `}</style>

      {/* Screen-only Toolbar */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3 p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
        <Link
          to={`/profiles/${profile.id}/chart`}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('report_back_to_chart')}
        </Link>
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold shadow-sm transition-colors"
        >
          <Printer className="w-4 h-4" />
          {t('report_save_pdf')}
        </button>
      </div>

      {/* Report Paper Surface (always light & high-contrast) */}
      <div className="bg-white text-slate-900 rounded-2xl border border-slate-200 shadow-sm p-8 sm:p-10 print:p-0 print:border-0 print:shadow-none print:rounded-none space-y-10">
        {/* 1. COVER */}
        <section className="report-section min-h-[540px] print:min-h-[245mm] flex flex-col justify-between border border-slate-200 print:border-slate-300 rounded-2xl p-8 sm:p-12 bg-slate-50/40 print:bg-white">
          <div className="flex items-center justify-between border-b border-slate-200 pb-5">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-indigo-600 text-white">
                <Compass className="w-5 h-5" />
              </div>
              <span className="font-bold text-lg tracking-tight text-slate-900">
                {t('app_title')}
              </span>
            </div>
            <span className="text-xs font-mono text-slate-500">
              {t('report_generated_on')}: {reportDate}
            </span>
          </div>

          <div className="py-12 space-y-4 text-center">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-indigo-700">
              {t('report_title')}
            </p>
            <h1 className="text-4xl font-extrabold text-slate-900 tracking-tight">
              {profile.name}
            </h1>
            <p className="text-sm text-slate-600 max-w-lg mx-auto">
              {t('report_subtitle')}
            </p>
          </div>

          <div className="space-y-6">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 border-t border-b border-slate-200 py-5 text-sm">
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('form_date')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">{profile.date}</div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('form_time')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">{profile.time}</div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('form_timezone')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">{profile.timezone}</div>
              </div>
              <div className="col-span-2 sm:col-span-3">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('form_place')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">{profile.place_name}</div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('report_cover_ayanamsha')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">
                  {ayanamsaLabel} ({chart.ayanamsa_value.toFixed(4)}°)
                </div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('report_cover_house_system')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">{houseSysLabel}</div>
              </div>
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('chart_ascendant')}
                </div>
                <div className="mt-1 font-semibold text-slate-900">
                  {chart.ascendant.sign_index + 1}. {getSignLabel(chart.ascendant.sign_index, lang)}
                </div>
              </div>
            </div>

            <p className="text-[11px] text-slate-500 text-center">
              {t('footer_disclaimer')}
            </p>
          </div>
        </section>

        {/* 2. D1 & D9 CHARTS */}
        <section className="report-section report-page-break space-y-5">
          <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
            {t('report_section_charts')}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 print:grid-cols-2 gap-6 items-start">
            <div className="report-card border border-slate-200 rounded-xl p-4 space-y-3">
              <div className="text-center">
                <h3 className="text-sm font-bold text-slate-900">{t('report_d1_title')}</h3>
                <p className="text-xs text-slate-600">
                  {t('chart_ascendant')}: {chart.ascendant.sign_index + 1}.{' '}
                  {getSignLabel(chart.ascendant.sign_index, lang)} ·{' '}
                  {formatDegreeDMS(chart.ascendant.deg_in_sign)}
                </p>
              </div>
              <div className="report-chart-box rounded-xl">
                <NorthIndianChart
                  houses={chart.houses}
                  planets={chart.planets}
                  selectedHouse={null}
                />
              </div>
            </div>

            {d9Chart && (
              <div className="report-card border border-slate-200 rounded-xl p-4 space-y-3">
                <div className="text-center">
                  <h3 className="text-sm font-bold text-slate-900">{t('report_d9_title')}</h3>
                  <p className="text-xs text-slate-600">
                    {t('chart_ascendant')}: {d9Chart.ascendant_sign_index + 1}.{' '}
                    {getSignLabel(d9Chart.ascendant_sign_index, lang)}
                  </p>
                </div>
                <div className="report-chart-box rounded-xl">
                  <NorthIndianChart
                    houses={d9Chart.houses}
                    planets={d9PlanetsMap}
                    selectedHouse={null}
                  />
                </div>
              </div>
            )}
          </div>
        </section>

        {/* 3. PLANET TABLE */}
        <section className="report-section report-page-break space-y-4">
          <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
            {t('report_section_planets')}
          </h2>

          <div className="overflow-x-auto rounded-xl border border-slate-300">
            <table className="w-full text-left border-collapse text-xs sm:text-sm">
              <thead>
                <tr className="bg-slate-100 text-slate-700 text-[11px] font-semibold uppercase tracking-wide border-b border-slate-300">
                  <th className="py-2.5 px-3">{t('chart_planet')}</th>
                  <th className="py-2.5 px-3">{t('chart_sign')}</th>
                  <th className="py-2.5 px-3">{t('chart_degree')}</th>
                  <th className="py-2.5 px-3">{t('chart_nakshatra')}</th>
                  <th className="py-2.5 px-3 text-center">{t('chart_pada')}</th>
                  <th className="py-2.5 px-3 text-center">{t('chart_house')}</th>
                  <th className="py-2.5 px-3">{t('chart_dignity')}</th>
                  <th className="py-2.5 px-3 text-center">{t('report_combust_col')}</th>
                  <th className="py-2.5 px-3 text-center">{t('chart_retrograde')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {orderedPlanets.map((p) => (
                  <tr key={p.name}>
                    <td className="py-2 px-3 font-semibold text-slate-900">
                      {getPlanetName(p.name, lang)}
                    </td>
                    <td className="py-2 px-3 text-slate-800">
                      {p.sign_index + 1}. {getSignLabel(p.sign_index, lang)}
                    </td>
                    <td className="py-2 px-3 font-mono text-xs text-slate-700">
                      {formatDegreeDMS(p.deg_in_sign)}
                    </td>
                    <td className="py-2 px-3 text-slate-800">
                      {getLocalizedNakshatra(p, lang)}
                    </td>
                    <td className="py-2 px-3 text-center font-mono text-slate-700">
                      {p.pada}
                    </td>
                    <td className="py-2 px-3 text-center font-mono text-slate-700">
                      {p.house}
                    </td>
                    <td className="py-2 px-3 text-slate-700">
                      {p.dignity ? t(`dignity_${p.dignity}`, { defaultValue: p.dignity }) : '—'}
                    </td>
                    <td className="py-2 px-3 text-center text-slate-700">
                      {p.combust ? t('report_combust_yes') : '—'}
                    </td>
                    <td className="py-2 px-3 text-center text-slate-700">
                      {p.retrograde ? t('chart_retro_yes') : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* 4. VIMSHOTTARI DASHA */}
        <section className="report-section report-page-break space-y-5">
          <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
            {t('report_section_dasha')}
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 print:grid-cols-2 gap-4">
            {chart.dasha.current_mahadasha && (
              <div className="report-card p-4 rounded-xl bg-indigo-50 border border-indigo-200">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-indigo-700">
                  {t('report_current_maha')}
                </div>
                <div className="mt-1 text-lg font-bold text-slate-900">
                  {getPlanetName(chart.dasha.current_mahadasha.lord, lang)}
                </div>
                <div className="text-xs font-mono text-slate-700 mt-0.5">
                  {chart.dasha.current_mahadasha.start} → {chart.dasha.current_mahadasha.end} (
                  {chart.dasha.current_mahadasha.years.toFixed(2)} {t('dasha_years')})
                </div>
              </div>
            )}

            {chart.dasha.current_antardasha && (
              <div className="report-card p-4 rounded-xl bg-amber-50 border border-amber-200">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-amber-800">
                  {t('report_current_antar')}
                </div>
                <div className="mt-1 text-lg font-bold text-slate-900">
                  {chart.dasha.current_mahadasha
                    ? `${getPlanetName(chart.dasha.current_mahadasha.lord, lang)} / `
                    : ''}
                  {getPlanetName(chart.dasha.current_antardasha.lord, lang)}
                </div>
                <div className="text-xs font-mono text-slate-700 mt-0.5">
                  {chart.dasha.current_antardasha.start} → {chart.dasha.current_antardasha.end} (
                  {chart.dasha.current_antardasha.years.toFixed(2)} {t('dasha_years')})
                </div>
              </div>
            )}
          </div>

          <div className="overflow-x-auto rounded-xl border border-slate-300">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-100 text-slate-700 text-xs font-semibold uppercase tracking-wide border-b border-slate-300">
                  <th className="py-2.5 px-4">{t('dasha_mahadasha')}</th>
                  <th className="py-2.5 px-4">{t('dasha_period')}</th>
                  <th className="py-2.5 px-4 text-right">{t('dasha_duration')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {chart.dasha.mahadashas.map((maha) => {
                  const isCurrent = isSamePeriod(maha, chart.dasha.current_mahadasha);
                  return (
                    <tr
                      key={`${maha.lord}-${maha.start}`}
                      className={isCurrent ? 'bg-indigo-50 font-semibold' : ''}
                    >
                      <td className="py-2.5 px-4 text-slate-900">
                        {getPlanetName(maha.lord, lang)}
                        {isCurrent && (
                          <span className="ml-2 px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-600 text-white">
                            {t('dasha_current')}
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-4 font-mono text-xs text-slate-700">
                        {maha.start} → {maha.end}
                      </td>
                      <td className="py-2.5 px-4 text-right text-slate-700">
                        {maha.years.toFixed(2)} {t('dasha_years')}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        {/* 5. DOSHAS */}
        {doshas && (
          <section className="report-section report-page-break space-y-5">
            <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
              {t('report_section_doshas')}
            </h2>

            <div className="space-y-4">
              {/* Mangal */}
              <div className="report-card border border-slate-300 rounded-xl p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{t('dosha_mangal_title')}</h3>
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${doshaBadgeClass(doshas.mangal.status)}`}>
                    {t(`dosha_status_${doshas.mangal.status}`)}
                  </span>
                </div>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {t(`dosha_mangal_desc_${doshas.mangal.status}`)}
                </p>
                {renderEvidenceTable(doshas.mangal.evidence)}
              </div>

              {/* Kaal Sarp */}
              <div className="report-card border border-slate-300 rounded-xl p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">
                    {t('dosha_kaal_sarp_title')}
                    {doshas.kaal_sarp.kaal_sarp_type
                      ? ` — ${t(`dosha_ks_type_${doshas.kaal_sarp.kaal_sarp_type.toLowerCase()}`, {
                          defaultValue: doshas.kaal_sarp.kaal_sarp_type,
                        })}`
                      : ''}
                  </h3>
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${doshaBadgeClass(doshas.kaal_sarp.status)}`}>
                    {t(`dosha_status_${doshas.kaal_sarp.status}`)}
                  </span>
                </div>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {t(`dosha_kaal_sarp_desc_${doshas.kaal_sarp.status}`)}
                </p>
                {renderEvidenceTable(doshas.kaal_sarp.evidence)}
              </div>

              {/* Sade Sati / Dhaiya */}
              <div className="report-card border border-slate-300 rounded-xl p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{t('dosha_sade_sati_title')}</h3>
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${doshaBadgeClass(doshas.sade_sati.status)}`}>
                    {t(`dosha_status_${doshas.sade_sati.status}`)}
                  </span>
                </div>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {doshas.sade_sati.sade_sati_active && doshas.sade_sati.sade_sati_phase
                    ? t(`dosha_sade_sati_desc_${doshas.sade_sati.sade_sati_phase}`)
                    : doshas.sade_sati.dhaiya_active
                      ? t('dosha_dhaiya_desc')
                      : t('dosha_sade_sati_desc_none')}
                </p>
                {renderEvidenceTable(doshas.sade_sati.evidence, 'dosha_house_ref')}
              </div>
            </div>
          </section>
        )}

        {/* 6. PANCHANG AT BIRTH */}
        <section className="report-section report-page-break space-y-4">
          <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
            {t('report_section_panchang')}
          </h2>

          {natalPanchang ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 print:grid-cols-2 gap-4 text-sm">
              <div className="report-card p-4 rounded-xl border border-slate-300">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('panchang_tithi')}
                </div>
                <div className="mt-1 font-bold text-slate-900">{natalPanchang.at_birth.tithi_name}</div>
              </div>
              <div className="report-card p-4 rounded-xl border border-slate-300">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('panchang_vara')}
                </div>
                <div className="mt-1 font-bold text-slate-900">{localizedVara(natalPanchang)}</div>
              </div>
              <div className="report-card p-4 rounded-xl border border-slate-300">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('panchang_nakshatra')}
                </div>
                <div className="mt-1 font-bold text-slate-900">
                  {localizedBirthNak(natalPanchang)} ({t('chart_pada')} {natalPanchang.at_birth.moon_pada})
                </div>
              </div>
              <div className="report-card p-4 rounded-xl border border-slate-300">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('panchang_yoga')}
                </div>
                <div className="mt-1 font-bold text-slate-900">{natalPanchang.at_birth.yoga_name}</div>
              </div>
              <div className="report-card p-4 rounded-xl border border-slate-300">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  {t('panchang_karana')}
                </div>
                <div className="mt-1 font-bold text-slate-900">{natalPanchang.at_birth.karana_name}</div>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-600">{t('report_panchang_unavailable')}</p>
          )}
        </section>

        {/* 7. AI READING (only if already cached in the current language) */}
        {reading ? (
          <section className="report-section report-page-break space-y-4">
            <h2 className="text-xl font-bold text-slate-900 border-b-2 border-indigo-600 pb-2">
              {t('report_section_reading')}
            </h2>

            <div className="space-y-4 text-sm text-slate-800 leading-relaxed">
              <div className="report-card p-4 rounded-xl bg-indigo-50 border border-indigo-200">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-indigo-700 mb-1">
                  {t('reading_summary')}
                </div>
                <p>{reading.summary.text}</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 print:grid-cols-2 gap-4">
                <div className="report-card p-4 rounded-xl border border-slate-300">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-600 mb-1">
                    {t('reading_personality')}
                  </div>
                  <p>{reading.personality.text}</p>
                </div>
                <div className="report-card p-4 rounded-xl border border-slate-300">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-600 mb-1">
                    {t('reading_current_period')}
                  </div>
                  <p>{reading.current_period.text}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="report-card p-4 rounded-xl border border-emerald-200 bg-emerald-50/50">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-emerald-800 mb-1.5">
                    {t('reading_strengths')}
                  </div>
                  <ul className="list-disc list-inside space-y-1 text-xs">
                    {reading.strengths.map((c, i) => (
                      <li key={i}>{c.text}</li>
                    ))}
                  </ul>
                </div>
                <div className="report-card p-4 rounded-xl border border-amber-200 bg-amber-50/50">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-amber-800 mb-1.5">
                    {t('reading_challenges')}
                  </div>
                  <ul className="list-disc list-inside space-y-1 text-xs">
                    {reading.challenges.map((c, i) => (
                      <li key={i}>{c.text}</li>
                    ))}
                  </ul>
                </div>
                <div className="report-card p-4 rounded-xl border border-sky-200 bg-sky-50/50">
                  <div className="text-[11px] font-semibold uppercase tracking-wide text-sky-800 mb-1.5">
                    {t('reading_suggestions')}
                  </div>
                  <ul className="list-disc list-inside space-y-1 text-xs">
                    {reading.suggestions.map((c, i) => (
                      <li key={i}>{c.text}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </section>
        ) : (
          <div className="no-print p-4 rounded-xl bg-slate-50 border border-dashed border-slate-300 text-xs text-slate-600">
            {t('report_reading_not_available')}
          </div>
        )}

        {/* Screen Disclaimer Footer (print uses @page bottom margin on every page) */}
        <div className="print:hidden p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-start gap-2.5 text-xs text-slate-600">
          <ShieldAlert className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold text-slate-700 mr-1">
              {t('reading_disclaimer_label')}:
            </span>
            {t('footer_disclaimer')}
          </div>
        </div>
      </div>
    </div>
  );
};
