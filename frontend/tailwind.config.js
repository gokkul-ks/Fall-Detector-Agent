/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
    "./public/index.html"
  ],
  theme: {
    extend: {
      colors: {
        hospital: {
          50: '#f5f9ff',
          100: '#eef5ff',
          200: '#dbe7ff',
          300: '#bbd2ff',
          400: '#91b2ff',
          500: '#4f7fff',
          600: '#335eff',
          700: '#254aeb',
          800: '#1e3cb8',
          900: '#1c3491',
        },
        emergency: {
          50: '#fef2f2',
          100: '#fee2e2',
          200: '#fecaca',
          300: '#fca5a5',
          400: '#f87171',
          500: '#ef4444',
          600: '#dc2626',
          700: '#b91c1c',
          800: '#991b1b',
          900: '#7f1d1d',
        }
      },
      backdropBlur: {
        xs: '2px',
      }
    },
  },
  plugins: [],
}
