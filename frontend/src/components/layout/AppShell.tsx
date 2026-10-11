/**
 * Main application shell wrapping views with global Navbar, Sidebar, and Footer.
 */
import React from 'react';
import { Navbar } from './Navbar.tsx';
import { Footer } from './Footer.tsx';

// TODO: Support collapsible sidebar for mobile responsive views

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <Navbar />
      <main className="flex-1 max-w-7xl mx-auto px-6 py-8 w-full">
        {children}
      </main>
      <Footer />
    </div>
  );
};
