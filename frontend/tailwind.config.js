/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        gov: {
          navy: '#0B2545',
          dark: '#134074',
          accent: '#1D2D44',
          light: '#EEF4F8',
          border: '#D0DBE5',
          gold: '#B8860B',
        }
      }
    },
  },
  plugins: [],
}
