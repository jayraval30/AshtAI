/**
 * Ashtakoota Match Result display component.
 * Renders total /36 circular gauge, 8 Kootas table, Doshas & cancellations,
 * Manglik status from Lagna/Moon/Venus, and optional AI compatibility summary.
 */
import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  HelpCircle,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { getSignLabel } from '../../lib/astroLocale.ts';
import type {
  MatchingResponse,
  PartnerManglikStatus,
} from '../../types/matching.ts';
import type { ReadingClaim } from '../../types/reading.ts';

interface MatchResultProps {
  result: MatchingResponse;
  generatingNarrative: boolean;
  narrativeError: string | null;
  onGenerateNarrative: () => void;
}

function bandClasses(band: MatchingResponse['compatibility_band']) {
  switch (band) {
    case 'excellent':
      return {
        stroke: '#10b981',
        badge: 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300',
      };
    case 'very_good':
      return {
        stroke: '#6366f1',
        badge: 'bg-indigo-100 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300',
      };
    case 'acceptable':
      return {
        stroke: '#f59e0b',
        badge: 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300',
      };
    default:
      return {
        stroke: '#f43f5e',
        badge: 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300',
      };
  }
}

function manglikBadgeClass(status: PartnerManglikStatus['status']) {
  switch (status) {
    case 'non_manglik':
      return 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300';
    case 'cancelled':
      return 'bg-sky-100 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300';
    case 'anshik_manglik':
      return 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300';
    case 'manglik':
      return 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300';
  }
}

