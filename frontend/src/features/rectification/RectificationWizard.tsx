/**
 * Birth Time Rectification Wizard component.
 * Guides users through life milestone questionnaires to refine uncertain birth times.
 */
import React from 'react';

// TODO: Connect with /api/v1/rectification endpoint

export const RectificationWizard: React.FC = () => {
  return (
    <div className="max-w-2xl mx-auto p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
      <h2 className="text-2xl font-bold text-white">Birth Time Rectification Wizard</h2>
      <p className="text-sm text-slate-400">
        If you are unsure of your exact birth minute, input significant life milestone dates (marriage, education, major relocations) to analyze Ascendant boundary conditions.
      </p>
      {/* TODO: Add multi-step wizard questions */}
      <button className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-sm font-semibold text-white">
        Start Rectification Analysis
      </button>
    </div>
  );
};
