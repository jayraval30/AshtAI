/**
 * Collapsible Calculation Passport panel showing exact astronomical parameters:
 * Julian day, UT time, timezone offset used, ayanamsa value, sidereal time,
 * ascendant degree, and engine version.
 */
import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ChevronDown, ChevronRight, ShieldCheck } from 'lucide-react';
import { formatDegreeDMS } from '../../lib/astroLocale.ts';
import type { ChartResult } from '../../types/chart.ts';

interface CalculationPassportCardProps {
  chart: ChartResult;
}

export const CalculationPassportCard: React.FC<CalculationPassportCardProps> = ({
  chart,
}) => {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);

  const items = [
    {
      label: t('passport_julian_day'),
      value: chart.julian_day !== undefined ? chart.julian_day.toFixed(6) : '—',
    },
    {
      label: t('passport_utc_time'),
      value: chart.utc_time,
    },
    {
      label: t('passport_utc_offset'),
      value: chart.utc_offset_used,
    },
    {
      label: t('passport_ayanamsha'),
      value: `${chart.ayanamsa_value.toFixed(6)}°`,
    },
    {
      label: t('passport_sidereal_time'),
      value: chart.sidereal_time || '—',
    },
    {
      label: t('passport_ascendant_deg'),
      value: `${chart.ascendant.longitude.toFixed(4)}° (${formatDegreeDMS(chart.ascendant.deg_in_sign)})`,
    },
    {
      label: t('passport_engine_version'),
      value: `v${chart.engine_version}`,
    },
  ];

  return (
    <section className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        className="w-full px-5 py-3.5 flex items-center justify-between text-left hover:bg-slate-50 dark:hover:bg-slate-800/60 transition-colors"
      >
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="w-4 h-4 text-indigo-500 shrink-0" />
          <div>
            <span className="text-sm font-bold text-slate-900 dark:text-white">
              {t('passport_title')}
            </span>
            <span className="hidden sm:inline text-xs text-slate-500 dark:text-slate-400 ml-2">
              {t('passport_subtitle')}
            </span>
          </div>
        </div>
        {open ? (
          <ChevronDown className="w-4 h-4 text-slate-500 shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-slate-500 shrink-0" />
        )}
      </button>

      {open && (
        <div className="px-5 pb-5 pt-2 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          {items.map((item) => (
            <div
              key={item.label}
              className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/80"
            >
              <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                {item.label}
              </div>
              <div className="mt-1 font-mono font-semibold text-slate-900 dark:text-white break-all">
                {item.value}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
};
