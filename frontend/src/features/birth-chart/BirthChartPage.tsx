/**
 * Birth Chart view page component.
 * Displays North Indian D1 SVG, planets table, and expandable Vimshottari dasha table.
 */
import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, ArrowLeft, Calendar, Clock, MapPin } from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import { profilesApi } from '../../api/profiles.api.ts';
import { NorthIndianChart } from '../../components/chart/NorthIndianChart.tsx';
import {
  formatDegreeDMS,
  getLocalizedNakshatra,
  getPlanetName,
  getSignLabel,
} from '../../lib/astroLocale.ts';
import type { ChartSnapshot, PlanetOut } from '../../types/chart.ts';
import type { BirthProfile } from '../../types/user.ts';
import { DashaTable } from './DashaTable.tsx';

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

export const BirthChartPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const [profile, setProfile] = useState<BirthProfile | null>(null);
  const [snapshot, setSnapshot] = useState<ChartSnapshot | null>(null);
  const [selectedHouse, setSelectedHouse] = useState<number>(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([profilesApi.get(id), chartsApi.computeForProfile(id)])
      .then(([prof, snap]) => {
        if (!cancelled) {
          setProfile(prof);
          setSnapshot(snap);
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
  }, [id, t]);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-24 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 h-96 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
          <div className="lg:col-span-7 h-96 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
        </div>
      </div>
    );
  }

  if (error || !snapshot) {
    return (
      <div className="space-y-4">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('chart_back')}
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

  const selectedHouseObj = chart.houses.find((h) => h.house === selectedHouse);
  const planetsInSelectedHouse = orderedPlanets.filter(
    (p) => p.house === selectedHouse
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('chart_back')}
        </Link>
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800">
            {t('chart_meta_engine')}: v{snapshot.engine_version}
          </span>
          <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800">
            {t('chart_meta_ayanamsa')}: {chart.ayanamsa_value.toFixed(4)}°
          </span>
          <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800">
            {t('chart_meta_utc')}: {chart.utc_offset_used}
          </span>
        </div>
      </div>

      {/* Profile Header */}
      {profile && (
        <div className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
              {profile.name} — {t('chart_title')}
            </h1>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 mt-2 text-xs sm:text-sm text-slate-600 dark:text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <Calendar className="w-4 h-4 text-indigo-500" />
                {profile.date}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Clock className="w-4 h-4 text-indigo-500" />
                {profile.time}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-4 h-4 text-amber-500" />
                {profile.place_name} ({profile.timezone})
              </span>
            </div>
          </div>

          <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 text-xs space-y-1 shrink-0">
            <div className="font-semibold text-amber-800 dark:text-amber-300">
              {t('chart_ascendant')}
            </div>
            <div className="text-sm font-bold text-slate-900 dark:text-white">
              {chart.ascendant.sign_index + 1}.{' '}
              {getSignLabel(chart.ascendant.sign_index, lang)} ·{' '}
              {formatDegreeDMS(chart.ascendant.deg_in_sign)}
            </div>
            <div className="text-slate-600 dark:text-slate-400">
              {getLocalizedNakshatra(chart.ascendant, lang)} ({t('chart_pada')}{' '}
              {chart.ascendant.pada})
            </div>
          </div>
        </div>
      )}

      {/* Warnings */}
      {chart.warnings && chart.warnings.length > 0 && (
        <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-900 dark:text-amber-200 text-xs sm:text-sm space-y-1">
          <div className="font-semibold flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4" />
            {t('chart_warnings')}
          </div>
          <ul className="list-disc list-inside space-y-0.5">
            {chart.warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* D1 Chart + Planets Table */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-5 p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">
              {t('chart_d1_heading')}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              {t('chart_d1_hint')}
            </p>
          </div>

          <NorthIndianChart
            houses={chart.houses}
            planets={chart.planets}
            selectedHouse={selectedHouse}
            onSelectHouse={setSelectedHouse}
          />

          {selectedHouseObj && (
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 text-xs space-y-1.5">
              <div className="flex items-center justify-between font-semibold text-slate-900 dark:text-white">
                <span>
                  {t('chart_house_detail')}: {t('chart_house')} {selectedHouseObj.house}
                </span>
                <span className="text-amber-600 dark:text-amber-400">
                  {t('chart_sign')} {selectedHouseObj.sign_index + 1} (
                  {getSignLabel(selectedHouseObj.sign_index, lang)})
                </span>
              </div>
              <div className="text-slate-600 dark:text-slate-300">
                {planetsInSelectedHouse.length === 0
                  ? t('chart_no_planets_in_house')
                  : planetsInSelectedHouse
                      .map(
                        (p) =>
                          `${getPlanetName(p.name, lang)}${p.retrograde ? ` (${t('chart_retro_yes')})` : ''}`
                      )
                      .join(', ')}
              </div>
            </div>
          )}
        </div>

        {/* Planets Table */}
        <div className="lg:col-span-7 p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            {t('chart_planets_title')}
          </h2>

          <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-100 dark:bg-slate-800/80 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                  <th className="py-3 px-3.5">{t('chart_planet')}</th>
                  <th className="py-3 px-3.5">{t('chart_sign')}</th>
                  <th className="py-3 px-3.5">{t('chart_degree')}</th>
                  <th className="py-3 px-3.5 text-center">{t('chart_house')}</th>
                  <th className="py-3 px-3.5">{t('chart_nakshatra')}</th>
                  <th className="py-3 px-3.5 text-center">{t('chart_pada')}</th>
                  <th className="py-3 px-3.5 text-center">{t('chart_retrograde')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {orderedPlanets.map((p) => (
                  <tr
                    key={p.name}
                    className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
                  >
                    <td className="py-2.5 px-3.5 font-semibold text-slate-900 dark:text-white">
                      {getPlanetName(p.name, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 text-slate-700 dark:text-slate-200">
                      <span className="font-mono text-xs text-amber-600 dark:text-amber-400 mr-1.5">
                        {p.sign_index + 1}
                      </span>
                      {getSignLabel(p.sign_index, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 font-mono text-xs text-slate-600 dark:text-slate-300">
                      {formatDegreeDMS(p.deg_in_sign)}
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono text-xs text-slate-700 dark:text-slate-200">
                      {p.house}
                    </td>
                    <td className="py-2.5 px-3.5 text-slate-700 dark:text-slate-200">
                      {getLocalizedNakshatra(p, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono text-xs text-slate-700 dark:text-slate-200">
                      {p.pada}
                    </td>
                    <td className="py-2.5 px-3.5 text-center">
                      {p.retrograde ? (
                        <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300">
                          {t('chart_retro_yes')}
                        </span>
                      ) : (
                        <span className="text-xs text-slate-400 dark:text-slate-500">
                          —
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Vimshottari Dasha Table */}
      <DashaTable dasha={chart.dasha} />
    </div>
  );
};
