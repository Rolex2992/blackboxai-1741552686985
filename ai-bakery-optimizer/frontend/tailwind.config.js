/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#fef6e7',
          100: '#fdecc3',
          200: '#fbd89b',
          300: '#f9c473',
          400: '#f7b055',
          500: '#f59e42',
          600: '#e8903c',
          700: '#d67e34',
          800: '#c46d2c',
          900: '#a4501e',
        },
        bakery: {
          cream: '#FFF8E7',
          brown: '#8B4513',
          gold: '#FFD700',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
  ],
}
