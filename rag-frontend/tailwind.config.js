/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    // ... tu configuración existente
  },
  plugins: [
    require('@tailwindcss/typography'),  // ← AÑADIR ESTA LÍNEA
  ],
  theme: {
    extend: {
      colors: {
        'ruta-verde-oscuro': '#253d36',
        'ruta-verde': '#c0d400',
        'ruta-agua': '#00b8a3',
        'ruta-azul': '#0068ff',
        'ruta-amarillo': '#ffca00',
        'ruta-naranja': '#ff4c17',
      },
      fontFamily: {
        sans: ['Source Sans Pro', 'system-ui', 'sans-serif'],
        heading: ['system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
