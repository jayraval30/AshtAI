/**
 * Main application shell wrapping views with global Navbar and Footer.
 */
import React from 'react';
import { Footer } from './Footer.tsx';
import { Navbar } from './Navbar.tsx';

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100 print:bg-white print:text-slate-900 flex flex-col transition-colors duration-200">
      <Navbar />
      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 py-8 print:max-w-none print:p-0 w-full">
        {children}
      </main>
      <Footer />
    </div>
  );
};