export const MatchResult: React.FC<MatchResultProps> = ({
  result,
  generatingNarrative,
  narrativeError,
  onGenerateNarrative,
}) => {
  const { t, i18n } = useTranslation();
  const [whyOpen, setWhyOpen] = useState(false);

  const ratio = Math.min(1, Math.max(0, result.obtained_points / (result.total_points || 36)));
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - ratio);
  const colors = bandClasses(result.compatibility_band);

  const evidenceRows: { label: string; claim: ReadingClaim }[] = result.narrative
    ? [
        { label: t('match_ai_overview'), claim: result.narrative.overview },
        ...result.narrative.strengths.map((c, idx) => ({
          label: `${t('match_ai_strengths')} #${idx + 1}`,
          claim: c,
        })),
        ...result.narrative.considerations.map((c, idx) => ({
          label: `${t('match_ai_considerations')} #${idx + 1}`,
          claim: c,
        })),
        ...result.narrative.suggestions.map((c, idx) => ({
          label: `${t('match_ai_suggestions')} #${idx + 1}`,
          claim: c,
        })),
      ]
    : [];

  const renderManglikCard = (
    name: string,
    roleLabel: string,
    statusObj: PartnerManglikStatus
  ) => (
    <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            {roleLabel}
          </p>
          <h4 className="text-base font-bold text-slate-900 dark:text-white">{name}</h4>
        </div>
        <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${manglikBadgeClass(statusObj.status)}`}>
          {t(`match_manglik_status_${statusObj.status}`)}
        </span>
      </div>

      <div className="text-xs text-slate-600 dark:text-slate-300">
        <span className="font-medium">{t('match_manglik_method')}: </span>
        <span className="font-semibold text-slate-900 dark:text-white">{statusObj.method_used}</span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-700">
              <th className="py-1.5 pr-2 font-medium">{t('match_ref_chart')}</th>
              <th className="py-1.5 pr-2 font-medium">{t('chart_sign')}</th>
              <th className="py-1.5 pr-2 font-medium">{t('match_mars_house')}</th>
              <th className="py-1.5 font-medium text-right">{t('match_status')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200/70 dark:divide-slate-700/70">
            {(['lagna', 'moon', 'venus'] as const).map((refKey) => {
              const ref = statusObj.references[refKey];
              return (
                <tr key={refKey}>
                  <td className="py-1.5 pr-2 font-medium text-slate-800 dark:text-slate-200">
                    {t(`match_ref_${refKey}`)}
                  </td>
                  <td className="py-1.5 pr-2 text-slate-600 dark:text-slate-300">
                    {getSignLabel(ref.reference_sign_index, i18n.language)}
                  </td>
                  <td className="py-1.5 pr-2 text-slate-700 dark:text-slate-200">
                    {ref.house}
                  </td>
                  <td className="py-1.5 text-right">
                    <span
                      className={`inline-block px-2 py-0.5 rounded text-[11px] font-medium ${
                        ref.is_manglik
                          ? 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300'
                          : 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300'
                      }`}
                    >
                      {ref.is_manglik ? t('match_hit') : t('match_clear')}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {statusObj.cancellation_notes.length > 0 && (
        <div className="p-2.5 rounded-lg bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800/70 text-xs text-sky-900 dark:text-sky-200 space-y-1">
          <p className="font-semibold">{t('match_cancellation_notes')}</p>
          <ul className="list-disc pl-4 space-y-0.5">
            {statusObj.cancellation_notes.map((note, idx) => (
              <li key={idx}>{note}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Top Score Gauge + Partner Moon Summary */}
      <section className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
        <div className="flex flex-col md:flex-row items-center gap-6">
          <div className="relative w-36 h-36 shrink-0 flex items-center justify-center">
            <svg className="w-36 h-36 -rotate-90" viewBox="0 0 128 128" aria-label="Ashtakoota score gauge">
              <circle
                cx="64"
                cy="64"
                r={radius}
                fill="none"
                strokeWidth="10"
                className="stroke-slate-200 dark:stroke-slate-800"
              />
              <circle
                cx="64"
                cy="64"
                r={radius}
                fill="none"
                strokeWidth="10"
                strokeLinecap="round"
                stroke={colors.stroke}
                strokeDasharray={circumference}
                strokeDashoffset={dashOffset}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
              <span className="text-2xl font-extrabold text-slate-900 dark:text-white">
                {result.obtained_points}
              </span>
              <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                / {result.total_points} {t('match_gunas')}
              </span>
            </div>
          </div>

          <div className="flex-1 space-y-3 text-center md:text-left w-full">
            <div className="flex flex-wrap items-center justify-center md:justify-start gap-2">
              <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                {result.profile_a_name} &amp; {result.profile_b_name}
              </h2>
              <span className={`px-3 py-1 rounded-full text-xs font-semibold ${colors.badge}`}>
                {t(`match_band_${result.compatibility_band}`)} ({result.percentage}%)
              </span>
              {result.cached && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                  {t('reading_cached')}
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
                <span className="text-slate-500 dark:text-slate-400 font-medium">
                  {t('match_partner_a')}: {result.profile_a_name}
                </span>
                <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                  {getSignLabel(result.partner_a_moon.rashi_index, i18n.language)} · {result.partner_a_moon.nakshatra}
                  {result.partner_a_moon.pada ? ` (${t('chart_pada')} ${result.partner_a_moon.pada})` : ''}
                </p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700">
                <span className="text-slate-500 dark:text-slate-400 font-medium">
                  {t('match_partner_b')}: {result.profile_b_name}
                </span>
                <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                  {getSignLabel(result.partner_b_moon.rashi_index, i18n.language)} · {result.partner_b_moon.nakshatra}
                  {result.partner_b_moon.pada ? ` (${t('chart_pada')} ${result.partner_b_moon.pada})` : ''}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 8 Kootas Table */}
      <section className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">
          {t('match_koota_table_title')}
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <th className="py-2.5 pr-3">{t('match_col_koota')}</th>
                <th className="py-2.5 pr-3">{result.profile_a_name}</th>
                <th className="py-2.5 pr-3">{result.profile_b_name}</th>
                <th className="py-2.5 pr-3 text-right">{t('match_col_score')}</th>
                <th className="py-2.5">{t('match_col_notes')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {result.kootas.map((k) => (
                <tr key={k.key} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                  <td className="py-3 pr-3 font-semibold text-slate-900 dark:text-white">
                    {t(`match_koota_${k.key}`, { defaultValue: k.name })}
                  </td>
                  <td className="py-3 pr-3 text-slate-700 dark:text-slate-300">{k.partner_a_value}</td>
                  <td className="py-3 pr-3 text-slate-700 dark:text-slate-300">{k.partner_b_value}</td>
                  <td className="py-3 pr-3 text-right font-bold tabular-nums text-slate-900 dark:text-white">
                    {k.obtained_points} / {k.max_points}
                  </td>
                  <td className="py-3 text-xs text-slate-600 dark:text-slate-400">
                    {k.description || '—'}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t-2 border-slate-200 dark:border-slate-700 font-bold text-slate-900 dark:text-white">
                <td className="py-3 pr-3" colSpan={3}>
                  {t('match_total')}
                </td>
                <td className="py-3 pr-3 text-right tabular-nums">
                  {result.obtained_points} / {result.total_points}
                </td>
                <td className="py-3 text-xs font-medium text-slate-500 dark:text-slate-400">
                  {result.percentage}%
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      {/* Doshas & Cancellations */}
      <section className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">
          {t('match_doshas_title')}
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {result.doshas.map((d) => {
            const badge =
              d.status === 'none'
                ? 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300'
                : d.status === 'cancelled'
                  ? 'bg-sky-100 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300'
                  : 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300';

            return (
              <div
                key={d.dosha_type}
                className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-sm text-slate-900 dark:text-white">
                    {t(`match_dosha_${d.dosha_type}`, { defaultValue: d.name })}
                  </span>
                  <span className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${badge}`}>
                    {t(`match_dosha_status_${d.status}`)}
                  </span>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {d.details}
                </p>
                {d.cancellation_reasons.length > 0 && (
                  <div className="p-2 rounded-lg bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800/70 text-[11px] text-sky-900 dark:text-sky-200 space-y-1">
                    <p className="font-semibold">{t('match_cancellation_notes')}</p>
                    <ul className="list-disc pl-4 space-y-0.5">
                      {d.cancellation_reasons.map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Manglik (Kuja) Dosha */}
      <section className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-lg font-bold text-slate-900 dark:text-white">
            {t('match_manglik_title')}
          </h3>
          {result.manglik.mutual_cancellation && (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-sky-100 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300">
              <ShieldCheck className="w-3.5 h-3.5" />
              {t('match_mutual_cancelled')}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {renderManglikCard(result.profile_a_name, t('match_partner_a'), result.manglik.partner_a)}
          {renderManglikCard(result.profile_b_name, t('match_partner_b'), result.manglik.partner_b)}
        </div>

        {result.manglik.mutual_notes.length > 0 && (
          <div className="p-3.5 rounded-xl bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800 text-xs text-sky-900 dark:text-sky-200 space-y-1">
            {result.manglik.mutual_notes.map((n, idx) => (
              <p key={idx}>{n}</p>
            ))}
          </div>
        )}
      </section>

      {/* Optional AI Summary */}
      <section className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Sparkles className="w-5 h-5 text-indigo-500" />
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                {t('match_ai_title')}
              </h3>
              {result.narrative_cached && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300">
                  {t('reading_cached')}
                </span>
              )}
              {result.is_fallback && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300">
                  {t('reading_fallback_badge')}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              {t('match_ai_subtitle')}
            </p>
          </div>

          {!result.narrative && (
            <button
              type="button"
              disabled={generatingNarrative}
              onClick={onGenerateNarrative}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-xs font-semibold shadow-sm transition-colors self-start sm:self-auto"
            >
              <Sparkles className="w-4 h-4" />
              {generatingNarrative ? t('match_ai_generating') : t('match_ai_btn')}
            </button>
          )}
        </div>

        {narrativeError && (
          <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 flex items-center gap-2.5 text-xs text-rose-700 dark:text-rose-300">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{narrativeError}</span>
          </div>
        )}

        {generatingNarrative && (
          <div className="space-y-3 animate-pulse">
            <div className="h-16 rounded-xl bg-slate-200 dark:bg-slate-800" />
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="h-24 rounded-xl bg-slate-200 dark:bg-slate-800" />
              <div className="h-24 rounded-xl bg-slate-200 dark:bg-slate-800" />
              <div className="h-24 rounded-xl bg-slate-200 dark:bg-slate-800" />
            </div>
          </div>
        )}

        {!generatingNarrative && result.narrative && (
          <div className="space-y-4">
            <div className="p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/50">
              <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700 dark:text-indigo-300 mb-1">
                {t('match_ai_overview')}
              </p>
              <p className="text-sm text-slate-800 dark:text-slate-100 leading-relaxed">
                {result.narrative.overview.text}
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/20 border border-emerald-200/80 dark:border-emerald-900/50 space-y-2">
                <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">
                  <CheckCircle2 className="w-4 h-4" />
                  {t('match_ai_strengths')}
                </div>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                  {result.narrative.strengths.map((c, i) => (
                    <li key={i}>{c.text}</li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-amber-50/70 dark:bg-amber-950/20 border border-amber-200/80 dark:border-amber-900/50 space-y-2">
                <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-amber-800 dark:text-amber-300">
                  <ShieldAlert className="w-4 h-4" />
                  {t('match_ai_considerations')}
                </div>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                  {result.narrative.considerations.map((c, i) => (
                    <li key={i}>{c.text}</li>
                  ))}
                </ul>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 space-y-2">
                <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-indigo-700 dark:text-indigo-300">
                  <Sparkles className="w-4 h-4" />
                  {t('match_ai_suggestions')}
                </div>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                  {result.narrative.suggestions.map((c, i) => (
                    <li key={i}>{c.text}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden">
              <button
                type="button"
                onClick={() => setWhyOpen((v) => !v)}
                className="w-full px-4 py-2.5 flex items-center justify-between text-xs font-semibold text-slate-700 dark:text-slate-200 bg-slate-50 dark:bg-slate-800/60 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <span className="inline-flex items-center gap-1.5">
                  <HelpCircle className="w-4 h-4 text-indigo-500" />
                  {t('reading_why_this')}
                </span>
                {whyOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
              </button>
              {whyOpen && (
                <div className="p-4 space-y-2.5 text-xs bg-white dark:bg-slate-900">
                  {evidenceRows.map((row, idx) => (
                    <div key={idx} className="space-y-1">
                      <span className="font-semibold text-slate-700 dark:text-slate-200">
                        {row.label}:
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {(row.claim.evidence_labels?.length
                          ? row.claim.evidence_labels
                          : row.claim.evidence
                        ).map((lbl, j) => (
                          <span
                            key={j}
                            className="px-2 py-0.5 rounded-md bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200/60 dark:border-indigo-800/60"
                          >
                            {lbl}
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <p className="text-[11px] text-slate-500 dark:text-slate-400 italic">
              {t('reading_disclaimer_label')}: {result.narrative.disclaimer}
            </p>
          </div>
        )}
      </section>
    </div>
  );
};
