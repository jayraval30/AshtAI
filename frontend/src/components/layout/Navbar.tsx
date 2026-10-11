/**
 * Global navigation header component.
 */
import React from 'react';
import { Compass } from 'lucide-react';

// TODO: Connect active route indicators and profile avatar dropdown

export const Navbar: React.FC = () => {
  return (
    <header className="border-b border-slate-800 bg-slate-900/60 backdrop-blur sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-xl bg-indigo-600 text-white">
            <Compass className="w-5 h-5" />
          </div>
          <span className="font-bold text-lg text-white">Astro Platform</span>
        </div>
      </div>
    </header>
  );
};
