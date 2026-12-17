/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eef2ff',
          100: '#e0eaff',
          200: '#c3d0ff',
          300: '#8fa6ff',
          400: '#5a7cff',
          500: '#3a52ff',
          600: '#2e3fe6',
          700: '#2532b8',
          800: '#1d258a',
          900: '#15165c',
        },
        accent: {
          50: '#f5f0ff',
          100: '#ebe1ff',
          200: '#d7c5ff',
          300: '#b69bff',
          400: '#9470ff',
          500: '#7a4cff',
          600: '#6633e6',
          700: '#5227b8',
          800: '#3e1c8a',
          900: '#2b115c',
        },
        background: {
          light: '#f8fafc',
          DEFAULT: '#0f172a',
          dark: '#020812',
        },
        surface: {
          50: '#f8fafc',
          DEFAULT: '#1e293b',
          dark: '#0f172a',
        },
        border: {
          DEFAULT: '#334155',
        },
        muted: {
          DEFAULT: '#64748b',
        },
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
      },
      animation: {
        'spin-slow': 'spin 3s linear infinite',
      },
    },
  },
  plugins: [require('tailwindcss-animate')],
};
