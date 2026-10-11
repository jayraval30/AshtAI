/**
 * House cusp and significations panel (Bhava significations, lord, occupying planets).
 */
import React from 'react';

// TODO: Display house details on selection

export const HouseDetail: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800">
      <h4 className="text-sm font-semibold text-slate-300 mb-2">House (Bhava) Details</h4>
      <p className="text-xs text-slate-400">Select a house in the chart to inspect significations.</p>
    </div>
  );
};
