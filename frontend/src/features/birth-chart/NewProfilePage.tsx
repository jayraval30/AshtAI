/**
 * New Birth Profile page wrapper.
 */
import React from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ArrowLeft } from 'lucide-react';
import { BirthForm } from './BirthForm.tsx';

export const NewProfilePage: React.FC = () => {
  const { t } = useTranslation();

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      <Link
        to="/dashboard"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        {t('chart_back')}
      </Link>
      <BirthForm />
    </div>
  );
};
