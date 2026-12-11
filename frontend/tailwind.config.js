/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#0a0e14',
        surface: '#11161f',
        surface2: '#1a2130',
        border: '#232b3a',
        primary: '#22d3ee',
        up: '#22c55e',
        down: '#ef4444',
        warn: '#f59e0b',
        muted: '#64748b',
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
}
