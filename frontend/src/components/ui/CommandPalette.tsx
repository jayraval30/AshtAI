/**
 * Ctrl+K / Cmd+K Command Palette to jump to pages and saved birth profiles.
 */
import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Calendar, Compass, HeartHandshake, LayoutDashboard, Plus, Search, User } from 'lucide-react';
import type { BirthProfile } from '../../types/user.ts';

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  profiles: BirthProfile[];
  isAuthenticated: boolean;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  open,
  onClose,
  profiles,
  isAuthenticated,
}) => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [query, setQuery] = useState('');

  useEffect(() => {
    if (!open) {
      setQuery('');
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const items = useMemo(() => {
    const pages = isAuthenticated
      ? [
          { label: t('nav_dashboard'), to: '/dashboard', icon: LayoutDashboard, group: t('cmd_pages') },
          { label: t('nav_new_profile'), to: '/profiles/new', icon: Plus, group: t('cmd_pages') },
          { label: t('nav_matching'), to: '/matching', icon: HeartHandshake, group: t('cmd_pages') },
          { label: t('nav_panchang'), to: '/panchang', icon: Calendar, group: t('cmd_pages') },
        ]
      : [
          { label: t('nav_panchang'), to: '/panchang', icon: Calendar, group: t('cmd_pages') },
          { label: t('nav_login'), to: '/login', icon: User, group: t('cmd_pages') },
          { label: t('nav_register'), to: '/register', icon: Plus, group: t('cmd_pages') },
        ];

    const profItems = profiles.map((p) => ({
      label: `${p.name} (${p.date})`,
      to: `/profiles/${p.id}/chart`,
      icon: Compass,
      group: t('cmd_profiles'),
    }));

    const all = [...pages, ...profItems];
    const q = query.trim().toLowerCase();
    if (!q) return all;
    return all.filter((i) => i.label.toLowerCase().includes(q));
  }, [isAuthenticated, profiles, query, t]);

  if (!open) return null;

  return (
    <div
      className="print:hidden fixed inset-0 z-50 flex items-start justify-center pt-20 px-4 bg-slate-950/60 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={t('cmd_placeholder')}
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-subtle)] shadow-elevated overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 px-4 py-3 border-b border-[var(--border-subtle)]">
          <Search className="w-4 h-4 text-[var(--text-secondary)] shrink-0" />
          <input
            type="text"
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t('cmd_placeholder')}
            className="w-full bg-transparent text-sm text-[var(--text-primary)] placeholder:text-[var(--text-secondary)] focus:outline-none"
          />
          <kbd className="px-1.5 py-0.5 rounded bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-[10px] font-mono text-[var(--text-secondary)]">
            ESC
          </kbd>
        </div>

        <div className="max-h-72 overflow-y-auto p-2 space-y-1">
          {items.length === 0 ? (
            <div className="px-3 py-6 text-center text-xs text-[var(--text-secondary)]">
              {t('cmd_empty')}
            </div>
          ) : (
            items.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={`${item.group}-${item.to}`}
                  type="button"
                  onClick={() => {
                    navigate(item.to);
                    onClose();
                  }}
                  className="w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-xl text-left text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--bg-elevated)] transition-colors"
                >
                  <span className="flex items-center gap-2.5 truncate">
                    <Icon className="w-4 h-4 text-[var(--accent-gold)] shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-[var(--text-secondary)] shrink-0">
                    {item.group}
                  </span>
                </button>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};
