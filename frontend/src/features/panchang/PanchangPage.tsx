/**
 * Daily Vedic Panchang Page component.
 * Displays date picker, offline place search, sunrise/sunset, all 5 limbs with end times,
 * Moon sign, inauspicious periods (Rahu/Gulika/Yamaganda), and Abhijit Muhurta.
 */
import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  Calendar,
  Clock,
  Compass,
  Moon,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  Star,
  Sun,
  Sunrise,
  Sunset,
} from 'lucide-react';
import { panchangApi } from '../../api/panchang.api.ts';
import { getSignLabel } from '../../lib/astroLocale.ts';
import type {
  PadaChangeEvent,
  PanchangPeriod,
  PanchangResponse,
} from '../../types/panchang.ts';
import type { LanguageCode, PlaceResult } from '../../types/user.ts';
import { PlaceSearch } from '../birth-chart/PlaceSearch.tsx';

function localTodayISO(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function formatWallTime(iso: string, refDate?: string): string {
  if (!iso || iso.length < 16) return iso || '—';
  let datePart = iso.slice(0, 10);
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
  const timePart = `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`;
  if (refDate && datePart !== refDate) {
    return `${timePart} (${datePart.slice(5)})`;
  }
  return timePart;
}

function normLang(lang: string): LanguageCode {
  if (lang.startsWith('gu')) return 'gu';
  if (lang.startsWith('hi')) return 'hi';
  return 'en';
}

export const PanchangPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const lang = normLang(i18n.language);

  const [selectedDate, setSelectedDate] = useState<string>(localTodayISO);
  const [placeText, setPlaceText] = useState<string>('Ahmedabad, Gujarat, India');
  const [placeId, setPlaceId] = useState<string>('offline:ahmedabad-india');
  const [data, setData] = useState<PanchangResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState<number>(0);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    panchangApi
      .get({ date: selectedDate, placeId })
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
  }, [selectedDate, placeId, reloadTick, t]);

  const handleSelectPlace = (place: PlaceResult) => {
    setPlaceText(place.name);
    setPlaceId(place.id || place.name);
  };

  const localizedVara = (res: PanchangResponse) => {
    if (lang === 'gu' && res.vara.gu) return res.vara.gu;
    if (lang === 'hi' && res.vara.hi) return res.vara.hi;
    return res.vara.en;
  };

  const localizedNak = (res: PanchangResponse) => {
    if (lang === 'gu' && res.nakshatra.name_gu) return res.nakshatra.name_gu;
    if (lang === 'hi' && res.nakshatra.name_hi) return res.nakshatra.name_hi;
    return res.nakshatra.name;
  };

  const localizedEventNak = (
    name: string,
    nameGu?: string,
    nameHi?: string
  ) => {
    if (lang === 'gu' && nameGu) return nameGu;
    if (lang === 'hi' && nameHi) return nameHi;
    return name;
  };

  const renderPeriodRange = (p: PanchangPeriod, refDate: string) =>
    `${formatWallTime(p.start, refDate)} → ${formatWallTime(p.end, refDate)}`;

  const renderPadaRow = (ev: PadaChangeEvent, refDate: string, idx: number) => (
    <div
      key={`${ev.body}-${ev.time}-${idx}`}
      className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-wrap items-center justify-between gap-2 text-xs"
    >
      <span className="text-slate-700 dark:text-slate-200 font-medium">
        {localizedEventNak(ev.from_nakshatra, ev.from_nakshatra_gu, ev.from_nakshatra_hi)}{' '}
        ({t('chart_pada')} {ev.from_pada}) →{' '}
        <strong>
          {localizedEventNak(ev.to_nakshatra, ev.to_nakshatra_gu, ev.to_nakshatra_hi)}{' '}
          ({t('chart_pada')} {ev.to_pada})
        </strong>
      </span>
      <span className="font-mono font-semibold text-indigo-700 dark:text-indigo-300">
        {formatWallTime(ev.time, refDate)}
      </span>
    </div>
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white">
          {t('panchang_title')}
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          {t('panchang_subtitle')}
        </p>
      </div>

      {/* Controls: Date Picker + Place Search */}
      <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
        <div className="md:col-span-4">
          <label
            htmlFor="panchang-date"
            className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1"
          >
            {t('panchang_date')}
          </label>
          <div className="relative">
            <Calendar className="w-4 h-4 text-indigo-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              id="panchang-date"
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-full pl-9 pr-3.5 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div className="md:col-span-8">
          <PlaceSearch
            value={placeText}
            onChangeText={setPlaceText}
            onSelectPlace={handleSelectPlace}
          />
        </div>
      </div>

      {loading && (
        <div className="space-y-4 animate-pulse">
          <div className="h-24 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <div key={n} className="h-28 rounded-2xl bg-slate-200 dark:bg-slate-800/70" />
            ))}
          </div>
        </div>
      )}

      {!loading && error && (
        <div className="p-5 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-center gap-2 text-sm text-rose-700 dark:text-rose-300">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => setReloadTick((n) => n + 1)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white self-start sm:self-auto"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            {t('reading_retry')}
          </button>
        </div>
      )}

      {!loading && !error && data && (
        <>
          {/* Sunrise, Sunset, Moon Sign & Meta */}
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div className="space-y-1">
              <div className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Sun className="w-4 h-4 text-amber-500" />
                {data.place} ({data.timezone})
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">
                {data.date} · {localizedVara(data)}
              </div>
            </div>

            <div className="flex flex-wrap gap-3">
              <div className="px-3.5 py-2 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 flex items-center gap-2 text-xs">
                <Sunrise className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                <span className="text-slate-600 dark:text-slate-300">{t('panchang_sunrise')}:</span>
                <strong className="font-mono text-slate-900 dark:text-white">
                  {formatWallTime(data.sunrise, data.date)}
                </strong>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-indigo-50 dark:bg-indigo-950/30 border border-indigo-200 dark:border-indigo-800/60 flex items-center gap-2 text-xs">
                <Sunset className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                <span className="text-slate-600 dark:text-slate-300">{t('panchang_sunset')}:</span>
                <strong className="font-mono text-slate-900 dark:text-white">
                  {formatWallTime(data.sunset, data.date)}
                </strong>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-sky-50 dark:bg-sky-950/30 border border-sky-200 dark:border-sky-800/60 flex items-center gap-2 text-xs">
                <Moon className="w-4 h-4 text-sky-600 dark:text-sky-400" />
                <span className="text-slate-600 dark:text-slate-300">{t('panchang_moonrise')}:</span>
                <strong className="font-mono text-slate-900 dark:text-white">
                  {data.moonrise ? formatWallTime(data.moonrise, data.date) : '—'}
                </strong>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-violet-50 dark:bg-violet-950/30 border border-violet-200 dark:border-violet-800/60 flex items-center gap-2 text-xs">
                <Moon className="w-4 h-4 text-violet-600 dark:text-violet-400" />
                <span className="text-slate-600 dark:text-slate-300">{t('panchang_moonset')}:</span>
                <strong className="font-mono text-slate-900 dark:text-white">
                  {data.moonset ? formatWallTime(data.moonset, data.date) : '—'}
                </strong>
              </div>
              <div className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center gap-2 text-xs">
                <Moon className="w-4 h-4 text-indigo-500" />
                <span className="text-slate-600 dark:text-slate-300">{t('panchang_moon_sign')}:</span>
                <strong className="text-slate-900 dark:text-white">
                  {getSignLabel(data.moon_sign.sign_index, lang)}
                </strong>
              </div>
            </div>
          </div>

          {/* 5 Limbs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {t('panchang_vara')}
              </div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {localizedVara(data)}
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">
                {t('panchang_from_sunrise')}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {t('panchang_tithi')}
              </div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {data.tithi.name}
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                {formatWallTime(data.tithi.start, data.date)} → {formatWallTime(data.tithi.end, data.date)}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {t('panchang_nakshatra')}
              </div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {localizedNak(data)} ({t('chart_pada')} {data.nakshatra.pada})
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                {t('panchang_until')} {formatWallTime(data.nakshatra.end, data.date)}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {t('panchang_yoga')}
              </div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {data.yoga.name}
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                {t('panchang_until')} {formatWallTime(data.yoga.end, data.date)}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-1">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                {t('panchang_karana')}
              </div>
              <div className="text-base font-bold text-slate-900 dark:text-white">
                {data.karana.name}
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                {t('panchang_until')} {formatWallTime(data.karana.end, data.date)}
              </div>
            </div>
          </div>

          {/* Auspicious & Inauspicious Periods */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="p-5 rounded-2xl bg-emerald-50/70 dark:bg-emerald-950/25 border border-emerald-200 dark:border-emerald-800/60 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-emerald-800 dark:text-emerald-300">
                <Sparkles className="w-4 h-4" />
                {t('panchang_auspicious')}
              </div>
              <div className="space-y-2">
                {[
                  { label: t('panchang_brahma'), period: data.brahma_muhurta },
                  { label: t('panchang_abhijit'), period: data.abhijit_muhurta },
                  { label: t('panchang_vijaya'), period: data.vijaya_muhurta },
                  { label: t('panchang_godhuli'), period: data.godhuli_muhurta },
                  { label: t('panchang_nishita'), period: data.nishita_muhurta },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="p-3 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-emerald-200/70 dark:border-emerald-800/50 flex items-center justify-between text-sm"
                  >
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {item.label}
                    </span>
                    <span className="font-mono text-xs font-bold text-emerald-700 dark:text-emerald-300">
                      {renderPeriodRange(item.period, data.date)}
                    </span>
                  </div>
                ))}

                {[
                  { label: t('panchang_ravi_yoga'), periods: data.ravi_yoga },
                  { label: t('panchang_sarvartha'), periods: data.sarvartha_siddhi_yoga },
                ].map((yogaGrp) => (
                  <div
                    key={yogaGrp.label}
                    className="p-3 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-emerald-200/70 dark:border-emerald-800/50 flex flex-wrap items-center justify-between gap-2 text-sm"
                  >
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {yogaGrp.label}
                    </span>
                    <span className="font-mono text-xs font-bold text-emerald-700 dark:text-emerald-300">
                      {yogaGrp.periods.length > 0
                        ? yogaGrp.periods.map((p) => renderPeriodRange(p, data.date)).join(', ')
                        : t('panchang_none_today')}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-rose-50/60 dark:bg-rose-950/25 border border-rose-200 dark:border-rose-800/60 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-rose-800 dark:text-rose-300">
                <ShieldAlert className="w-4 h-4" />
                {t('panchang_inauspicious')}
              </div>
              <div className="space-y-2">
                {[
                  { label: t('panchang_rahu_kalam'), period: data.rahu_kalam },
                  { label: t('panchang_gulika_kalam'), period: data.gulika_kalam },
                  { label: t('panchang_yamaganda'), period: data.yamaganda },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="p-3 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-rose-200/70 dark:border-rose-800/50 flex items-center justify-between text-sm"
                  >
                    <span className="inline-flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200">
                      <Clock className="w-3.5 h-3.5 text-rose-500" />
                      {item.label}
                    </span>
                    <span className="font-mono text-xs font-semibold text-rose-700 dark:text-rose-300">
                      {renderPeriodRange(item.period, data.date)}
                    </span>
                  </div>
                ))}

                <div className="p-3 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-rose-200/70 dark:border-rose-800/50 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="inline-flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200">
                    <Clock className="w-3.5 h-3.5 text-rose-500" />
                    {t('panchang_dur_muhurtam')}
                  </span>
                  <span className="font-mono text-xs font-semibold text-rose-700 dark:text-rose-300">
                    {data.dur_muhurtam.length > 0
                      ? data.dur_muhurtam.map((p) => renderPeriodRange(p, data.date)).join(', ')
                      : t('panchang_none_today')}
                  </span>
                </div>

                <div className="p-3 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-rose-200/70 dark:border-rose-800/50 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="inline-flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200">
                    <Clock className="w-3.5 h-3.5 text-rose-500" />
                    {t('panchang_bhadra')}
                  </span>
                  <span className="font-mono text-xs font-semibold text-rose-700 dark:text-rose-300">
                    {data.bhadra.length > 0
                      ? data.bhadra.map((p) => renderPeriodRange(p, data.date)).join(', ')
                      : t('panchang_none_today')}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Chandrabalam & Tarabalam */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <Moon className="w-4 h-4 text-indigo-500" />
                {t('panchang_chandrabalam')}
              </div>
              <div className="flex flex-wrap gap-2">
                {(data.chandrabalam?.good_signs || []).map((s) => (
                  <span
                    key={s.sign_index}
                    className="px-3 py-1 rounded-lg text-xs font-semibold bg-indigo-50 dark:bg-indigo-950/50 text-indigo-700 dark:text-indigo-300 border border-indigo-200/70 dark:border-indigo-800/60"
                  >
                    {getSignLabel(s.sign_index, lang)}
                  </span>
                ))}
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <Star className="w-4 h-4 text-amber-500" />
                {t('panchang_tarabalam')}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(data.tarabalam?.good_nakshatras || []).map((n) => (
                  <span
                    key={n.index}
                    title={
                      lang === 'gu'
                        ? n.tara_name_gu
                        : lang === 'hi'
                          ? n.tara_name_hi
                          : n.tara_name
                    }
                    className="px-2.5 py-1 rounded-lg text-xs font-medium bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 border border-amber-200/70 dark:border-amber-800/50"
                  >
                    {localizedEventNak(n.name, n.name_gu, n.name_hi)}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Moon & Sun Nakshatra Pada Changes */}
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Compass className="w-4 h-4 text-indigo-500" />
              {t('panchang_pada_changes')}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  {t('panchang_moon_padas')}
                </p>
                {(data.pada_changes?.moon || []).length > 0 ? (
                  data.pada_changes.moon.map((ev, idx) => renderPadaRow(ev, data.date, idx))
                ) : (
                  <p className="text-xs text-slate-500 dark:text-slate-400">{t('panchang_none_today')}</p>
                )}
              </div>
              <div className="space-y-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  {t('panchang_sun_padas')}
                </p>
                {(data.pada_changes?.sun || []).length > 0 ? (
                  data.pada_changes.sun.map((ev, idx) => renderPadaRow(ev, data.date, idx))
                ) : (
                  <p className="text-xs text-slate-500 dark:text-slate-400">{t('panchang_none_today')}</p>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
