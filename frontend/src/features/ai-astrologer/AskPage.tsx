/**
 * AI Astrologer Consultation Page component.
 * Combines chat message window, answer cards, classical source panels, and "Why This?" breakdowns.
 */
import React from 'react';
import { ChatWindow } from './ChatWindow.tsx';
import { SourcesPanel } from './SourcesPanel.tsx';
import { WhyThisPanel } from './WhyThisPanel.tsx';

// TODO: Connect with askApi.ask and session streaming

export const AskPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-white">AI Astrologer Consultation</h1>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <ChatWindow />
        </div>
        <div className="space-y-6">
          <WhyThisPanel />
          <SourcesPanel />
        </div>
      </div>
    </div>
  );
};
