/**
 * Interactive North Indian diamond chart SVG component (fixed houses 1..12, moving signs).
 * Supports hovering a planet to highlight its aspects & lordships, clicking a house
 * to inspect details, and shows (R), (C), and dignity markers.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { getPlanetAbbr } from '../../lib/astroLocale.ts';
import { getAspectedHouses, getLordshipHouses } from '../../lib/parashariHelpers.ts';
import type { HouseOut, PlanetOut } from '../../types/chart.ts';

interface HouseGeometry {
  house: number;
  points: string;
  signX: number;
  signY: number;
  planetX: number;
  planetY: number;
}

const HOUSE_GEOMETRIES: HouseGeometry[] = [
  { house: 1, points: '200,0 300,100 200,200 100,100', signX: 200, signY: 178, planetX: 200, planetY: 94 },
  { house: 2, points: '0,0 200,0 100,100', signX: 100, signY: 82, planetX: 100, planetY: 36 },
  { house: 3, points: '0,0 100,100 0,200', signX: 80, signY: 104, planetX: 36, planetY: 100 },
  { house: 4, points: '100,100 200,200 100,300 0,200', signX: 176, signY: 204, planetX: 94, planetY: 200 },
  { house: 5, points: '0,200 100,300 0,400', signX: 80, signY: 304, planetX: 36, planetY: 300 },
  { house: 6, points: '100,300 200,400 0,400', signX: 100, signY: 326, planetX: 100, planetY: 366 },
  { house: 7, points: '200,200 300,300 200,400 100,300', signX: 200, signY: 228, planetX: 200, planetY: 306 },
  { house: 8, points: '300,300 400,400 200,400', signX: 300, signY: 326, planetX: 300, planetY: 366 },
  { house: 9, points: '400,200 400,400 300,300', signX: 320, signY: 304, planetX: 364, planetY: 300 },
  { house: 10, points: '200,200 300,100 400,200 300,300', signX: 224, signY: 204, planetX: 306, planetY: 200 },
  { house: 11, points: '400,0 400,200 300,100', signX: 320, signY: 104, planetX: 364, planetY: 100 },
  { house: 12, points: '200,0 400,0 300,100', signX: 300, signY: 82, planetX: 300, planetY: 36 },
];

interface NorthIndianChartProps {
  houses: HouseOut[];
  planets: Record<string, PlanetOut>;
  selectedHouse: number | null;
  onSelectHouse?: (house: number) => void;
  hoveredPlanet?: string | null;
  onHoverPlanet?: (planetName: string | null) => void;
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

export const NorthIndianChart: React.FC<NorthIndianChartProps> = ({
  houses,
  planets,
  selectedHouse,
  onSelectHouse,
  hoveredPlanet = null,
  onHoverPlanet,
}) => {
  const { i18n } = useTranslation();
  const lang = i18n.language;

  const houseMap = new Map<number, HouseOut>();
  houses.forEach((h) => houseMap.set(h.house, h));

  const planetsByHouse = new Map<number, PlanetOut[]>();
  Object.values(planets).forEach((p) => {
    const list = planetsByHouse.get(p.house) || [];
    list.push(p);
    planetsByHouse.set(p.house, list);
  });

  const hoveredObj = hoveredPlanet ? planets[hoveredPlanet] : undefined;
  const aspectedSet = new Set(hoveredObj ? getAspectedHouses(hoveredObj) : []);
  const lordshipSet = new Set(hoveredPlanet ? getLordshipHouses(hoveredPlanet, houses) : []);

  return (
    <div className="w-full max-w-[440px] mx-auto aspect-square rounded-2xl border-2 border-indigo-500/70 dark:border-amber-400/45 bg-amber-50/40 dark:bg-[#0B1022] overflow-hidden shadow-inner">
      <svg viewBox="0 0 400 400" className="w-full h-full select-none">
        {HOUSE_GEOMETRIES.map((geom) => {
          const houseData = houseMap.get(geom.house);
          const signNumber = houseData ? houseData.sign_index + 1 : geom.house;
          const housePlanets = planetsByHouse.get(geom.house) || [];
          const isSelected = selectedHouse === geom.house;
          const isAspected = aspectedSet.has(geom.house);
          const isLordship = lordshipSet.has(geom.house);

          let fillClass = 'fill-transparent hover:fill-indigo-500/10';
          if (isSelected) {
            fillClass = 'fill-indigo-500/20 dark:fill-indigo-500/25';
          } else if (isAspected && isLordship) {
            fillClass = 'fill-amber-500/20 dark:fill-amber-400/20';
          } else if (isAspected) {
            fillClass = 'fill-violet-500/18 dark:fill-violet-400/20';
          } else if (isLordship) {
            fillClass = 'fill-amber-500/15 dark:fill-amber-400/15';
          }

          // Group planets into rows of 2 for legibility
          const rows: PlanetOut[][] = [];
          for (let i = 0; i < housePlanets.length; i += 2) {
            rows.push(housePlanets.slice(i, i + 2));
          }

          return (
            <g
              key={geom.house}
              onClick={() => onSelectHouse?.(geom.house)}
              className="cursor-pointer"
            >
              <polygon
                points={geom.points}
                className={`transition-colors stroke-slate-400/80 dark:stroke-slate-700 stroke-[1.2] ${fillClass}`}
              />
              {/* Sign number (1..12) */}
              <text
                x={geom.signX}
                y={geom.signY}
                textAnchor="middle"
                dominantBaseline="middle"
                className="fill-amber-700 dark:fill-amber-400 text-[12px] font-bold tabular-nums pointer-events-none"
              >
                {signNumber}
              </text>

              {/* Planets in this house */}
              {rows.map((row, rowIdx) => {
                const y = geom.planetY - ((rows.length - 1) * 7) + rowIdx * 14;
                return row.map((p, colIdx) => {
                  const xOffset = row.length === 2 ? (colIdx === 0 ? -20 : 20) : 0;
                  const isHovered = hoveredPlanet === p.name;
                  return (
                    <text
                      key={p.name}
                      x={geom.planetX + xOffset}
                      y={y}
                      textAnchor="middle"
                      dominantBaseline="middle"
                      onMouseEnter={() => onHoverPlanet?.(p.name)}
                      onMouseLeave={() => onHoverPlanet?.(null)}
                      className={`text-[10.5px] font-semibold transition-colors ${
                        isHovered
                          ? 'fill-amber-600 dark:fill-amber-300 font-bold'
                          : 'fill-slate-800 dark:fill-slate-100'
                      }`}
                    >
                      {formatPlanetChip(p, lang)}
                    </text>
                  );
                });
              })}
            </g>
          );
        })}

        {/* Outer frame + classic diamond border */}
        <rect
          x="1"
          y="1"
          width="398"
          height="398"
          fill="none"
          className="stroke-indigo-500/70 dark:stroke-amber-400/50 stroke-2 pointer-events-none"
        />
        <polygon
          points="200,0 400,200 200,400 0,200"
          fill="none"
          className="stroke-indigo-500/60 dark:stroke-amber-400/40 stroke-[1.5] pointer-events-none"
        />
      </svg>
    </div>
  );
};
