/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cream: '#F8F5EC',
        ink: '#202020',
        yellow: '#F2C94C',
        confirmed: '#B9DDBD',
        unclear: '#F2B6A0',
        missing: '#E5E5E5',
      },
    },
  },
  plugins: [],
}
