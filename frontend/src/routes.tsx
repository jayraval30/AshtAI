/**
 * Application routes configuration.
 * Defines frontend URL paths and associated feature views.
 */
// TODO: Wire React Router DOM with lazy-loaded route components

export const routes = [
  { path: '/', label: 'Dashboard' },
  { path: '/chart', label: 'Birth Chart' },
  { path: '/timeline', label: 'Timeline' },
  { path: '/ask', label: 'AI Astrologer' },
  { path: '/journal', label: 'Journal' },
  { path: '/matching', label: 'Kundali Matching' },
  { path: '/panchang', label: 'Panchang' },
  { path: '/rectification', label: 'Rectification Wizard' },
  { path: '/billing', label: 'Pricing & Plans' },
  { path: '/settings', label: 'Settings' },
];
