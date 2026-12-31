/**
 * Main User Dashboard Page component.
 * Lists saved birth profiles with Lagna, Moon sign, Nakshatra, and Current Dasha
 * summary tiles, plus TodayInsights ("Today for you").
 */
import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Calendar, Clock, Compass, MapPin, Plus, Trash2, User } from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import { profilesApi } from '../../api/profiles.api.ts';
import {
  Badge,
  Card,
  EmptyState,
  ErrorState,
  MotionFade,
  Skeleton,
} from '../../components/ui/primitives.tsx';
import { getLocalizedNakshatra, getPlanetName, getSignLabel } from '../../lib/astroLocale.ts';
import type { ChartSnapshot } from '../../types/chart.ts';
import type { BirthProfile } from '../../types/user.ts';
import { TodayInsights } from './TodayInsights.tsx';

export const DashboardPage: React.FC = () => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const [profiles, setProfiles] = useState<BirthProfile[]>([]);
  const [chartMap, setChartMap] = useState<Record<string, ChartSnapshot>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const loadProfiles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await profilesApi.list();
      setProfiles(data);

      // Load cached/computed chart summary for each profile (Lagna, Moon, Nakshatra, Dasha)
      const entries = await Promise.all(
        data.map(async (prof) => {
          try {
            const snap = await chartsApi.computeForProfile(prof.id);
            return [prof.id, snap] as const;
          } catch {
            return null;
          }
        })
      );
      const nextMap: Record<string, ChartSnapshot> = {};
      entries.forEach((entry) => {
        if (entry) nextMap[entry[0]] = entry[1];
      });
      setChartMap(nextMap);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    loadProfiles();
  }, [loadProfiles]);

  const handleDelete = async (id: string) => {
    if (!window.confirm(t('dash_confirm_delete'))) return;
    setDeletingId(id);
    try {
      await profilesApi.delete(id);
      setProfiles((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error_generic'));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <MotionFade className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl sm:text-4xl font-bold text-[var(--text-primary)]">
            {t('dash_title')}
          </h1>
          <p className="text-sm text-[var(--text-secondary)] mt-1">
            {t('dash_subtitle')}
          </p>
        </div>
        <Link
          to="/profiles/new"
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold shadow-sm transition-colors self-start sm:self-auto"
        >
          <Plus className="w-4 h-4" />
          {t('dash_new_profile')}
        </Link>
      </div>

      {error && (
        <ErrorState
          title={t('error_generic')}
          message={error}
          retryLabel={t('reading_retry')}
          onRetry={loadProfiles}
        />
      )}

      {/* Today's Panchang + Daily Reading */}
      <TodayInsights profiles={profiles} />

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((n) => (
            <Skeleton key={n} className="h-52" />
          ))}
        </div>
      ) : profiles.length === 0 ? (
        <EmptyState
          icon={<User className="w-6 h-6" />}
          title={t('dash_empty_title')}
          description={t('dash_empty_desc')}
          action={
            <Link
              to="/profiles/new"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold transition-colors"
            >
              <Plus className="w-4 h-4" />
              {t('dash_new_profile')}
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {profiles.map((profile) => {
            const chart = chartMap[profile.id]?.chart_data;
            const moon = chart?.planets?.Moon;
            const maha = chart?.dasha?.current_mahadasha;
            const antar = chart?.dasha?.current_antardasha;

            return (
              <Card
                key={profile.id}
                className="p-5 hover:border-indigo-400/60 transition-all flex flex-col justify-between gap-4"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="font-display text-xl font-bold text-[var(--text-primary)] truncate">
                      {profile.name}
                    </h2>
                    <Badge className="uppercase">{profile.language}</Badge>
                  </div>

                  <div className="space-y-1 text-xs text-[var(--text-secondary)]">
                    <div className="flex items-center gap-2 tabular-nums">
                      <Calendar className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                      <span>{profile.date}</span>
                      <Clock className="w-3.5 h-3.5 text-indigo-500 ml-1 shrink-0" />
                      <span>{profile.time.slice(0, 5)}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <MapPin className="w-3.5 h-3.5 text-[var(--accent-gold)] shrink-0" />
                      <span className="truncate">{profile.place_name}</span>
                    </div>
                  </div>

                  {chart && (
                    <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[var(--border-subtle)] text-[11px]">
                      <div className="p-2 rounded-xl bg-[var(--bg-elevated)]">
                        <div className="text-[var(--text-secondary)]">{t('dash_lagna_label')}</div>
                        <div className="font-semibold text-[var(--text-primary)] truncate">
                          {getSignLabel(chart.ascendant.sign_index, lang)}
                        </div>
                      </div>
                      {moon && (
                        <div className="p-2 rounded-xl bg-[var(--bg-elevated)]">
                          <div className="text-[var(--text-secondary)]">{t('dash_moon_label')}</div>
                          <div className="font-semibold text-[var(--text-primary)] truncate">
                            {getSignLabel(moon.sign_index, lang)}
                          </div>
                        </div>
                      )}
                      {moon && (
                        <div className="p-2 rounded-xl bg-[var(--bg-elevated)]">
                          <div className="text-[var(--text-secondary)]">{t('chart_nakshatra')}</div>
                          <div className="font-semibold text-[var(--text-primary)] truncate">
                            {getLocalizedNakshatra(moon, lang)} ({moon.pada})
                          </div>
                        </div>
                      )}
                      {maha && (
                        <div className="p-2 rounded-xl bg-[var(--bg-elevated)]">
                          <div className="text-[var(--text-secondary)]">{t('dash_dasha_label')}</div>
                          <div className="font-semibold text-[var(--accent-gold)] truncate">
                            {getPlanetName(maha.lord, lang)}
                            {antar ? ` / ${getPlanetName(antar.lord, lang)}` : ''}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between pt-3 border-t border-[var(--border-subtle)]">
                  <Link
                    to={`/profiles/${profile.id}/chart`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-colors"
                  >
                    <Compass className="w-3.5 h-3.5" />
                    {t('dash_view_chart')}
                  </Link>
                  <button
                    type="button"
                    disabled={deletingId === profile.id}
                    onClick={() => handleDelete(profile.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-2 rounded-xl text-xs font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 disabled:opacity-50 transition-colors"
                    aria-label={t('dash_delete')}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    {t('dash_delete')}
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </MotionFade>
  );
};
