/**
 * Global footer component with copyright and disclaimer notes.
 */
import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-slate-200 dark:border-slate-800/80 py-5 text-center text-xs text-slate-500 dark:text-slate-400">
      <p>© 2026 NAKS Astrology. Vedic calculations powered by Swiss Ephemeris.</p>
    </footer>
  );
};
