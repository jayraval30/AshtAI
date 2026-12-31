/**
 * Interactive South Indian square chart (fixed signs Pisces..Aquarius clockwise,
 * moving Ascendant). Supports hovering planets to highlight aspects & lordships,
 * clicking a house/sign to open the detail drawer, and (R)/(C)/dignity markers.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { getPlanetAbbr, getSignLabel } from '../../lib/astroLocale.ts';
import { getAspectedHouses, getLordshipHouses } from '../../lib/parashariHelpers.ts';
import type { HouseOut, PlanetOut } from '../../types/chart.ts';

// 4x4 grid cells mapped to fixed sign_index (0=Aries..11=Pisces), null = center box
const SOUTH_GRID: (number | null)[][] = [
  [11, 0, 1, 2],
  [10, null, null, 3],
  [9, null, null, 4],
  [8, 7, 6, 5],
];

interface SouthIndianChartProps {
  houses: HouseOut[];
  planets: Record<string, PlanetOut>;
  selectedHouse: number | null;
  onSelectHouse?: (house: number) => void;
  hoveredPlanet?: string | null;
  onHoverPlanet?: (planetName: string | null) => void;
  title?: string;
}

function formatPlanetChip(p: PlanetOut, lang: string): string {
  const markers: string[] = [];
  if (p.retrograde) markers.push('R');
  if (p.combust) markers.push('C');
  if (p.dignity === 'exalted') markers.push('↑');
  if (p.dignity === 'debilitated') markers.push('↓');
  const suffix = markers.length > 0 ? `(${markers.join(',')})` : '';
  return `${getPlanetAbbr(p.name, lang)}${suffix}`;
}

export const SouthIndianChart: React.FC<SouthIndianChartProps> = ({
  houses,
  planets,
  selectedHouse,
  onSelectHouse,
  hoveredPlanet = null,
  onHoverPlanet,
  title = 'D1',
}) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const signToHouse = new Map<number, number>();
  houses.forEach((h) => signToHouse.set(h.sign_index, h.house));

  const planetsBySign = new Map<number, PlanetOut[]>();
  Object.values(planets).forEach((p) => {
    const list = planetsBySign.get(p.sign_index) || [];
    list.push(p);
    planetsBySign.set(p.sign_index, list);
  });

  const hoveredObj = hoveredPlanet ? planets[hoveredPlanet] : undefined;
  const aspectedSet = new Set(hoveredObj ? getAspectedHouses(hoveredObj) : []);
  const lordshipSet = new Set(hoveredPlanet ? getLordshipHouses(hoveredPlanet, houses) : []);

  return (
    <div className="w-full max-w-[440px] mx-auto aspect-square rounded-2xl border-2 border-indigo-500/70 dark:border-amber-400/45 bg-amber-50/40 dark:bg-[#0B1022] overflow-hidden shadow-inner p-1">
      <div className="grid grid-cols-4 grid-rows-4 gap-0.5 w-full h-full relative">
        {SOUTH_GRID.flatMap((row, rIdx) =>
          row.map((signIdx, cIdx) => {
            if (signIdx === null) {
              if (rIdx === 1 && cIdx === 1) {
                return (
                  <div
                    key="center-box"
                    className="col-span-2 row-span-2 flex flex-col items-center justify-center text-center p-3 rounded-lg bg-[var(--bg-surface)]/80 border border-[var(--border-subtle)]"
                  >
                    <span className="font-display text-lg font-bold text-[var(--text-primary)]">
                      {title}
                    </span>
                    <span className="text-[11px] text-[var(--text-secondary)] mt-0.5">
                      {t('chart_south_label')}
                    </span>
                  </div>
                );
              }
              return null;
            }

            const houseNum = signToHouse.get(signIdx) ?? 1;
            const isAsc = houseNum === 1;
            const isSelected = selectedHouse === houseNum;
            const isAspected = aspectedSet.has(houseNum);
            const isLordship = lordshipSet.has(houseNum);
            const cellPlanets = planetsBySign.get(signIdx) || [];

            let bg = 'bg-[var(--bg-surface)]/70 hover:bg-indigo-500/10';
            if (isSelected) bg = 'bg-indigo-500/20';
            else if (isAspected && isLordship) bg = 'bg-amber-500/20';
            else if (isAspected) bg = 'bg-violet-500/15';
            else if (isLordship) bg = 'bg-amber-500/12';

            return (
              <div
                key={`sign-${signIdx}`}
                role="button"
                tabIndex={0}
                onClick={() => onSelectHouse?.(houseNum)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectHouse?.(houseNum);
                  }
                }}
                aria-label={`${getSignLabel(signIdx, lang)} (${t('chart_house')} ${houseNum})`}
                className={`p-1.5 rounded-md border border-slate-300/80 dark:border-slate-700/80 flex flex-col justify-between cursor-pointer transition-colors ${bg}`}
              >
                <div className="flex items-center justify-between gap-1 text-[10px]">
                  <span className="font-semibold text-amber-700 dark:text-amber-400 truncate">
                    {getSignLabel(signIdx, lang).slice(0, 3)}
                  </span>
                  <span className="font-mono text-[9.5px] text-[var(--text-secondary)]">
                    {isAsc ? 'Asc' : `H${houseNum}`}
                  </span>
                </div>

                <div className="flex flex-wrap gap-1 mt-1">
                  {cellPlanets.map((p) => (
                    <span
                      key={p.name}
                      onMouseEnter={() => onHoverPlanet?.(p.name)}
                      onMouseLeave={() => onHoverPlanet?.(null)}
                      className={`text-[10px] font-semibold leading-tight px-1 rounded ${
                        hoveredPlanet === p.name
                          ? 'bg-amber-500/25 text-amber-800 dark:text-amber-200'
                          : 'text-[var(--text-primary)]'
                      }`}
                    >
                      {formatPlanetChip(p, lang)}
                    </span>
                  ))}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
