import type { Config } from 'tailwindcss';

export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        astro: {
          dark: '#0B0F19',
          card: '#161F30',
          accent: '#6366F1',
          gold: '#F59E0B',
        }
      }
    },
  },
  plugins: [],
} satisfies Config;
