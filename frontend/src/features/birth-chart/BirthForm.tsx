/**
 * 3-step Birth Details Stepper Form with worldwide PlaceSearch, timezone display,
 * and Pydantic-aligned validation.
 */
import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, ArrowRight, Check, Save } from 'lucide-react';
import { profilesApi } from '../../api/profiles.api.ts';
import { Card, MotionFade } from '../../components/ui/primitives.tsx';
import { useToast } from '../../context/ToastContext.tsx';
import type { LanguageCode, PlaceResult, TimeAccuracy } from '../../types/user.ts';
import { PlaceSearch } from './PlaceSearch.tsx';

export const BirthForm: React.FC = () => {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const initialLang = ((): LanguageCode => {
    const code = i18n.language.slice(0, 2);
    return code === 'gu' || code === 'hi' ? code : 'en';
  })();

  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [name, setName] = useState('');
  const [date, setDate] = useState('1995-08-15');
  const [time, setTime] = useState('10:30');
  const [placeName, setPlaceName] = useState('');
  const [lat, setLat] = useState<string>('');
  const [lon, setLon] = useState<string>('');
  const [timezone, setTimezone] = useState('Asia/Kolkata');
  const [timeAccuracy, setTimeAccuracy] = useState<TimeAccuracy>('exact');
  const [language, setLanguage] = useState<LanguageCode>(initialLang);

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSelectPlace = (place: PlaceResult) => {
    setPlaceName(place.name);
    setLat(place.lat.toFixed(6));
    setLon(place.lon.toFixed(6));
    setTimezone(place.timezone);
  };

  const canAdvanceStep1 = name.trim().length > 0 && Boolean(date) && Boolean(time);
  const canAdvanceStep2 =
    placeName.trim().length > 0 &&
    lat !== '' &&
    lon !== '' &&
    Number.isFinite(Number(lat)) &&
    Number.isFinite(Number(lon)) &&
    timezone.trim().length > 0;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const parsedLat = Number(lat);
    const parsedLon = Number(lon);
    if (!Number.isFinite(parsedLat) || !Number.isFinite(parsedLon) || lat === '' || lon === '') {
      setError('Please select a place from the search dropdown or enter valid coordinates.');
      setStep(2);
      return;
    }

    const formattedTime = time.length === 5 ? `${time}:00` : time;
    setSubmitting(true);
    try {
      const created = await profilesApi.create({
        name: name.trim(),
        date,
        time: formattedTime,
        lat: parsedLat,
        lon: parsedLon,
        timezone: timezone.trim(),
        place_name: placeName.trim(),
        time_accuracy: timeAccuracy,
        language,
      });
      pushToast(created.name, 'success');
      navigate(`/profiles/${created.id}/chart`);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setSubmitting(false);
    }
  };

  const steps = [
    { num: 1 as const, label: t('form_step_1') },
    { num: 2 as const, label: t('form_step_2') },
    { num: 3 as const, label: t('form_step_3') },
  ];

  return (
    <MotionFade>
      <Card className="p-6 sm:p-8 space-y-6">
        <div>
          <h1 className="font-display text-3xl font-bold text-[var(--text-primary)]">
            {t('form_title')}
          </h1>
          <p className="text-sm text-[var(--text-secondary)] mt-1">
            {t('form_subtitle')}
          </p>
        </div>

        {/* Stepper Indicator */}
        <ol className="grid grid-cols-3 gap-2" aria-label="Form steps">
          {steps.map((s) => {
            const active = step === s.num;
            const done = step > s.num;
            return (
              <li key={s.num}>
                <button
                  type="button"
                  onClick={() => {
                    if (s.num === 1 || (s.num === 2 && canAdvanceStep1) || (s.num === 3 && canAdvanceStep1 && canAdvanceStep2)) {
                      setStep(s.num);
                    }
                  }}
                  className={`w-full p-2.5 rounded-xl border text-left text-xs font-semibold flex items-center gap-2 transition-colors ${
                    active
                      ? 'bg-indigo-600 border-indigo-600 text-white'
                      : done
                        ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-700 dark:text-emerald-300'
                        : 'bg-[var(--bg-elevated)] border-[var(--border-subtle)] text-[var(--text-secondary)]'
                  }`}
                >
                  <span className="w-5 h-5 rounded-full flex items-center justify-center text-[11px] font-mono bg-black/15 shrink-0">
                    {done ? <Check className="w-3 h-3" /> : s.num}
                  </span>
                  <span className="truncate">{s.label}</span>
                </button>
              </li>
            );
          })}
        </ol>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          {step === 1 && (
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                  {t('form_name')}
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={t('form_name_placeholder')}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)]"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_date')}
                  </label>
                  <input
                    type="date"
                    required
                    min="1900-01-01"
                    max="2100-12-31"
                    value={date}
                    onChange={(e) => setDate(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)] tabular-nums"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_time')}
                  </label>
                  <input
                    type="time"
                    step="1"
                    required
                    value={time}
                    onChange={(e) => setTime(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)] tabular-nums"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <PlaceSearch
                value={placeName}
                onChangeText={setPlaceName}
                onSelectPlace={handleSelectPlace}
              />

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_lat')}
                  </label>
                  <input
                    type="number"
                    step="any"
                    min={-90}
                    max={90}
                    required
                    value={lat}
                    onChange={(e) => setLat(e.target.value)}
                    placeholder="23.0225"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)] tabular-nums"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_lon')}
                  </label>
                  <input
                    type="number"
                    step="any"
                    min={-180}
                    max={180}
                    required
                    value={lon}
                    onChange={(e) => setLon(e.target.value)}
                    placeholder="72.5714"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)] tabular-nums"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_timezone')}
                  </label>
                  <input
                    type="text"
                    required
                    value={timezone}
                    onChange={(e) => setTimezone(e.target.value)}
                    placeholder="Asia/Kolkata"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)]"
                  />
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_accuracy')}
                  </label>
                  <select
                    value={timeAccuracy}
                    onChange={(e) => setTimeAccuracy(e.target.value as TimeAccuracy)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)]"
                  >
                    <option value="exact">{t('form_acc_exact')}</option>
                    <option value="approximate_15m">{t('form_acc_15m')}</option>
                    <option value="approximate_1h">{t('form_acc_1h')}</option>
                    <option value="unknown">{t('form_acc_unknown')}</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1">
                    {t('form_language')}
                  </label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-sm text-[var(--text-primary)]"
                  >
                    <option value="en">English</option>
                    <option value="gu">ગુજરાતી (Gujarati)</option>
                    <option value="hi">हिन्दी (Hindi)</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          <div className="flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-3 pt-2 border-t border-[var(--border-subtle)]">
            <div className="flex items-center gap-2">
              <Link
                to="/dashboard"
                className="px-4 py-2.5 rounded-xl border border-[var(--border-subtle)] text-sm font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] text-center transition-colors"
              >
                {t('form_cancel')}
              </Link>
              {step > 1 && (
                <button
                  type="button"
                  onClick={() => setStep((s) => (s === 3 ? 2 : 1))}
                  className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-[var(--border-subtle)] text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] transition-colors"
                >
                  <ArrowLeft className="w-4 h-4" />
                  {t('form_prev')}
                </button>
              )}
            </div>

            {step < 3 ? (
              <button
                type="button"
                disabled={(step === 1 && !canAdvanceStep1) || (step === 2 && !canAdvanceStep2)}
                onClick={() => setStep((s) => (s === 1 ? 2 : 3))}
                className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold shadow-sm transition-colors"
              >
                <span>{t('form_next')}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm font-semibold shadow-sm transition-colors"
              >
                <Save className="w-4 h-4" />
                {submitting ? t('loading') : t('form_submit')}
              </button>
            )}
          </div>
        </form>
      </Card>
    </MotionFade>
  );
};
