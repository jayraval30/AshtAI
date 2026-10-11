/**
 * North Indian diamond chart drawing component (fixed houses, moving signs).
 */
import React from 'react';
import { PlanetGlyph } from './PlanetGlyph.tsx';

// TODO: Render diamond geometry via SVG with clickable house polygons

export const NorthIndianChart: React.FC = () => {
  return (
    <div className="w-full aspect-square max-w-md mx-auto relative border-2 border-indigo-500/60 bg-slate-950 rounded-xl overflow-hidden">
      <svg viewBox="0 0 400 400" className="w-full h-full stroke-slate-700 stroke-1 fill-none">
        {/* Diamond diagonals and quadrants */}
        <line x1="0" y1="0" x2="400" y2="400" />
        <line x1="400" y1="0" x2="0" y2="400" />
        <polygon points="200,0 400,200 200,400 0,200" className="stroke-indigo-500/80 stroke-2" />
        {/* Lagna diamond center */}
        <text x="200" y="120" textAnchor="middle" className="fill-amber-400 text-xs font-semibold">1 (Lagna)</text>
      </svg>
    </div>
  );
};
