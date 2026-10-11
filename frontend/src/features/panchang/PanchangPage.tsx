/**
 * Daily Panchang Page component.
 * Displays Tithi, Vara, Nakshatra, Yoga, and Karana with sunrise and sunset timings.
 */
import React from 'react';

// TODO: Connect with panchangApi.get

export const PanchangPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Vedic Panchang</h1>
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 text-center">
          <p className="text-xs text-slate-400">Tithi</p>
          <p className="text-sm font-semibold text-white mt-1">Shukla Pratipada</p>
        </div>
        <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 text-center">
          <p className="text-xs text-slate-400">Vara</p>
          <p className="text-sm font-semibold text-white mt-1">Sunday (Ravivara)</p>
        </div>
        <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 text-center">
          <p className="text-xs text-slate-400">Nakshatra</p>
          <p className="text-sm font-semibold text-white mt-1">Ashwini</p>
        </div>
        <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 text-center">
          <p className="text-xs text-slate-400">Yoga</p>
          <p className="text-sm font-semibold text-white mt-1">Vishkambha</p>
        </div>
        <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 text-center">
          <p className="text-xs text-slate-400">Karana</p>
          <p className="text-sm font-semibold text-white mt-1">Kimstughna</p>
        </div>
      </div>
    </div>
  );
};
