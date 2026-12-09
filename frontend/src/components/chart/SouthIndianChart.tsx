/**
 * South Indian square chart drawing component (fixed signs, moving houses).
 */
import React from 'react';

export const SouthIndianChart: React.FC = () => {
  return (
    <div className="w-full aspect-square max-w-md mx-auto grid grid-cols-4 grid-rows-4 border-2 border-indigo-500/60 bg-white dark:bg-slate-950 rounded-xl overflow-hidden text-xs">
      <div className="border border-slate-200 dark:border-slate-800 p-2">Pisces</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Aries</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Taurus</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Gemini</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Aquarius</div>
      <div className="col-span-2 row-span-2 flex items-center justify-center bg-slate-50 dark:bg-slate-900/50 text-slate-500 dark:text-slate-400 font-semibold">
        D1 Rashi Chakra
      </div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Cancer</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Capricorn</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Leo</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Sagittarius</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Scorpio</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Libra</div>
      <div className="border border-slate-200 dark:border-slate-800 p-2">Virgo</div>
    </div>
  );
};
