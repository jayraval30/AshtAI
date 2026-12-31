/**
 * Slide-over / Modal House Detail Drawer showing Sign, Sign Lord, Occupants,
 * and Parashari Aspects Received when a house is clicked in North or South chart.
 */
import React, { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { X } from 'lucide-react';
import {
  formatDegreeDMS,
  getLocalizedNakshatra,
  getPlanetName,
  getSignLabel,
} from '../../lib/astroLocale.ts';
import { getAspectsReceivedByHouse, getSignLord } from '../../lib/parashariHelpers.ts';
import type { HouseOut, PlanetOut } from '../../types/chart.ts';
import { Badge } from '../ui/primitives.tsx';

interface HouseDetailDrawerProps {
  open: boolean;
  onClose: () => void;
  house: HouseOut | null;
  planets: Record<string, PlanetOut>;
}

export const HouseDetailDrawer: React.FC<HouseDetailDrawerProps> = ({
  open,
  onClose,
  house,
  planets,
}) => {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open || !house) return null;

  const lord = getSignLord(house.sign_index);
  const occupants = Object.values(planets).filter((p) => p.house === house.house);
  const aspects = getAspectsReceivedByHouse(house.house, planets);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-950/50 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={`${t('chart_house')} ${house.house}`}
      onClick={onClose}
    >
      <div
        className="w-full max-w-md h-full bg-[var(--bg-surface)] border-l border-[var(--border-subtle)] shadow-elevated p-6 overflow-y-auto space-y-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--accent-gold)]">
              {t('chart_house_detail')}
            </p>
            <h3 className="font-display text-2xl font-bold text-[var(--text-primary)] mt-0.5">
              {t('chart_house')} {house.house}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="p-2 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="p-3.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)]">
            <div className="text-[11px] text-[var(--text-secondary)]">{t('chart_sign')}</div>
            <div className="mt-1 font-bold text-sm text-[var(--text-primary)]">
              {house.sign_index + 1}. {getSignLabel(house.sign_index, lang)}
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)]">
            <div className="text-[11px] text-[var(--text-secondary)]">{t('chart_house_lord')}</div>
            <div className="mt-1 font-bold text-sm text-[var(--text-primary)]">
              {getPlanetName(lord, lang)}
            </div>
          </div>
        </div>

        {/* Occupants */}
        <div className="space-y-2.5">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
            {t('chart_occupants')} ({occupants.length})
          </h4>
          {occupants.length === 0 ? (
            <p className="text-xs text-[var(--text-secondary)]">{t('chart_no_planets_in_house')}</p>
          ) : (
            <div className="space-y-2">
              {occupants.map((p) => (
                <div
                  key={p.name}
                  className="p-3 rounded-xl bg-[var(--bg-elevated)] border border-[var(--border-subtle)] flex items-center justify-between gap-2 text-xs"
                >
                  <div>
                    <div className="font-bold text-[var(--text-primary)]">
                      {getPlanetName(p.name, lang)}
                    </div>
                    <div className="text-[11px] text-[var(--text-secondary)] mt-0.5 tabular-nums">
                      {formatDegreeDMS(p.deg_in_sign)} · {getLocalizedNakshatra(p, lang)} ({t('chart_pada')} {p.pada})
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1 justify-end">
                    {p.retrograde && <Badge tone="rose">{t('chart_retro_yes')}</Badge>}
                    {p.combust && <Badge tone="amber">{t('chart_combust_badge')}</Badge>}
                    {p.dignity && (
                      <Badge tone="gold">
                        {t(`dignity_${p.dignity}`, { defaultValue: p.dignity })}
                      </Badge>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Aspects Received */}
        <div className="space-y-2.5">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
            {t('chart_aspects_received')} ({aspects.length})
          </h4>
          {aspects.length === 0 ? (
            <p className="text-xs text-[var(--text-secondary)]">{t('chart_no_aspects')}</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {aspects.map(({ planet, aspectNumber }) => (
                <Badge key={`${planet.name}-${aspectNumber}`} tone="violet">
                  {getPlanetName(planet.name, lang)} ({aspectNumber}th · H{planet.house})
                </Badge>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
