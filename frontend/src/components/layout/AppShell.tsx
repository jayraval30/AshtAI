/**
 * Main application shell:
 * - Desktop: collapsible grouped left sidebar (when authenticated) + top bar with
 *   breadcrumbs, profile switcher, Ctrl+K command palette trigger, EN/GU/HI & theme toggles.
 * - Mobile: compact top bar + bottom tab bar.
 * - Ambient constellation SVG background (hidden in print).
 */
import React, { useEffect, useMemo, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Calendar,
  ChevronDown,
  ChevronRight,
  Compass,
  HeartHandshake,
  LayoutDashboard,
  LogOut,
  Moon,
  Plus,
  Search,
  Sun,
} from 'lucide-react';
import { profilesApi } from '../../api/profiles.api.ts';
import { useTheme } from '../../context/ThemeContext.tsx';
import { useAuth } from '../../features/auth/useAuth.ts';
import type { BirthProfile } from '../../types/user.ts';
import { AmbientStarfield } from '../ui/AmbientStarfield.tsx';
import { BrandLogo } from '../ui/BrandLogo.tsx';
import { CommandPalette } from '../ui/CommandPalette.tsx';
import { Footer } from './Footer.tsx';
import { Navbar } from './Navbar.tsx';

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { t, i18n } = useTranslation();
  const { theme, toggleTheme } = useTheme();
  const { isAuthenticated, user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [profiles, setProfiles] = useState<BirthProfile[]>([]);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [coreOpen, setCoreOpen] = useState(true);
  const [toolsOpen, setToolsOpen] = useState(true);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      setProfiles([]);
      return;
    }
    let cancelled = false;
    profilesApi
      .list()
      .then((list) => {
        if (!cancelled) setProfiles(list);
      })
      .catch(() => {
        if (!cancelled) setProfiles([]);
      });
    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, location.pathname]);

  const activeLang = i18n.language.slice(0, 2);
  const changeLanguage = (lng: 'en' | 'gu' | 'hi') => {
    i18n.changeLanguage(lng);
    localStorage.setItem('naks_lang', lng);
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const activeProfileMatch = location.pathname.match(/^\/profiles\/([^/]+)/);
  const activeProfileId =
    activeProfileMatch && activeProfileMatch[1] !== 'new' ? activeProfileMatch[1] : '';

  const breadcrumbs = useMemo(() => {
    const parts: { label: string; to?: string }[] = [];
    if (isAuthenticated) {
      parts.push({ label: t('nav_dashboard'), to: '/dashboard' });
    } else {
      parts.push({ label: t('app_title'), to: '/' });
    }
    if (location.pathname === '/profiles/new') {
      parts.push({ label: t('nav_new_profile') });
    } else if (activeProfileId) {
      const p = profiles.find((item) => item.id === activeProfileId);
      parts.push({
        label: p ? p.name : t('chart_title'),
        to: `/profiles/${activeProfileId}/chart`,
      });
      if (location.pathname.endsWith('/report')) {
        parts.push({ label: t('report_title') });
      }
    } else if (location.pathname === '/matching') {
      parts.push({ label: t('nav_matching') });
    } else if (location.pathname === '/panchang') {
      parts.push({ label: t('nav_panchang') });
    } else if (location.pathname === '/login') {
      parts.push({ label: t('nav_login') });
    } else if (location.pathname === '/register') {
      parts.push({ label: t('nav_register') });
    }
    return parts;
  }, [activeProfileId, isAuthenticated, location.pathname, profiles, t]);

  if (!isAuthenticated) {
    return (
      <div className="relative min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] print:bg-white print:text-slate-900 flex flex-col transition-colors duration-200">
        <AmbientStarfield />
        <Navbar />
        <main className="relative z-10 flex-1 max-w-7xl mx-auto px-4 sm:px-6 py-8 print:max-w-none print:p-0 w-full">
          {children}
        </main>
        <Footer />
        <CommandPalette
          open={cmdOpen}
          onClose={() => setCmdOpen(false)}
          profiles={profiles}
          isAuthenticated={false}
        />
      </div>
    );
  }

  return (
    <div className="relative min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] print:bg-white print:text-slate-900 flex transition-colors duration-200">
      <AmbientStarfield />

      {/* Desktop Left Sidebar */}
      <aside className="print:hidden hidden lg:flex lg:flex-col w-64 shrink-0 border-r border-[var(--border-subtle)] bg-[var(--bg-surface)]/90 backdrop-blur-md z-20 sticky top-0 h-screen">
        <div className="h-16 px-5 flex items-center gap-3 border-b border-[var(--border-subtle)]">
          <Link to="/dashboard" className="flex items-center gap-2.5">
            <BrandLogo size={32} />
            <span className="font-display font-bold text-xl tracking-tight text-[var(--text-primary)]">
              {t('app_title')}
            </span>
          </Link>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-5" aria-label={t('nav_sidebar_label')}>
          {/* Group 1: Charts & Profiles */}
          <div>
            <button
              type="button"
              onClick={() => setCoreOpen((o) => !o)}
              className="w-full px-2.5 py-1.5 flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <span>{t('nav_group_charts')}</span>
              {coreOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
            </button>
            {coreOpen && (
              <div className="mt-1 space-y-1">
                <Link
                  to="/dashboard"
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                    location.pathname === '/dashboard'
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]'
                  }`}
                >
                  <LayoutDashboard className="w-4 h-4 shrink-0" />
                  <span>{t('nav_dashboard')}</span>
                </Link>
                <Link
                  to="/profiles/new"
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                    location.pathname === '/profiles/new'
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]'
                  }`}
                >
                  <Plus className="w-4 h-4 shrink-0" />
                  <span>{t('nav_new_profile')}</span>
                </Link>
              </div>
            )}
          </div>

          {/* Group 2: Almanac & Matching */}
          <div>
            <button
              type="button"
              onClick={() => setToolsOpen((o) => !o)}
              className="w-full px-2.5 py-1.5 flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <span>{t('nav_group_tools')}</span>
              {toolsOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
            </button>
            {toolsOpen && (
              <div className="mt-1 space-y-1">
                <Link
                  to="/matching"
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                    location.pathname === '/matching'
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]'
                  }`}
                >
                  <HeartHandshake className="w-4 h-4 shrink-0" />
                  <span>{t('nav_matching')}</span>
                </Link>
                <Link
                  to="/panchang"
                  className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                    location.pathname === '/panchang'
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]'
                  }`}
                >
                  <Calendar className="w-4 h-4 shrink-0" />
                  <span>{t('nav_panchang')}</span>
                </Link>
              </div>
            )}
          </div>
        </nav>

        {user && (
          <div className="p-3 border-t border-[var(--border-subtle)] flex items-center justify-between gap-2 text-xs">
            <span className="truncate text-[var(--text-secondary)]">{user.email}</span>
            <button
              type="button"
              onClick={handleLogout}
              title={t('nav_logout')}
              aria-label={t('nav_logout')}
              className="p-1.5 rounded-lg text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition-colors shrink-0"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </aside>

      {/* Main Column */}
      <div className="relative z-10 flex-1 min-w-0 flex flex-col">
        {/* Top Bar */}
        <header className="print:hidden sticky top-0 z-30 h-16 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/85 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between gap-3">
          {/* Left: Mobile Logo + Breadcrumbs */}
          <div className="flex items-center gap-3 min-w-0">
            <Link to="/dashboard" className="lg:hidden flex items-center gap-2 shrink-0">
              <BrandLogo size={28} />
            </Link>
            <nav aria-label="Breadcrumb" className="hidden sm:flex items-center gap-1.5 text-xs text-[var(--text-secondary)] truncate">
              {breadcrumbs.map((crumb, idx) => (
                <React.Fragment key={`${crumb.label}-${idx}`}>
                  {idx > 0 && <ChevronRight className="w-3.5 h-3.5 shrink-0 opacity-60" />}
                  {crumb.to ? (
                    <Link
                      to={crumb.to}
                      className="hover:text-[var(--text-primary)] font-medium truncate"
                    >
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className="font-semibold text-[var(--text-primary)] truncate">
                      {crumb.label}
                    </span>
                  )}
                </React.Fragment>
              ))}
            </nav>
          </div>

          {/* Right: Profile Switcher, Ctrl+K, Lang, Theme */}
          <div className="flex items-center gap-2 shrink-0">
            {profiles.length > 0 && (
              <select
                aria-label={t('nav_profile_switcher')}
                value={activeProfileId}
                onChange={(e) => {
                  if (e.target.value) {
                    navigate(`/profiles/${e.target.value}/chart`);
                  }
                }}
                className="hidden md:block max-w-[170px] px-2.5 py-1.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs font-medium text-[var(--text-primary)]"
              >
                <option value="">{t('nav_switch_profile')}</option>
                {profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            )}

            <button
              type="button"
              onClick={() => setCmdOpen(true)}
              aria-label={t('cmd_open')}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
            >
              <Search className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t('cmd_search_short')}</span>
              <kbd className="hidden md:inline px-1 py-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[10px] font-mono">
                Ctrl+K
              </kbd>
            </button>

            <div
              className="flex items-center bg-[var(--bg-elevated)] rounded-xl p-0.5 border border-[var(--border-subtle)] text-[11px] font-semibold"
              role="group"
              aria-label="Language selector"
            >
              {(['en', 'gu', 'hi'] as const).map((lng) => (
                <button
                  key={lng}
                  type="button"
                  onClick={() => changeLanguage(lng)}
                  className={`px-2 py-1 rounded-lg uppercase transition-colors ${
                    activeLang === lng
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {lng}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={toggleTheme}
              title={theme === 'dark' ? t('theme_light') : t('theme_dark')}
              aria-label={theme === 'dark' ? t('theme_light') : t('theme_dark')}
              className="p-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-primary)] hover:border-indigo-400/60 transition-colors"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-indigo-600" />}
            </button>
          </div>
        </header>

        <main className="flex-1 max-w-6xl mx-auto w-full px-4 sm:px-6 py-6 sm:py-8 pb-24 lg:pb-10 print:max-w-none print:p-0">
          {children}
        </main>

        <div className="hidden lg:block print:hidden">
          <Footer />
        </div>
      </div>

      {/* Mobile Bottom Tab Bar */}
      <nav
        aria-label={t('nav_mobile_label')}
        className="print:hidden lg:hidden fixed bottom-0 inset-x-0 z-40 border-t border-[var(--border-subtle)] bg-[var(--bg-surface)]/95 backdrop-blur-md grid grid-cols-4 h-16"
      >
        {[
          { to: '/dashboard', label: t('nav_dashboard'), icon: LayoutDashboard },
          { to: '/profiles/new', label: t('nav_new_profile'), icon: Compass },
          { to: '/matching', label: t('nav_matching'), icon: HeartHandshake },
          { to: '/panchang', label: t('nav_panchang'), icon: Calendar },
        ].map((item) => {
          const Icon = item.icon;
          const active = location.pathname === item.to;
          return (
            <Link
              key={item.to}
              to={item.to}
              className={`flex flex-col items-center justify-center gap-1 text-[10px] font-semibold ${
                active ? 'text-[var(--accent-gold)]' : 'text-[var(--text-secondary)]'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span className="truncate max-w-[72px]">{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        profiles={profiles}
        isAuthenticated={true}
      />
    </div>
  );
};
