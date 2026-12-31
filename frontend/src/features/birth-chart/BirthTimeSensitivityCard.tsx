/**
 * Birth-Time Sensitivity card showing how many minutes of birth-time error
 * would shift Lagna, Moon nakshatra, Moon pada, and Vimshottari dasha lord,
 * with a clear warning when any factor is within 30 minutes of a boundary.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { AlertTriangle, CheckCircle2, Clock } from 'lucide-react';
import type { BirthTimeSensitivityOut, BoundarySensitivityOut } from '../../types/chart.ts';

interface BirthTimeSensitivityCardProps {
  sensitivity: BirthTimeSensitivityOut;
}

function formatDegMin(deg: number): string {
  const d = Math.floor(deg);
  const m = Math.round((deg - d) * 60);
  if (m === 60) return `${d + 1}°00'`;
  return `${d}°${String(m).padStart(2, '0')}'`;
}

export const BirthTimeSensitivityCard: React.FC<BirthTimeSensitivityCardProps> = ({
  sensitivity,
}) => {
  const { t } = useTranslation();

  const rows: { label: string; item: BoundarySensitivityOut }[] = [
    { label: t('sensitivity_lagna'), item: sensitivity.lagna },
    { label: t('sensitivity_nakshatra'), item: sensitivity.moon_nakshatra },
    { label: t('sensitivity_pada'), item: sensitivity.moon_pada },
    { label: t('sensitivity_dasha_lord'), item: sensitivity.dasha_lord },
  ];

  return (
    <section className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Clock className="w-4 h-4 text-indigo-500 shrink-0" />
          <div>
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              {t('sensitivity_title')}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {t('sensitivity_subtitle')}
            </p>
          </div>
        </div>

        {sensitivity.any_within_30m ? (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-200 border border-amber-200 dark:border-amber-800/60">
            <AlertTriangle className="w-3.5 h-3.5" />
            {t('sensitivity_warning_title')}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/60">
            <CheckCircle2 className="w-3.5 h-3.5" />
            {t('sensitivity_stable')}
          </span>
        )}
      </div>

      {sensitivity.warnings.length > 0 && (
        <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-xs text-amber-900 dark:text-amber-200 space-y-1">
          {sensitivity.warnings.map((w, idx) => (
            <p key={idx}>{w}</p>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
        {rows.map(({ label, item }) => (
          <div
            key={label}
            className={`p-3 rounded-xl border ${
              item.within_30m
                ? 'bg-amber-50/70 dark:bg-amber-950/25 border-amber-300 dark:border-amber-800/80'
                : 'bg-slate-50 dark:bg-slate-800/60 border-slate-200 dark:border-slate-700/80'
            }`}
          >
            <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
              {label}
            </div>
            <div className="mt-1 font-bold text-slate-900 dark:text-white">
              {item.current_value} → {item.adjacent_value}
            </div>
            <div className="mt-1 font-mono text-[11px] text-slate-600 dark:text-slate-300">
              ±{Math.round(item.minutes_to_change)} {t('sensitivity_minutes')} (
              {formatDegMin(item.distance_deg)} {t('sensitivity_from_boundary')},{' '}
              {t(`sensitivity_dir_${item.direction}`)})
            </div>
          </div>
        ))}
      </div>
    </section>
  );
};
