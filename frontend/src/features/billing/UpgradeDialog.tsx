/**
 * Modal upgrade dialogue for subscription checkout.
 */
import React from 'react';

// TODO: Connect with checkout session initialization

export const UpgradeDialog: React.FC = () => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-left mt-8">
      <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 space-y-4">
        <h3 className="text-xl font-bold text-white">Free Plan</h3>
        <p className="text-2xl font-extrabold text-white">$0</p>
        <ul className="text-xs text-slate-400 space-y-2">
          <li>✓ Core natal chart (D1, D9)</li>
          <li>✓ Daily Panchang</li>
          <li>✓ 3 AI questions per month</li>
        </ul>
      </div>

      <div className="p-6 bg-slate-900 rounded-2xl border border-indigo-500/50 relative space-y-4 shadow-lg shadow-indigo-500/10">
        <h3 className="text-xl font-bold text-white">Pro Plan</h3>
        <p className="text-2xl font-extrabold text-white">$15 <span className="text-xs text-slate-400 font-normal">/ month</span></p>
        <ul className="text-xs text-slate-400 space-y-2">
          <li>✓ Unlimited chart snapshots</li>
          <li>✓ Full 120-year Dasha timeline</li>
          <li>✓ Unlimited AI questions & cited sources</li>
          <li>✓ Kundali compatibility matching</li>
        </ul>
        <button className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-sm font-semibold text-white">
          Upgrade to Pro
        </button>
      </div>
    </div>
  );
};
