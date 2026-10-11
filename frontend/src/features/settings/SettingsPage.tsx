/**
 * User Settings Page component.
 * Houses language switcher, notification options, and privacy controls.
 */
import React from 'react';
import { PrivacyControls } from './PrivacyControls.tsx';
import { LanguageSwitcher } from './LanguageSwitcher.tsx';

// TODO: Connect with /api/v1/me update endpoints

export const SettingsPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold text-white">Account Settings</h1>
      <LanguageSwitcher />
      <PrivacyControls />
    </div>
  );
};
