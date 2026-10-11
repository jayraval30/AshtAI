/**
 * Detailed planetary attributes panel (dignity, longitude, nakshatra, pada, retrograde).
 */
import React from 'react';

// TODO: Display active selected planet data

export const PlanetDetail: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800">
      <h4 className="text-sm font-semibold text-slate-300 mb-2">Planetary Positions</h4>
      <p className="text-xs text-slate-400">Select a planet in the chart to inspect details.</p>
    </div>
  );
};
