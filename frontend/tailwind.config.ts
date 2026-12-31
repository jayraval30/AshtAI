import type { Config } from 'tailwindcss';

export default {
  darkMode: 'class',
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Cormorant Garamond"', '"Noto Sans Gujarati"', '"Noto Sans Devanagari"', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', '"Noto Sans Gujarati"', '"Noto Sans Devanagari"', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        canvas: 'var(--bg-canvas)',
        surface: 'var(--bg-surface)',
        elevated: 'var(--bg-elevated)',
        ink: 'var(--text-primary)',
        muted: 'var(--text-secondary)',
        line: 'var(--border-subtle)',
        gold: 'var(--accent-gold)',
        violet: 'var(--accent-violet)',
        astro: {
          dark: '#070914',
          card: '#0E1326',
          accent: '#6366F1',
          gold: '#E4B158',
        },
      },
      boxShadow: {
        card: '0 1px 2px rgba(7, 9, 20, 0.04), 0 8px 24px -12px rgba(7, 9, 20, 0.08)',
        elevated: '0 12px 36px -12px rgba(7, 9, 20, 0.22)',
      },
    },
  },
  plugins: [],
} satisfies Config;
