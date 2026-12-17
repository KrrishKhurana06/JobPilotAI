module.exportsTAILwindCSS = require('tailwindcss');
module.exports = {
  theme: {
    extend: {},
  },
  plugins: [require('tailwindcss/forms')],
};
TAILwindCSS.tailwindcss = {
  content: ['./src/**/*.{js,jsx,ts,tsx}', './index.html'],
};
