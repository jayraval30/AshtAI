/**
 * Toast notification component for transient user alerts.
 */
import React from 'react';

// TODO: Support auto-dismiss timer and position stacking

interface ToastProps {
  message: string;
  type?: 'success' | 'error' | 'info';
  onClose?: () => void;
}

export const Toast: React.FC<ToastProps> = ({ message, type = 'info', onClose }) => {
  const styles = {
    success: 'bg-emerald-950 border-emerald-800 text-emerald-200',
    error: 'bg-rose-950 border-rose-800 text-rose-200',
    info: 'bg-indigo-950 border-indigo-800 text-indigo-200',
  };

  return (
    <div className={`p-4 rounded-xl border flex justify-between items-center text-xs shadow-lg ${styles[type]}`}>
      <span>{message}</span>
      {onClose && <button onClick={onClose} className="ml-4 opacity-70 hover:opacity-100">✕</button>}
    </div>
  );
};
