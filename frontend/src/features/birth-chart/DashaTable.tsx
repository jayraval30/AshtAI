/**
 * Expandable Vimshottari Dasha table with current Mahadasha & Antardasha highlighted.
 */
import React, { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ChevronDown, ChevronRight, Sparkles } from 'lucide-react';
import { getPlanetName } from '../../lib/astroLocale.ts';
import type { DashaPeriodOut, DashaSummaryOut } from '../../types/chart.ts';

interface DashaTableProps {
  dasha: DashaSummaryOut;
}

export const DashaTable: React.FC<DashaTableProps> = ({ dasha }) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const isSamePeriod = (a: DashaPeriodOut, b: DashaPeriodOut | null) =>
    Boolean(b && a.lord === b.lord && a.start === b.start && a.end === b.end);

  const initialExpanded = useMemo(() => {
    const idx = dasha.mahadashas.findIndex((m) =>
      isSamePeriod(m, dasha.current_mahadasha)
    );
    return idx >= 0 ? new Set([idx]) : new Set<number>();
  }, [dasha]);

  const [expandedIndices, setExpandedIndices] = useState<Set<number>>(initialExpanded);

  const toggleRow = (idx: number) => {
    setExpandedIndices((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) {
        next.delete(idx);
      } else {
        next.add(idx);
      }
      return next;
    });
  };

  const getAntardashas = (maha: DashaPeriodOut): DashaPeriodOut[] =>
    (dasha.antardashas || []).filter(
      (ad) => ad.start >= maha.start && ad.end <= maha.end
    );

  return (
    <div className="p-5 sm:p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            {t('dasha_title')}
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            {t('dasha_expand_hint')}
          </p>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
            {t('dasha_moon_nak')}:{' '}
            <strong className="text-slate-900 dark:text-white">
              {dasha.moon_nakshatra}
            </strong>{' '}
            ({getPlanetName(dasha.moon_nakshatra_lord, lang)})
          </span>
          <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
            {t('dasha_balance')}:{' '}
            <strong className="text-slate-900 dark:text-white">
              {dasha.balance_days} {t('dasha_days')}
            </strong>
          </span>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
        <table className="w-full text-left border-collapse text-sm">
          <thead>
            <tr className="bg-slate-100 dark:bg-slate-800/80 text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
              <th className="py-3 px-4">{t('dasha_mahadasha')}</th>
              <th className="py-3 px-4">{t('dasha_period')}</th>
              <th className="py-3 px-4 text-right">{t('dasha_duration')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {dasha.mahadashas.map((maha, idx) => {
              const isCurrentMaha = isSamePeriod(maha, dasha.current_mahadasha);
              const isExpanded = expandedIndices.has(idx);
              const subPeriods = getAntardashas(maha);

              return (
                <React.Fragment key={`${maha.lord}-${maha.start}`}>
                  <tr
                    onClick={() => toggleRow(idx)}
                    className={`cursor-pointer transition-colors ${
                      isCurrentMaha
                        ? 'bg-indigo-50/80 dark:bg-indigo-950/40 hover:bg-indigo-100/70 dark:hover:bg-indigo-950/60'
                        : 'hover:bg-slate-50 dark:hover:bg-slate-800/50'
                    }`}
                  >
                    <td className="py-3 px-4 font-semibold text-slate-900 dark:text-white">
                      <div className="flex items-center gap-2">
                        {isExpanded ? (
                          <ChevronDown className="w-4 h-4 text-slate-500 shrink-0" />
                        ) : (
                          <ChevronRight className="w-4 h-4 text-slate-500 shrink-0" />
                        )}
                        <span>{getPlanetName(maha.lord, lang)}</span>
                        {isCurrentMaha && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-indigo-600 text-white">
                            <Sparkles className="w-3 h-3" />
                            {t('dasha_current')}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-4 text-slate-600 dark:text-slate-300 font-mono text-xs sm:text-sm">
                      {maha.start} → {maha.end}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-600 dark:text-slate-300">
                      {maha.years.toFixed(2)} {t('dasha_years')}
                    </td>
                  </tr>

                  {isExpanded && subPeriods.length > 0 && (
                    <tr>
                      <td colSpan={3} className="p-0 bg-slate-50/70 dark:bg-slate-950/60">
                        <div className="px-6 sm:px-10 py-3">
                          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                            {t('dasha_antardasha')}
                          </div>
                          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                            {subPeriods.map((ad) => {
                              const isCurrentAd = isSamePeriod(
                                ad,
                                dasha.current_antardasha
                              );
                              return (
                                <div
                                  key={`${ad.lord}-${ad.start}`}
                                  className={`p-2.5 rounded-lg border text-xs flex items-center justify-between gap-2 ${
                                    isCurrentAd
                                      ? 'border-amber-500 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 font-semibold'
                                      : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300'
                                  }`}
                                >
                                  <div>
                                    <div className="flex items-center gap-1.5">
                                      <span>
                                        {getPlanetName(maha.lord, lang)} /{' '}
                                        {getPlanetName(ad.lord, lang)}
                                      </span>
                                      {isCurrentAd && (
                                        <span className="px-1.5 py-0.5 rounded bg-amber-500 text-white text-[10px] font-bold">
                                          {t('dasha_current')}
                                        </span>
                                      )}
                                    </div>
                                    <div className="text-[11px] opacity-80 font-mono mt-0.5">
                                      {ad.start} → {ad.end}
                                    </div>
                                  </div>
                                  <span className="text-[11px] opacity-80 shrink-0">
                                    {ad.years.toFixed(2)} {t('dasha_years')}
                                  </span>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
