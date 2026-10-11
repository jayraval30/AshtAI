/**
 * Kundali Matching Page component.
 * Allows selecting bride and groom charts and running 36 Guna Ashtakoota compatibility analysis.
 */
import React from 'react';
import { MatchResult } from './MatchResult.tsx';

// TODO: Connect with matchingApi.match

export const MatchingPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">Kundali Matching (Ashtakoota)</h1>
      <MatchResult />
    </div>
  );
};
