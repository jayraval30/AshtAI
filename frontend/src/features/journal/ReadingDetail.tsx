/**
 * Reading Detail component inside journal.
 * Shows historical questions asked, snapshot used, and generated interpretation.
 */
import React from 'react';

// TODO: Display snapshot version metadata and question context

export const ReadingDetail: React.FC = () => {
  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-3">
      <h3 className="text-lg font-semibold text-white">Past Reading: Career Direction</h3>
      <p className="text-xs text-slate-500">Recorded on 2026-09-01 • Engine: engine_v1.0.0</p>
      <p className="text-sm text-slate-300">
        "Expect significant restructuring in job responsibilities coinciding with transit Saturn."
      </p>
    </div>
  );
};
