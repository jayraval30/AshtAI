/**
 * Astrological Journal Page component.
 * Displays history of past readings and outcome verification logs.
 */
import React from 'react';
import { ReadingDetail } from './ReadingDetail.tsx';
import { OutcomeForm } from './OutcomeForm.tsx';

// TODO: Connect with journalApi.listEntries

export const JournalPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Astrological Reading Journal</h1>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ReadingDetail />
        <OutcomeForm />
      </div>
    </div>
  );
};
