/**
 * Global footer component with copyright and disclaimer notes.
 */
import React from 'react';
import { useTranslation } from 'react-i18next';

export const Footer: React.FC = () => {
  const { t } = useTranslation();

  return (
    <footer className="print:hidden border-t border-slate-200 dark:border-slate-800/80 py-6 px-4 text-center text-xs text-slate-500 dark:text-slate-400 space-y-1.5">
      <p>{t('footer_copyright')}</p>
      <p>{t('footer_disclaimer')}</p>
    </footer>
  );
};
