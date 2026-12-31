/**
 * Birth Chart 12-tab Workspace:
 * Overview, Charts, Planets, Houses, Dasha, Yogas, Doshas, Strength, Reading, Remedies, Timeline, Report.
 * Features interactive North & South Indian charts (toggle), planet hover highlighting
 * (aspects & lordships), clickable House Detail Drawer, Birth-Time Sensitivity, and Calculation Passport.
 */
import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AlertTriangle,
  ArrowLeft,
  Calendar,
  Clock,
  Compass,
  FileDown,
  Layers,
  MapPin,
  Sparkles,
} from 'lucide-react';
import { chartsApi } from '../../api/charts.api.ts';
import { profilesApi } from '../../api/profiles.api.ts';
import { HouseDetailDrawer } from '../../components/chart/HouseDetailDrawer.tsx';
import { NorthIndianChart } from '../../components/chart/NorthIndianChart.tsx';
import { SouthIndianChart } from '../../components/chart/SouthIndianChart.tsx';
import {
  Badge,
  Card,
  Chip,
  EmptyState,
  ErrorState,
  MotionFade,
  Skeleton,
  StatTile,
  Tabs,
  type TabItem,
} from '../../components/ui/primitives.tsx';
import {
  formatDegreeDMS,
  getLocalizedNakshatra,
  getPlanetName,
  getSignLabel,
} from '../../lib/astroLocale.ts';
import { getAspectsReceivedByHouse, getSignLord } from '../../lib/parashariHelpers.ts';
import { SHODASHVARGA_LIST, getVargaMeta, type VargaCode } from '../../lib/vargaMeta.ts';
import type { ChartSnapshot, PlanetOut, VargaChartOut } from '../../types/chart.ts';
import type { BirthProfile } from '../../types/user.ts';
import { BirthTimeSensitivityCard } from './BirthTimeSensitivityCard.tsx';
import { CalculationPassportCard } from './CalculationPassportCard.tsx';
import { ChartReadingCard } from './ChartReadingCard.tsx';
import { DashaTable } from './DashaTable.tsx';
import { DoshasSection } from './DoshasSection.tsx';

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

type WorkspaceTab =
  | 'overview'
  | 'charts'
  | 'planets'
  | 'houses'
  | 'dasha'
  | 'yogas'
  | 'doshas'
  | 'strength'
  | 'reading'
  | 'remedies'
  | 'timeline'
  | 'report';

