/**
 * Real-world outcome report input form.
 * Captures user feedback on whether a reading's indicated trend materialized in reality.
 */
import React, { useState } from 'react';

// TODO: Connect with journalApi.reportOutcome

export const OutcomeForm: React.FC = () => {
  const [outcome, setOutcome] = useState('');
  const [rating, setRating] = useState(5);

  return (
    <form className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
      <h3 className="text-lg font-semibold text-white">Record Real-World Outcome</h3>
      <p className="text-xs text-slate-400">
        Help us calibrate astrological rules by logging what actually occurred.
      </p>
      <textarea
        value={outcome}
        onChange={(e) => setOutcome(e.target.value)}
        placeholder="Describe the real-world outcome..."
        className="w-full h-24 p-3 bg-slate-800 border border-slate-700 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500"
      />
      <button className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-sm font-semibold text-white">
        Submit Outcome
      </button>
    </form>
  );
};
