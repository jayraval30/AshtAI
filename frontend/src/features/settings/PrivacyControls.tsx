/**
 * Privacy controls component (data export and account deletion).
 */
import React from 'react';

// TODO: Connect with /api/v1/me/export and /api/v1/me DELETE

export const PrivacyControls: React.FC = () => {
  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
      <h3 className="text-lg font-semibold text-white">Privacy & Data Governance</h3>
      <p className="text-xs text-slate-400">
        Your birth data is encrypted and private. You can export all records or exercise your right to permanent erasure at any time.
      </p>
      <div className="flex space-x-3">
        <button className="px-4 py-2 bg-slate-800 hover:bg-slate-700 rounded-lg text-xs font-semibold text-slate-200">
          Export My Data (JSON)
        </button>
        <button className="px-4 py-2 bg-rose-950/50 hover:bg-rose-900/50 text-rose-400 border border-rose-800/50 rounded-lg text-xs font-semibold">
          Delete My Account
        </button>
      </div>
    </div>
  );
};
