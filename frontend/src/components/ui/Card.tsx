/**
 * Reusable Card container component.
 */
import React from 'react';

// TODO: Add card header and footer sub-components

interface CardProps {
  title?: string;
  children: React.ReactNode;
  className?: string;
}

export const Card: React.FC<CardProps> = ({ title, children, className = '' }) => {
  return (
    <div className={`p-6 bg-slate-900 rounded-2xl border border-slate-800 ${className}`}>
      {title && <h3 className="text-lg font-semibold text-white mb-4">{title}</h3>}
      {children}
    </div>
  );
};
