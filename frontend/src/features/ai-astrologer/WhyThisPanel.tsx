/**
 * "Why This?" Explainability panel.
 * Discloses the deterministic astrological logic, planet placements, and triggered rule conditions.
 */
import React from 'react';

// TODO: Render factor derivation steps

export const WhyThisPanel: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800">
      <h3 className="text-sm font-semibold text-white mb-2">Why This Reading?</h3>
      <ul className="text-xs text-slate-300 space-y-1.5 list-disc list-inside">
        <li>Natal Jupiter is in Aries aspecting the 10th house.</li>
        <li>Current Mahadasha lord is active in Kendra.</li>
        <li>Zero fatalistic claims; outcome depends on effort and timing.</li>
      </ul>
    </div>
  );
};
