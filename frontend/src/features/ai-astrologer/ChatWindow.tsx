/**
 * Chat conversation window for sending questions to the AI Astrologer.
 */
import React, { useState } from 'react';
import { AnswerCard } from './AnswerCard.tsx';

// TODO: Handle message thread state and prompt input

export const ChatWindow: React.FC = () => {
  const [input, setInput] = useState('');

  return (
    <div className="p-6 bg-slate-900 rounded-2xl border border-slate-800 flex flex-col h-[600px] justify-between">
      <div className="overflow-y-auto space-y-4 flex-1">
        <AnswerCard />
      </div>
      <div className="pt-4 flex space-x-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about your career, relationships, or current dasha..."
          className="flex-1 px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500"
        />
        <button className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-sm font-semibold text-white">
          Ask
        </button>
      </div>
    </div>
  );
};
