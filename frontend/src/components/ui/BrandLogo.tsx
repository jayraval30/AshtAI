/**
 * Refined geometric AshtAI / NAKS brand mark (North-Indian diamond + nakshatra star).
 */
import React from 'react';

interface BrandLogoProps {
  size?: number;
  className?: string;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ size = 32, className = '' }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 32 32"
    fill="none"
    aria-hidden="true"
    className={className}
  >
    <rect width="32" height="32" rx="8" className="fill-[#0E1326] dark:fill-[#151C36]" />
    <rect x="4.5" y="4.5" width="23" height="23" rx="3" stroke="#E4B158" strokeWidth="1.5" />
    <polygon points="16,4.5 27.5,16 16,27.5 4.5,16" stroke="#9D8CFF" strokeWidth="1.4" />
    <circle cx="16" cy="16" r="2.6" fill="#E4B158" />
  </svg>
);
