/**
 * Kundali Matching Page component.
 * Allows selecting two saved birth profiles and running 36-Guna Ashtakoota + Manglik compatibility analysis.
 */
import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { AlertCircle, ArrowLeftRight, HeartHandshake, Plus, Users } from 'lucide-react';
import { matchingApi } from '../../api/matching.api.ts';
import { profilesApi } from '../../api/profiles.api.ts';
import type { MatchingResponse } from '../../types/matching.ts';
import type { BirthProfile, LanguageCode } from '../../types/user.ts';
import { MatchResult } from './MatchResult.tsx';

function normLang(lang: string): LanguageCode {
  if (lang.startsWith('gu')) return 'gu';
  if (lang.startsWith('hi')) return 'hi';
  return 'en';
}

export const MatchingPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const lang = normLang(i18n.language);

  const [profiles, setProfiles] = useState<BirthProfile[]>([]);
  const [loadingProfiles, setLoadingProfiles] = useState(true);
  const [profileAId, setProfileAId] = useState('');
  const [profileBId, setProfileBId] = useState('');

  const [result, setResult] = useState<MatchingResponse | null>(null);
  const [matching, setMatching] = useState(false);
  const [generatingNarrative, setGeneratingNarrative] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [narrativeError, setNarrativeError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoadingProfiles(true);
    profilesApi
      .list()
      .then((list) => {
        if (cancelled) return;
        setProfiles(list);
        if (list.length >= 1) {
          setProfileAId((prev) => prev || list[0].id);
        }
        if (list.length >= 2) {
          setProfileBId((prev) => prev || list[1].id);
        } else if (list.length === 1) {
          setProfileBId((prev) => prev || list[0].id);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : t('error_generic'));
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingProfiles(false);
      });

    return () => {
      cancelled = true;
    };
  }, [t]);

  const handleSwap = () => {
    setProfileAId(profileBId);
    setProfileBId(profileAId);
    setResult(null);
    setNarrativeError(null);
  };

  const handleMatch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!profileAId || !profileBId || matching) return;
    setMatching(true);
    setError(null);
    setNarrativeError(null);
    try {
      const res = await matchingApi.match({
        profile_a_id: profileAId,
        profile_b_id: profileBId,
        language: lang,
        include_narrative: false,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setMatching(false);
    }
  };

  const handleGenerateNarrative = async () => {
    if (!profileAId || !profileBId || generatingNarrative) return;
    setGeneratingNarrative(true);
    setNarrativeError(null);
    try {
      const res = await matchingApi.match({
        profile_a_id: profileAId,
        profile_b_id: profileBId,
        language: lang,
        include_narrative: true,
      });
      setResult(res);
    } catch (err) {
      setNarrativeError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setGeneratingNarrative(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white flex items-center gap-2.5">
            <HeartHandshake className="w-7 h-7 text-indigo-500" />
            {t('match_title')}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {t('match_subtitle')}
          </p>
        </div>
        <Link
          to="/profiles/new"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 text-sm font-medium transition-colors self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          {t('dash_new_profile')}
        </Link>
      </div>

      {loadingProfiles ? (
        <div className="h-32 rounded-2xl bg-slate-200/70 dark:bg-slate-800/60 animate-pulse" />
      ) : profiles.length === 0 ? (
        <div className="p-10 text-center rounded-2xl bg-white dark:bg-slate-900 border border-dashed border-slate-300 dark:border-slate-700 space-y-3">
          <div className="w-12 h-12 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 mx-auto flex items-center justify-center">
            <Users className="w-6 h-6" />
          </div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
            {t('match_need_profiles')}
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            {t('match_need_profiles_desc')}
          </p>
          <Link
            to="/profiles/new"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            {t('dash_new_profile')}
          </Link>
        </div>
      ) : (
        <form
          onSubmit={handleMatch}
          className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm grid grid-cols-1 md:grid-cols-12 gap-4 items-end"
        >
          <div className="md:col-span-5">
            <label
              htmlFor="match-profile-a"
              className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1"
            >
              {t('match_partner_a')}
            </label>
            <select
              id="match-profile-a"
              value={profileAId}
              onChange={(e) => {
                setProfileAId(e.target.value);
                setResult(null);
              }}
              className="w-full px-3.5 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.date})
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-1 flex justify-center">
            <button
              type="button"
              onClick={handleSwap}
              title={t('match_swap')}
              aria-label={t('match_swap')}
              className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
            >
              <ArrowLeftRight className="w-4 h-4" />
            </button>
          </div>

          <div className="md:col-span-4">
            <label
              htmlFor="match-profile-b"
              className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1"
            >
              {t('match_partner_b')}
            </label>
            <select
              id="match-profile-b"
              value={profileBId}
              onChange={(e) => {
                setProfileBId(e.target.value);
                setResult(null);
              }}
              className="w-full px-3.5 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              {profiles.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.date})
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <button
              type="submit"
              disabled={matching || !profileAId || !profileBId}
              className="w-full px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-sm font-semibold shadow-sm transition-colors"
            >
              {matching ? t('match_calculating') : t('match_submit_btn')}
            </button>
          </div>
        </form>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 flex items-center gap-2.5 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && (
        <MatchResult
          result={result}
          generatingNarrative={generatingNarrative}
          narrativeError={narrativeError}
          onGenerateNarrative={handleGenerateNarrative}
        />
      )}
    </div>
  );
};
