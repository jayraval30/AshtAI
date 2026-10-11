/**
 * Birth details input form component.
 * Collects name, birth date, exact time, and resolves place via PlaceSearch.
 */
import React from 'react';
import { PlaceSearch } from './PlaceSearch.tsx';

// TODO: Validate date and time inputs

export const BirthForm: React.FC = () => {
  return (
    <form className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
      <h3 className="text-lg font-semibold text-white">Enter Birth Details</h3>
      <PlaceSearch />
    </form>
  );
};
