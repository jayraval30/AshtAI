/**
 * Loading animation spinner component.
 */
import React from 'react';

// TODO: Support custom sizes and colors

export const Spinner: React.FC<{ size?: string }> = ({ size = "w-5 h-5" }) => {
  return (
    <div className={`animate-spin rounded-full border-2 border-slate-700 border-t-indigo-500 ${size}`} />
  );
};
