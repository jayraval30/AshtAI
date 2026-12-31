/**
 * Lightweight static constellation / starfield SVG ambient background.
 * Zero canvas loops; hidden in print.
 */
import React from 'react';

export const AmbientStarfield: React.FC = () => (
  <div
    aria-hidden="true"
    className="print:hidden pointer-events-none fixed inset-0 overflow-hidden z-0 opacity-40 dark:opacity-55"
  >
    <svg
      className="w-full h-full"
      viewBox="0 0 1200 800"
      preserveAspectRatio="xMidYMid slice"
      fill="none"
    >
      <g className="stroke-indigo-400/15 dark:stroke-violet-400/15" strokeWidth="0.75">
        <line x1="120" y1="140" x2="210" y2="195" />
        <line x1="210" y1="195" x2="310" y2="130" />
        <line x1="310" y1="130" x2="390" y2="220" />
        <line x1="880" y1="110" x2="960" y2="170" />
        <line x1="960" y1="170" x2="1080" y2="135" />
        <line x1="960" y1="170" x2="930" y2="270" />
        <line x1="780" y1="590" x2="885" y2="640" />
        <line x1="885" y1="640" x2="995" y2="575" />
      </g>
      <g className="fill-amber-600/25 dark:fill-amber-300/30">
        <circle cx="120" cy="140" r="1.8" />
        <circle cx="210" cy="195" r="2.2" />
        <circle cx="310" cy="130" r="1.5" />
        <circle cx="390" cy="220" r="1.8" />
        <circle cx="880" cy="110" r="1.6" />
        <circle cx="960" cy="170" r="2.4" />
        <circle cx="1080" cy="135" r="1.7" />
        <circle cx="930" cy="270" r="1.5" />
        <circle cx="780" cy="590" r="1.8" />
        <circle cx="885" cy="640" r="2.1" />
        <circle cx="995" cy="575" r="1.6" />
        <circle cx="540" cy="90" r="1.3" />
        <circle cx="670" cy="310" r="1.2" />
        <circle cx="180" cy="520" r="1.5" />
        <circle cx="1110" cy="430" r="1.4" />
      </g>
    </svg>
  </div>
);
