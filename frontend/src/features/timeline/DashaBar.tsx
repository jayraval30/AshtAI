/**
 * Visual Gantt-style horizontal progression bar for Vimshottari Mahadasha and Antardasha periods.
 */
import React from 'react';

// TODO: Render proportional colored segments based on dasha duration

export const DashaBar: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 space-y-2">
      <h3 className="text-sm font-semibold text-white">Vimshottari Dasha Progression</h3>
      <div className="h-4 bg-slate-800 rounded-full flex overflow-hidden">
        <div className="w-1/4 bg-amber-500" title="Sun"></div>
        <div className="w-1/3 bg-indigo-500" title="Moon"></div>
        <div className="w-1/6 bg-rose-500" title="Mars"></div>
        <div className="w-1/4 bg-emerald-500" title="Rahu"></div>
      </div>
      <div className="flex justify-between text-xs text-slate-500">
        <span>Birth</span>
        <span>Current: Moon-Jupiter</span>
        <span>120 Years</span>
      </div>
    </div>
  );
};
