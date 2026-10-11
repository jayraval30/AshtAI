/**
 * Classical scripture sources panel.
 * Lists the exact shlokas, verses, and translations retrieved from pgvector RAG.
 */
import React from 'react';

// TODO: Display source text chunks on click

export const SourcesPanel: React.FC = () => {
  return (
    <div className="p-4 bg-slate-900 rounded-xl border border-slate-800">
      <h3 className="text-sm font-semibold text-white mb-2">Classical Sources</h3>
      <div className="p-3 bg-slate-800 rounded-lg text-xs space-y-1">
        <p className="font-medium text-amber-400">Brihat Parashara Hora Shastra, Ch. 24</p>
        <p className="text-slate-300 italic">"When Jupiter occupies or aspects the 10th house, the native attains fame, virtue, and status..."</p>
      </div>
    </div>
  );
};
