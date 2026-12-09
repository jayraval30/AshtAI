/**
 * North Indian diamond chart SVG component (D1: fixed houses 1..12, moving signs).
 * Displays (sign_index + 1) in each house and localized planet abbreviations with (R) marker.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';
import { getPlanetAbbr } from '../../lib/astroLocale.ts';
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
}

export const NorthIndianChart: React.FC<NorthIndianChartProps> = ({
  houses,
  planets,
  selectedHouse,
  onSelectHouse,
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

  const formatPlanetRow = (list: PlanetOut[]) =>
    list.map((p) => `${getPlanetAbbr(p.name, lang)}${p.retrograde ? '(R)' : ''}`);

  return (
    <div className="w-full max-w-[440px] mx-auto aspect-square rounded-xl border-2 border-indigo-500/70 dark:border-indigo-400/50 bg-amber-50/40 dark:bg-slate-950 overflow-hidden shadow-inner">
      <svg viewBox="0 0 400 400" className="w-full h-full select-none">
        {HOUSE_GEOMETRIES.map((geom) => {
          const houseData = houseMap.get(geom.house);
          const signNumber = houseData ? houseData.sign_index + 1 : geom.house;
          const housePlanets = planetsByHouse.get(geom.house) || [];
          const labels = formatPlanetRow(housePlanets);
          const isSelected = selectedHouse === geom.house;

          // Split into lines of at most 2 planets so crowded houses stay legible
          const lines: string[] = [];
          for (let i = 0; i < labels.length; i += 2) {
            lines.push(labels.slice(i, i + 2).join(' '));
          }

          return (
            <g
              key={geom.house}
              onClick={() => onSelectHouse?.(geom.house)}
              className="cursor-pointer group"
            >
              <polygon
                points={geom.points}
                className={`transition-colors stroke-slate-400 dark:stroke-slate-700 stroke-[1.2] ${
                  isSelected
                    ? 'fill-indigo-500/20 dark:fill-indigo-500/25'
                    : 'fill-transparent hover:fill-indigo-500/10'
                }`}
              />
              {/* Sign number (1..12) */}
              <text
                x={geom.signX}
                y={geom.signY}
                textAnchor="middle"
                dominantBaseline="middle"
                className="fill-amber-600 dark:fill-amber-400 text-[12px] font-bold"
              >
                {signNumber}
              </text>
              {/* Planets in this house */}
              {lines.length > 0 && (
                <text
                  x={geom.planetX}
                  y={geom.planetY - ((lines.length - 1) * 7)}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  className="fill-slate-800 dark:fill-slate-100 text-[11px] font-semibold"
                >
                  {lines.map((line, idx) => (
                    <tspan key={idx} x={geom.planetX} dy={idx === 0 ? 0 : 14}>
                      {line}
                    </tspan>
                  ))}
                </text>
              )}
            </g>
          );
        })}

        {/* Outer frame + classic diamond border accent */}
        <rect
          x="1"
          y="1"
          width="398"
          height="398"
          fill="none"
          className="stroke-indigo-500/70 dark:stroke-indigo-400/60 stroke-2 pointer-events-none"
        />
        <polygon
          points="200,0 400,200 200,400 0,200"
          fill="none"
          className="stroke-indigo-500/60 dark:stroke-indigo-400/50 stroke-[1.5] pointer-events-none"
        />
      </svg>
    </div>
  );
};
