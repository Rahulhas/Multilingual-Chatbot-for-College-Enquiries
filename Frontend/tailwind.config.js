/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        midnight: {
          950: '#060911',
          900: '#090D16',
          800: '#101626',
          700: '#182138',
        },
        cosmic: {
          indigo: '#6366F1',
          violet: '#8B5CF6',
          cyan: '#22D3EE',
        },
      },
      fontFamily: {
        sans: [
          '"Plus Jakarta Sans"',
          'Inter',
          '"Noto Sans Devanagari"',
          '"Noto Sans Kannada"',
          'system-ui',
          'sans-serif',
        ],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 30px -8px rgba(99, 102, 241, 0.35)',
        'glow-cyan': '0 0 25px -8px rgba(34, 211, 238, 0.35)',
      },
    },
  },
  plugins: [],
};
