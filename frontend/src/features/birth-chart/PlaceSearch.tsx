/**
 * Geocoding place search autocomplete input component.
 */
import React, { useState } from 'react';
import { useDebounce } from '../../hooks/useDebounce.ts';

// TODO: Connect with profilesApi.searchPlaces

export const PlaceSearch: React.FC = () => {
  const [query, setQuery] = useState('');
  const debouncedQuery = useDebounce(query, 300);

  return (
    <div>
      <label className="block text-xs font-medium text-slate-300 mb-1">Birth City / Place</label>
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search city (e.g. Ahmedabad, Mumbai)..."
        className="w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg text-sm text-white focus:outline-none focus:border-indigo-500"
      />
    </div>
  );
};
