/**
 * Subscription Pricing Page component.
 * Displays Free vs Pro tiers and entitlements.
 */
import React from 'react';
import { UpgradeDialog } from './UpgradeDialog.tsx';

// TODO: Connect with billingApi.listPlans

export const PricingPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-4xl mx-auto text-center">
      <h1 className="text-3xl font-bold text-white">Subscription Plans</h1>
      <p className="text-sm text-slate-400">Choose the plan that suits your personal or professional astrological journey.</p>
      <UpgradeDialog />
    </div>
  );
};
