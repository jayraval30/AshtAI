/**
 * Formatted answer card displaying the AI astrologer interpretation, active time period, and citations.
 */
import React from 'react';

// TODO: Render rule badges and limitation disclosures

export const AnswerCard: React.FC = () => {
  return (
    <div className="p-4 bg-slate-800/80 rounded-xl border border-slate-700 space-y-2">
      <div className="flex items-center justify-between text-xs text-indigo-400">
        <span>AI Interpretation</span>
        <span>Period: Current Mahadasha</span>
      </div>
      <p className="text-sm text-slate-200 leading-relaxed">
        Your 10th house is aspected by Jupiter, indicating leadership responsibilities and favorable career growth in advisory or strategic roles.
      </p>
      <div className="pt-2 flex flex-wrap gap-1.5 text-xs">
        <span className="px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 border border-indigo-800">
          Rule: RULE_JUP_H10_CAREER
        </span>
        <span className="px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800">
          Source: BPHS_CH24
        </span>
      </div>
    </div>
  );
};
