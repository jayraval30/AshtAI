/**
 * Global footer component with copyright and disclaimer notes.
 */
import React from 'react';

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-slate-900 py-6 text-center text-xs text-slate-500">
      <p>© 2026 Astro Platform. Vedic calculations powered by Swiss Ephemeris.</p>
    </footer>
  );
};
