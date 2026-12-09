/**
 * Birth details input form component with place autocomplete and Pydantic-aligned validation.
 */
import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Save } from 'lucide-react';
import { profilesApi } from '../../api/profiles.api.ts';
import type { LanguageCode, PlaceResult, TimeAccuracy } from '../../types/user.ts';
import { PlaceSearch } from './PlaceSearch.tsx';

export const BirthForm: React.FC = () => {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const initialLang = ((): LanguageCode => {
    const code = i18n.language.slice(0, 2);
    return code === 'gu' || code === 'hi' ? code : 'en';
  })();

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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const parsedLat = Number(lat);
    const parsedLon = Number(lon);
    if (!Number.isFinite(parsedLat) || !Number.isFinite(parsedLon) || lat === '' || lon === '') {
      setError('Please select a place from the search dropdown or enter valid coordinates.');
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
      navigate(`/profiles/${created.id}/chart`);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="p-6 sm:p-8 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-5"
    >
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          {t('form_title')}
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          {t('form_subtitle')}
        </p>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
          {error}
        </div>
      )}

      <div>
        <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
          {t('form_name')}
        </label>
        <input
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder={t('form_name_placeholder')}
          className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
            {t('form_date')}
          </label>
          <input
            type="date"
            required
            min="1900-01-01"
            max="2100-12-31"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
            {t('form_time')}
          </label>
          <input
            type="time"
            step="1"
            required
            value={time}
            onChange={(e) => setTime(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
      </div>

      <PlaceSearch
        value={placeName}
        onChangeText={setPlaceName}
        onSelectPlace={handleSelectPlace}
      />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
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
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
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
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
            {t('form_timezone')}
          </label>
          <input
            type="text"
            required
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
            placeholder="Asia/Kolkata"
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
            {t('form_accuracy')}
          </label>
          <select
            value={timeAccuracy}
            onChange={(e) => setTimeAccuracy(e.target.value as TimeAccuracy)}
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="exact">{t('form_acc_exact')}</option>
            <option value="approximate_15m">{t('form_acc_15m')}</option>
            <option value="approximate_1h">{t('form_acc_1h')}</option>
            <option value="unknown">{t('form_acc_unknown')}</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
            {t('form_language')}
          </label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value as LanguageCode)}
            className="w-full px-3.5 py-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="en">English</option>
            <option value="gu">ગુજરાતી (Gujarati)</option>
            <option value="hi">हिन्दी (Hindi)</option>
          </select>
        </div>
      </div>

      <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 pt-2">
        <Link
          to="/dashboard"
          className="px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-center transition-colors"
        >
          {t('form_cancel')}
        </Link>
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm font-semibold shadow-sm transition-colors"
        >
          <Save className="w-4 h-4" />
          {submitting ? t('loading') : t('form_submit')}
        </button>
      </div>
    </form>
  );
};
