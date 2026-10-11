/**
 * Individual dated timeline event entry component.
 */
import React from 'react';

// TODO: Display event type, interpretation, and rule citations

export const TimelineEntry: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800 flex items-start space-x-4">
      <div className="px-3 py-1 bg-indigo-950 text-indigo-400 rounded-lg text-xs font-semibold">
        2026-10-15
      </div>
      <div className="flex-1">
        <h4 className="text-sm font-semibold text-white">Jupiter Antardasha Transition</h4>
        <p className="text-xs text-slate-400 mt-1">Period of academic advancement, leadership responsibility, and spiritual curiosity.</p>
      </div>
    </div>
  );
};
