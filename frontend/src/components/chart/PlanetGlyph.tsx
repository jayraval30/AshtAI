/**
 * Planetary symbol and abbreviation glyph component (e.g. Su, Mo, Ma, Me, Ju, Ve, Sa, Ra, Ke).
 */
import React from 'react';

// TODO: Support retrograde marker suffix (e.g. Me [R])

interface PlanetGlyphProps {
  planet: string;
  isRetrograde?: boolean;
}

export const PlanetGlyph: React.FC<PlanetGlyphProps> = ({ planet, isRetrograde }) => {
  return (
    <span className="inline-flex items-center text-xs font-semibold px-1 py-0.5 rounded bg-slate-800 text-amber-400">
      {planet.slice(0, 2)}
      {isRetrograde && <span className="text-rose-400 ml-0.5 text-[10px]">R</span>}
    </span>
  );
};
