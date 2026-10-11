/**
 * Main User Dashboard Page component.
 * Displays natal overview, today's planetary insights, and upcoming dasha transitions.
 */
import React from 'react';
import { TodayInsights } from './TodayInsights.tsx';
import { UpcomingPeriods } from './UpcomingPeriods.tsx';

// TODO: Connect with current active birth profile state

export const DashboardPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Astrological Dashboard</h1>
      <TodayInsights />
      <UpcomingPeriods />
    </div>
  );
};
