/**
 * South Indian chart drawing component (fixed signs, moving houses).
 */
import React from 'react';
import { PlanetGlyph } from './PlanetGlyph.tsx';

// TODO: Map 12 fixed sign boxes with dynamic planets and Lagna marker

export const SouthIndianChart: React.FC = () => {
  return (
    <div className="w-full aspect-square max-w-md mx-auto grid grid-cols-4 grid-rows-4 border-2 border-indigo-500/60 bg-slate-950 p-1 gap-1 rounded-xl">
      {/* 12 Outer perimeter boxes for South Indian format */}
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Pisces</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Aries (Asc)</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Taurus</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Gemini</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Aquarius</div>
      <div className="col-span-2 row-span-2 flex items-center justify-center text-xs text-slate-500 font-semibold">South Indian Chart</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Cancer</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Capricorn</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Leo</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Sagittarius</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Scorpio</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Libra</div>
      <div className="border border-slate-700 p-2 flex flex-col justify-between text-xs">Virgo</div>
    </div>
  );
};
