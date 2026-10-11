/**
 * Astrological Timeline Page component.
 * Displays horizontal Vimshottari dasha progression bars and dated transit events.
 */
import React from 'react';
import { DashaBar } from './DashaBar.tsx';
import { TimelineEntry } from './TimelineEntry.tsx';

// TODO: Connect with timelineApi.getTimeline

export const TimelinePage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Astrological Timeline & Dasha Sequence</h1>
      <DashaBar />
      <div className="space-y-4">
        <TimelineEntry />
      </div>
    </div>
  );
};
