/**
 * Ashtakoota Match Result display component.
 * Breaks down 36 Gunas (Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi).
 */
import React from 'react';

// TODO: Display 8 Kootas in tabular format and Mangal Dosha status

export const MatchResult: React.FC = () => {
  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
      <div className="flex justify-between items-center">
        <div>
          <h3 className="text-xl font-bold text-white">Compatibility Score: 28 / 36 Gunas</h3>
          <p className="text-xs text-emerald-400 font-semibold">Verdict: Favorable Alignment</p>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
        <div className="p-3 bg-slate-800 rounded-lg">Varna: 1 / 1</div>
        <div className="p-3 bg-slate-800 rounded-lg">Vashya: 2 / 2</div>
        <div className="p-3 bg-slate-800 rounded-lg">Tara: 3 / 3</div>
        <div className="p-3 bg-slate-800 rounded-lg">Yoni: 4 / 4</div>
        <div className="p-3 bg-slate-800 rounded-lg">Graha Maitri: 5 / 5</div>
        <div className="p-3 bg-slate-800 rounded-lg">Gana: 5 / 6</div>
        <div className="p-3 bg-slate-800 rounded-lg">Bhakoot: 0 / 7</div>
        <div className="p-3 bg-slate-800 rounded-lg">Nadi: 8 / 8</div>
      </div>
    </div>
  );
};
