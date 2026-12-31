/**
 * Geocoding place search autocomplete input backed by GET /api/v1/places?q=.
 * Debounces typing by 300ms, searches from 2 characters, displays "Name, State, Country",
 * fills lat/lon/timezone on selection, and handles loading, empty, and error states.
 */
import React, { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AlertCircle, MapPin, Search } from 'lucide-react';
import { profilesApi } from '../../api/profiles.api.ts';
import { useDebounce } from '../../hooks/useDebounce.ts';
import type { PlaceResult } from '../../types/user.ts';

interface PlaceSearchProps {
  value: string;
  onChangeText: (value: string) => void;
  onSelectPlace: (place: PlaceResult) => void;
}

export const PlaceSearch: React.FC<PlaceSearchProps> = ({
  value,
  onChangeText,
  onSelectPlace,
}) => {
  const { t } = useTranslation();
  const [results, setResults] = useState<PlaceResult[]>([]);
  const [open, setOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Track the currently selected place label (or initial pre-filled value)
  // so no search fires and "No matching cities found" never shows while selected.
  const selectedTextRef = useRef<string | null>(value.trim() ? value : null);
  const containerRef = useRef<HTMLDivElement>(null);

  const debouncedQuery = useDebounce(value, 300);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    if (selectedTextRef.current !== null && debouncedQuery === selectedTextRef.current) {
      setOpen(false);
      return;
    }

    const q = debouncedQuery.trim();
    if (q.length < 2) {
      setResults([]);
      setError(null);
      setOpen(false);
      return;
    }

    let cancelled = false;
    setSearching(true);
    setError(null);
    setOpen(true);

    profilesApi
      .searchPlaces(q)
      .then((data) => {
        if (!cancelled && selectedTextRef.current === null) {
          setResults(data);
          setError(null);
          setOpen(true);
        }
      })
      .catch((err) => {
        if (!cancelled && selectedTextRef.current === null) {
          setResults([]);
          setError(err instanceof Error ? err.message : t('form_search_error'));
          setOpen(true);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setSearching(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [debouncedQuery, t]);

  const handleSelect = (place: PlaceResult) => {
    selectedTextRef.current = place.name;
    setResults([]);
    setError(null);
    setOpen(false);
    onSelectPlace(place);
  };

  return (
    <div ref={containerRef} className="relative">
      <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
        {t('form_place')}
      </label>
      <div className="relative">
        <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          type="text"
          required
          value={value}
          onChange={(e) => {
            const next = e.target.value;
            if (selectedTextRef.current !== null && next !== selectedTextRef.current) {
              selectedTextRef.current = null;
            }
            onChangeText(next);
          }}
          onFocus={() => {
            if (selectedTextRef.current === null && (results.length > 0 || error !== null)) {
              setOpen(true);
            }
          }}
          placeholder={t('form_place_placeholder')}
          className="w-full pl-9 pr-3.5 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      {open && selectedTextRef.current === null && (
        <div className="absolute z-30 mt-1.5 w-full rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-lg max-h-60 overflow-y-auto">
          {searching ? (
            <div className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400">
              {t('form_searching')}
            </div>
          ) : error ? (
            <div className="px-4 py-3 text-xs text-rose-600 dark:text-rose-400 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{t('form_search_error')}</span>
            </div>
          ) : results.length === 0 ? (
            <div className="px-4 py-3 text-xs text-slate-500 dark:text-slate-400">
              {t('form_no_places')}
            </div>
          ) : (
            results.map((item, idx) => (
              <button
                key={`${item.id || item.name}-${idx}`}
                type="button"
                onClick={() => handleSelect(item)}
                className="w-full text-left px-3.5 py-2.5 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 transition-colors flex items-start gap-2.5 border-b last:border-b-0 border-slate-100 dark:border-slate-700/60"
              >
                <MapPin className="w-4 h-4 text-amber-500 mt-0.5 shrink-0" />
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-900 dark:text-white truncate">
                    {item.name}
                  </div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">
                    {item.lat.toFixed(4)}, {item.lon.toFixed(4)} · {item.timezone}
                  </div>
                </div>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
};