export const BirthChartPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const [profile, setProfile] = useState<BirthProfile | null>(null);
  const [snapshot, setSnapshot] = useState<ChartSnapshot | null>(null);
  const [vargasMap, setVargasMap] = useState<Record<string, VargaChartOut>>({});
  const [selectedVarga, setSelectedVarga] = useState<VargaCode>('D1');
  const [chartStyle, setChartStyle] = useState<'north' | 'south'>('north');
  const [selectedHouse, setSelectedHouse] = useState<number>(1);
  const [drawerOpen, setDrawerOpen] = useState<boolean>(false);
  const [hoveredPlanet, setHoveredPlanet] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      profilesApi.get(id),
      chartsApi.computeForProfile(id),
      chartsApi.getVargas(id).catch(() => null),
    ])
      .then(([prof, snap, vargasResp]) => {
        if (!cancelled) {
          setProfile(prof);
          setSnapshot(snap);
          setVargasMap(vargasResp?.vargas || snap.chart_data.vargas || {});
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
      <div className="space-y-6">
        <Skeleton className="h-28" />
        <Skeleton className="h-12" />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <Skeleton className="lg:col-span-5 h-96" />
          <Skeleton className="lg:col-span-7 h-96" />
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
        <ErrorState title={t('error_generic')} message={error || undefined} />
      </div>
    );
  }

  const chart = snapshot.chart_data;
  const orderedPlanets: PlanetOut[] = PLANET_DISPLAY_ORDER.map(
    (name) => chart.planets[name]
  ).filter((p): p is PlanetOut => Boolean(p));

  const activeVargaChart = vargasMap[selectedVarga];
  const isD1 = selectedVarga === 'D1' || !activeVargaChart;
  const activeVargaMeta = getVargaMeta(selectedVarga, lang);

  const displayedHouses = isD1 ? chart.houses : activeVargaChart.houses;
  const displayedPlanetsMap: Record<string, PlanetOut> = isD1
    ? chart.planets
    : Object.fromEntries(
        PLANET_DISPLAY_ORDER.map((pname) => {
          const body = activeVargaChart.bodies[pname];
          const base = chart.planets[pname];
          if (!body || !base) return null;
          return [
            pname,
            {
              ...base,
              sign_index: body.sign_index,
              sign: body.sign,
              sign_sa: body.sign_sa,
              house: body.house,
            },
          ];
        }).filter((entry): entry is [string, PlanetOut] => entry !== null)
      );

  const displayedOrderedPlanets: PlanetOut[] = PLANET_DISPLAY_ORDER.map(
    (name) => displayedPlanetsMap[name]
  ).filter((p): p is PlanetOut => Boolean(p));

  const selectedHouseObj = displayedHouses.find((h) => h.house === selectedHouse) || null;
  const moonPlanet = chart.planets['Moon'];

  const handleOpenHouse = (houseNum: number) => {
    setSelectedHouse(houseNum);
    setDrawerOpen(true);
  };

  const tabItems: TabItem<WorkspaceTab>[] = [
    { id: 'overview', label: t('tab_overview') },
    { id: 'charts', label: t('tab_charts') },
    { id: 'planets', label: t('tab_planets') },
    { id: 'houses', label: t('tab_houses') },
    { id: 'dasha', label: t('tab_dasha') },
    { id: 'yogas', label: t('tab_yogas') },
    { id: 'doshas', label: t('tab_doshas') },
    { id: 'strength', label: t('tab_strength') },
    { id: 'reading', label: t('tab_reading') },
    { id: 'remedies', label: t('tab_remedies') },
    { id: 'timeline', label: t('tab_timeline') },
    { id: 'report', label: t('tab_report') },
  ];

  const handleTabChange = (next: WorkspaceTab) => {
    if (next === 'report') {
      navigate(`/profiles/${snapshot.profile_id}/report`);
      return;
    }
    setActiveTab(next);
  };

  const renderChartWidget = (titleLabel: string) => (
    <Card className="p-5 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-xl font-bold text-[var(--text-primary)]">
            {titleLabel}
          </h2>
          <p className="text-[11px] text-[var(--text-secondary)] mt-0.5">
            {t('chart_hover_hint')}
          </p>
        </div>

        <div
          className="inline-flex items-center gap-1 p-1 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)]"
          role="group"
          aria-label="Chart style"
        >
          <Chip
            active={chartStyle === 'north'}
            onClick={() => setChartStyle('north')}
            className="!px-2.5 !py-1 !text-[11px]"
          >
            {t('chart_style_north')}
          </Chip>
          <Chip
            active={chartStyle === 'south'}
            onClick={() => setChartStyle('south')}
            className="!px-2.5 !py-1 !text-[11px]"
          >
            {t('chart_style_south')}
          </Chip>
        </div>
      </div>

      {chartStyle === 'north' ? (
        <NorthIndianChart
          houses={displayedHouses}
          planets={displayedPlanetsMap}
          selectedHouse={selectedHouse}
          onSelectHouse={handleOpenHouse}
          hoveredPlanet={hoveredPlanet}
          onHoverPlanet={setHoveredPlanet}
        />
      ) : (
        <SouthIndianChart
          houses={displayedHouses}
          planets={displayedPlanetsMap}
          selectedHouse={selectedHouse}
          onSelectHouse={handleOpenHouse}
          hoveredPlanet={hoveredPlanet}
          onHoverPlanet={setHoveredPlanet}
          title={selectedVarga}
        />
      )}
    </Card>
  );

  const renderPlanetsTable = () => (
    <Card className="p-5 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-display text-xl font-bold text-[var(--text-primary)]">
          {isD1
            ? t('chart_planets_title')
            : `${selectedVarga} · ${activeVargaMeta.name} — ${t('varga_planet_signs')}`}
        </h2>
        {!isD1 && activeVargaChart && (
          <Badge tone="gold">
            {t('chart_ascendant')}: {activeVargaChart.ascendant_sign_index + 1}.{' '}
            {getSignLabel(activeVargaChart.ascendant_sign_index, lang)}
          </Badge>
        )}
      </div>

      {isD1 ? (
        <div className="overflow-x-auto rounded-xl border border-[var(--border-subtle)]">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-[var(--bg-elevated)] text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="py-3 px-3.5">{t('chart_planet')}</th>
                <th className="py-3 px-3.5">{t('chart_sign')}</th>
                <th className="py-3 px-3.5">{t('chart_degree')}</th>
                <th className="py-3 px-3.5 text-center">{t('chart_house')}</th>
                <th className="py-3 px-3.5">{t('chart_nakshatra')}</th>
                <th className="py-3 px-3.5 text-center">{t('chart_pada')}</th>
                <th className="py-3 px-3.5">{t('chart_dignity')}</th>
                <th className="py-3 px-3.5 text-center">{t('chart_retrograde')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {orderedPlanets.map((p) => {
                const dignityKey = p.dignity ? `dignity_${p.dignity}` : '';
                const tone =
                  p.dignity === 'exalted' || p.dignity === 'moolatrikona' || p.dignity === 'own'
                    ? 'emerald'
                    : p.dignity === 'debilitated' || p.dignity === 'enemy'
                      ? 'amber'
                      : 'neutral';
                return (
                  <tr
                    key={p.name}
                    onMouseEnter={() => setHoveredPlanet(p.name)}
                    onMouseLeave={() => setHoveredPlanet(null)}
                    className="hover:bg-[var(--bg-elevated)]/60 transition-colors"
                  >
                    <td className="py-2.5 px-3.5 font-semibold text-[var(--text-primary)]">
                      <span className="inline-flex items-center gap-1.5">
                        {getPlanetName(p.name, lang)}
                        {p.combust && (
                          <Badge tone="amber" className="!px-1.5 !py-0 !text-[10px]">
                            {t('chart_combust_badge')}
                          </Badge>
                        )}
                      </span>
                    </td>
                    <td className="py-2.5 px-3.5 text-[var(--text-primary)]">
                      <span className="font-mono tabular-nums text-xs text-[var(--accent-gold)] mr-1.5">
                        {p.sign_index + 1}.
                      </span>
                      {getSignLabel(p.sign_index, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 font-mono tabular-nums text-xs text-[var(--text-secondary)]">
                      {formatDegreeDMS(p.deg_in_sign)}
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono tabular-nums text-xs text-[var(--text-primary)]">
                      {p.house}
                    </td>
                    <td className="py-2.5 px-3.5 text-[var(--text-primary)]">
                      {getLocalizedNakshatra(p, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono tabular-nums text-xs text-[var(--text-primary)]">
                      {p.pada}
                    </td>
                    <td className="py-2.5 px-3.5">
                      {p.dignity ? (
                        <Badge tone={tone}>{t(dignityKey, { defaultValue: p.dignity })}</Badge>
                      ) : (
                        <span className="text-xs text-[var(--text-secondary)]">—</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3.5 text-center">
                      {p.retrograde ? (
                        <Badge tone="rose">{t('chart_retro_yes')}</Badge>
                      ) : (
                        <span className="text-xs text-[var(--text-secondary)]">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[var(--border-subtle)]">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-[var(--bg-elevated)] text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                <th className="py-3 px-3.5">{t('chart_planet')}</th>
                <th className="py-3 px-3.5">{selectedVarga} {t('chart_sign')}</th>
                <th className="py-3 px-3.5 text-center">{selectedVarga} {t('chart_house')}</th>
                <th className="py-3 px-3.5">D1 {t('chart_sign')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {displayedOrderedPlanets.map((p) => {
                const d1Planet = chart.planets[p.name];
                return (
                  <tr key={p.name} className="hover:bg-[var(--bg-elevated)]/60 transition-colors">
                    <td className="py-2.5 px-3.5 font-semibold text-[var(--text-primary)]">
                      {getPlanetName(p.name, lang)}
                      {p.retrograde && (
                        <Badge tone="rose" className="ml-1.5 !px-1.5 !py-0 !text-[10px]">
                          {t('chart_retro_yes')}
                        </Badge>
                      )}
                    </td>
                    <td className="py-2.5 px-3.5 text-[var(--text-primary)]">
                      <span className="font-mono tabular-nums text-xs text-[var(--accent-gold)] mr-1.5">
                        {p.sign_index + 1}.
                      </span>
                      {getSignLabel(p.sign_index, lang)}
                    </td>
                    <td className="py-2.5 px-3.5 text-center font-mono tabular-nums text-xs text-[var(--text-primary)]">
                      {p.house}
                    </td>
                    <td className="py-2.5 px-3.5 text-xs text-[var(--text-secondary)]">
                      {d1Planet ? `${d1Planet.sign_index + 1}. ${getSignLabel(d1Planet.sign_index, lang)}` : '—'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );

  return (
    <MotionFade className="space-y-6">
      {/* Top Meta & PDF Action */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          {t('chart_back')}
        </Link>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Badge>
            {t('chart_meta_engine')}: v{snapshot.engine_version}
          </Badge>
          <Badge className="tabular-nums">
            {t('chart_meta_ayanamsa')}: {chart.ayanamsa_value.toFixed(4)}°
          </Badge>
          <Badge className="tabular-nums">
            {t('chart_meta_utc')}: {chart.utc_offset_used}
          </Badge>
          <Link
            to={`/profiles/${snapshot.profile_id}/report`}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold shadow-sm transition-colors"
          >
            <FileDown className="w-3.5 h-3.5" />
            {t('report_download_btn')}
          </Link>
        </div>
      </div>

      {/* Profile Header */}
      {profile && (
        <Card className="p-5 sm:p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold text-[var(--text-primary)]">
              {profile.name} — {t('chart_title')}
            </h1>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 mt-2 text-xs sm:text-sm text-[var(--text-secondary)]">
              <span className="inline-flex items-center gap-1.5 tabular-nums">
                <Calendar className="w-4 h-4 text-indigo-500" />
                {profile.date}
              </span>
              <span className="inline-flex items-center gap-1.5 tabular-nums">
                <Clock className="w-4 h-4 text-indigo-500" />
                {profile.time}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-4 h-4 text-[var(--accent-gold)]" />
                {profile.place_name} ({profile.timezone})
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 shrink-0">
            <StatTile
              label={t('chart_ascendant')}
              value={`${chart.ascendant.sign_index + 1}. ${getSignLabel(chart.ascendant.sign_index, lang)}`}
              sublabel={`${formatDegreeDMS(chart.ascendant.deg_in_sign)} · ${getLocalizedNakshatra(chart.ascendant, lang)}`}
            />
            {moonPlanet && (
              <StatTile
                label={t('dash_moon_label')}
                value={`${moonPlanet.sign_index + 1}. ${getSignLabel(moonPlanet.sign_index, lang)}`}
                sublabel={`${getLocalizedNakshatra(moonPlanet, lang)} (${t('chart_pada')} ${moonPlanet.pada})`}
              />
            )}
          </div>
        </Card>
      )}

      {/* Warnings */}
      {chart.warnings && chart.warnings.length > 0 && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-900 dark:text-amber-200 text-xs sm:text-sm space-y-1">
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

      {/* 12-Tab Workspace Bar */}
      <Tabs
        items={tabItems}
        activeId={activeTab}
        onChange={handleTabChange}
        ariaLabel={t('chart_title')}
      />

      {/* Active Tab Content */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-5">{renderChartWidget(`${selectedVarga} · ${activeVargaMeta.name}`)}</div>
            <div className="lg:col-span-7">{renderPlanetsTable()}</div>
          </div>
          {chart.sensitivity && <BirthTimeSensitivityCard sensitivity={chart.sensitivity} />}
          <CalculationPassportCard chart={chart} />
        </div>
      )}

      {activeTab === 'charts' && (
        <div className="space-y-6">
          <Card className="p-4 sm:p-5 space-y-3">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
              <div>
                <h2 className="font-display text-lg font-bold text-[var(--text-primary)]">
                  {t('varga_selector_title')}
                </h2>
                <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                  <strong className="text-[var(--accent-gold)]">
                    {selectedVarga} · {activeVargaMeta.name}
                  </strong>{' '}
                  — {activeVargaMeta.purpose}
                </p>
              </div>
              <select
                aria-label={t('varga_selector_title')}
                value={selectedVarga}
                onChange={(e) => {
                  setSelectedVarga(e.target.value as VargaCode);
                  setSelectedHouse(1);
                }}
                className="w-full md:w-80 px-3 py-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-xs sm:text-sm font-medium text-[var(--text-primary)]"
              >
                {SHODASHVARGA_LIST.map((v) => {
                  const meta = getVargaMeta(v.code, lang);
                  return (
                    <option key={v.code} value={v.code}>
                      {v.code} — {meta.name} ({meta.purpose})
                    </option>
                  );
                })}
              </select>
            </div>

            <div className="flex flex-wrap gap-1.5" role="group" aria-label={t('varga_selector_title')}>
              {SHODASHVARGA_LIST.map((v) => (
                <Chip
                  key={v.code}
                  active={selectedVarga === v.code}
                  onClick={() => {
                    setSelectedVarga(v.code);
                    setSelectedHouse(1);
                  }}
                  className="!px-2.5 !py-1"
                >
                  {v.code}
                </Chip>
              ))}
            </div>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-5">{renderChartWidget(`${selectedVarga} · ${activeVargaMeta.name}`)}</div>
            <div className="lg:col-span-7">{renderPlanetsTable()}</div>
          </div>
        </div>
      )}

      {activeTab === 'planets' && renderPlanetsTable()}

      {activeTab === 'houses' && (
        <Card className="p-5 sm:p-6 space-y-4">
          <h2 className="font-display text-xl font-bold text-[var(--text-primary)]">
            {t('tab_houses')}
          </h2>
          <div className="overflow-x-auto rounded-xl border border-[var(--border-subtle)]">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-[var(--bg-elevated)] text-[11px] font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
                  <th className="py-3 px-3.5">{t('chart_house')}</th>
                  <th className="py-3 px-3.5">{t('chart_sign')}</th>
                  <th className="py-3 px-3.5">{t('chart_house_lord')}</th>
                  <th className="py-3 px-3.5">{t('chart_occupants')}</th>
                  <th className="py-3 px-3.5">{t('chart_aspects_received')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {chart.houses.map((h) => {
                  const lord = getSignLord(h.sign_index);
                  const occ = orderedPlanets.filter((p) => p.house === h.house);
                  const aspects = getAspectsReceivedByHouse(h.house, chart.planets);
                  return (
                    <tr
                      key={h.house}
                      onClick={() => handleOpenHouse(h.house)}
                      className="cursor-pointer hover:bg-[var(--bg-elevated)]/60 transition-colors"
                    >
                      <td className="py-2.5 px-3.5 font-mono font-bold text-[var(--text-primary)]">
                        {h.house}
                      </td>
                      <td className="py-2.5 px-3.5 text-[var(--text-primary)]">
                        {h.sign_index + 1}. {getSignLabel(h.sign_index, lang)}
                      </td>
                      <td className="py-2.5 px-3.5 font-medium text-[var(--text-primary)]">
                        {getPlanetName(lord, lang)}
                      </td>
                      <td className="py-2.5 px-3.5 text-xs text-[var(--text-secondary)]">
                        {occ.length === 0
                          ? '—'
                          : occ.map((p) => getPlanetName(p.name, lang)).join(', ')}
                      </td>
                      <td className="py-2.5 px-3.5 text-xs text-[var(--text-secondary)]">
                        {aspects.length === 0
                          ? '—'
                          : aspects.map((a) => `${getPlanetName(a.planet.name, lang)} (${a.aspectNumber})`).join(', ')}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {activeTab === 'dasha' && <DashaTable dasha={chart.dasha} />}
      {activeTab === 'doshas' && <DoshasSection profileId={snapshot.profile_id} />}
      {activeTab === 'reading' && <ChartReadingCard profileId={snapshot.profile_id} />}

      {(activeTab === 'yogas' ||
        activeTab === 'strength' ||
        activeTab === 'remedies' ||
        activeTab === 'timeline') && (
        <EmptyState
          icon={
            activeTab === 'yogas' ? (
              <Sparkles className="w-5 h-5" />
            ) : activeTab === 'strength' ? (
              <Layers className="w-5 h-5" />
            ) : (
              <Compass className="w-5 h-5" />
            )
          }
          title={`${t(`tab_${activeTab}`)} — ${t('tab_stage3_title')}`}
          description={t('tab_stage3_desc')}
        />
      )}

      <HouseDetailDrawer
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        house={selectedHouseObj}
        planets={displayedPlanetsMap}
      />
    </MotionFade>
  );
};
