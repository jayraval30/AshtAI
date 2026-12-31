/**
 * Design system UI primitives:
 * Card, Tabs, StatTile, Badge, Chip, Tooltip, Modal, Skeleton, EmptyState,
 * ErrorState, TagList, and MotionFade (framer-motion respecting prefers-reduced-motion).
 */
import React, { useEffect, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { AlertCircle, RotateCcw, X } from 'lucide-react';

/* -------------------------------------------------------------------------- */
/* MotionFade                                                                 */
/* -------------------------------------------------------------------------- */

export const MotionFade: React.FC<{
  children: React.ReactNode;
  className?: string;
  delay?: number;
}> = ({ children, className = '', delay = 0 }) => {
  const prefersReduced = useReducedMotion();
  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, delay, ease: 'easeOut' }}
      className={className}
    >
      {children}
    </motion.div>
  );
};

/* -------------------------------------------------------------------------- */
/* Card                                                                       */
/* -------------------------------------------------------------------------- */

export const Card: React.FC<
  React.HTMLAttributes<HTMLDivElement> & { elevated?: boolean }
> = ({ className = '', elevated = false, children, ...rest }) => (
  <div
    className={`rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-[var(--text-primary)] ${
      elevated ? 'shadow-elevated' : 'shadow-card'
    } ${className}`}
    {...rest}
  >
    {children}
  </div>
);

/* -------------------------------------------------------------------------- */
/* Badge & Chip & TagList                                                     */
/* -------------------------------------------------------------------------- */

export type BadgeTone = 'neutral' | 'gold' | 'violet' | 'emerald' | 'amber' | 'rose' | 'sky';

const BADGE_TONE: Record<BadgeTone, string> = {
  neutral: 'bg-[var(--bg-elevated)] text-[var(--text-secondary)] border border-[var(--border-subtle)]',
  gold: 'bg-amber-500/12 text-amber-800 dark:text-amber-300 border border-amber-500/30',
  violet: 'bg-violet-500/12 text-violet-800 dark:text-violet-300 border border-violet-500/30',
  emerald: 'bg-emerald-500/12 text-emerald-800 dark:text-emerald-300 border border-emerald-500/30',
  amber: 'bg-amber-500/15 text-amber-900 dark:text-amber-200 border border-amber-500/35',
  rose: 'bg-rose-500/12 text-rose-800 dark:text-rose-300 border border-rose-500/30',
  sky: 'bg-sky-500/12 text-sky-800 dark:text-sky-300 border border-sky-500/30',
};

export const Badge: React.FC<{
  tone?: BadgeTone;
  className?: string;
  children: React.ReactNode;
}> = ({ tone = 'neutral', className = '', children }) => (
  <span
    className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold ${BADGE_TONE[tone]} ${className}`}
  >
    {children}
  </span>
);

export const Chip: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & { active?: boolean }
> = ({ active = false, className = '', children, ...rest }) => (
  <button
    type="button"
    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold transition-colors border ${
      active
        ? 'bg-indigo-600 border-indigo-600 text-white shadow-sm'
        : 'bg-[var(--bg-elevated)] border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-indigo-400/60'
    } ${className}`}
    {...rest}
  >
    {children}
  </button>
);

export const TagList: React.FC<{
  items: string[];
  emptyLabel?: string;
  tone?: BadgeTone;
}> = ({ items, emptyLabel = '—', tone = 'neutral' }) => {
  if (!items || items.length === 0) {
    return <span className="text-xs text-[var(--text-secondary)]">{emptyLabel}</span>;
  }
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.map((item, idx) => (
        <Badge key={`${item}-${idx}`} tone={tone}>
          {item}
        </Badge>
      ))}
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* StatTile                                                                   */
/* -------------------------------------------------------------------------- */

export const StatTile: React.FC<{
  label: string;
  value: React.ReactNode;
  sublabel?: React.ReactNode;
  icon?: React.ReactNode;
  className?: string;
}> = ({ label, value, sublabel, icon, className = '' }) => (
  <div
    className={`p-3.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] space-y-1 ${className}`}
  >
    <div className="flex items-center justify-between gap-2 text-[11px] font-medium text-[var(--text-secondary)]">
      <span>{label}</span>
      {icon}
    </div>
    <div className="text-sm font-bold text-[var(--text-primary)] tabular-nums">{value}</div>
    {sublabel && <div className="text-[11px] text-[var(--text-secondary)]">{sublabel}</div>}
  </div>
);

/* -------------------------------------------------------------------------- */
/* Tabs                                                                       */
/* -------------------------------------------------------------------------- */

export interface TabItem<T extends string = string> {
  id: T;
  label: string;
  icon?: React.ReactNode;
}

export function Tabs<T extends string>({
  items,
  activeId,
  onChange,
  ariaLabel,
  className = '',
}: {
  items: TabItem<T>[];
  activeId: T;
  onChange: (id: T) => void;
  ariaLabel?: string;
  className?: string;
}) {
  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className={`flex items-center gap-1 overflow-x-auto p-1 rounded-2xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] ${className}`}
    >
      {items.map((item) => {
        const active = item.id === activeId;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(item.id)}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors ${
              active
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-surface)]/70'
            }`}
          >
            {item.icon}
            <span>{item.label}</span>
          </button>
        );
      })}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* Tooltip                                                                    */
/* -------------------------------------------------------------------------- */

export const Tooltip: React.FC<{
  content: string;
  children: React.ReactNode;
}> = ({ content, children }) => {
  const [visible, setVisible] = useState(false);
  return (
    <span
      className="relative inline-flex items-center"
      onMouseEnter={() => setVisible(true)}
      onMouseLeave={() => setVisible(false)}
      onFocus={() => setVisible(true)}
      onBlur={() => setVisible(false)}
    >
      {children}
      {visible && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1.5 px-2.5 py-1 rounded-lg bg-slate-900 text-white text-[11px] font-medium whitespace-nowrap shadow-lg z-50 pointer-events-none"
        >
          {content}
        </span>
      )}
    </span>
  );
};

/* -------------------------------------------------------------------------- */
/* Modal                                                                      */
/* -------------------------------------------------------------------------- */

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title?: string;
  children: React.ReactNode;
}> = ({ open, onClose, title, children }) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-subtle)] shadow-elevated overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {title && (
          <div className="px-5 py-3.5 border-b border-[var(--border-subtle)] flex items-center justify-between">
            <h3 className="text-sm font-bold text-[var(--text-primary)]">{title}</h3>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close"
              className="p-1 rounded-lg text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* Skeleton, EmptyState, ErrorState                                           */
/* -------------------------------------------------------------------------- */

export const Skeleton: React.FC<{ className?: string }> = ({ className = 'h-24' }) => (
  <div
    aria-hidden="true"
    className={`rounded-2xl bg-[var(--bg-elevated)] animate-pulse ${className}`}
  />
);

export const EmptyState: React.FC<{
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="p-8 sm:p-10 text-center rounded-2xl bg-[var(--bg-surface)] border border-dashed border-[var(--border-subtle)] space-y-3">
    {icon && (
      <div className="w-11 h-11 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 mx-auto flex items-center justify-center">
        {icon}
      </div>
    )}
    <h3 className="text-base font-bold text-[var(--text-primary)]">{title}</h3>
    {description && (
      <p className="text-xs sm:text-sm text-[var(--text-secondary)] max-w-md mx-auto leading-relaxed">
        {description}
      </p>
    )}
    {action && <div className="pt-2">{action}</div>}
  </div>
);

export const ErrorState: React.FC<{
  title: string;
  message?: string;
  retryLabel?: string;
  onRetry?: () => void;
}> = ({ title, message, retryLabel, onRetry }) => (
  <div className="p-5 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
    <div className="flex items-start gap-2.5 text-sm text-rose-700 dark:text-rose-300">
      <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
      <div>
        <div className="font-semibold">{title}</div>
        {message && <p className="text-xs mt-0.5 opacity-90">{message}</p>}
      </div>
    </div>
    {onRetry && retryLabel && (
      <button
        type="button"
        onClick={onRetry}
        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white shrink-0"
      >
        <RotateCcw className="w-3.5 h-3.5" />
        {retryLabel}
      </button>
    )}
  </div>
);
