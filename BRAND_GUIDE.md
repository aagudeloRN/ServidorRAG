# Guía de Marca - Ruta N

**Para Frontend RAG System**

## 🎨 Paleta de Colores

### Colores Institucionales

| Color | Hex | RGB | Uso |
|-------|-----|-----|-----|
| **Verde Oscuro** | `#253d36` | rgb(37, 61, 54) | Fondos principales, elementos ancla, sobriedad |
| **Verde** | `#c0d400` | rgb(192, 212, 0) | Acentos, CTAs, elementos de innovación |
| **Agua Marina** | `#00b8a3` | rgb(0, 184, 163) | Elementos secundarios, accesibilidad |
| **Azul** | `#0068ff` | rgb(0, 104, 255) | Vínculos, interactividad, confianza |
| **Amarillo** | `#ffca00` | rgb(255, 202, 0) | Destacados, energía, llamadas a acción |
| **Rojo-Naranja** | `#ff4c17` | rgb(255, 76, 23) | Urgencia, impacto, movimiento |

### Aplicación en Frontend

```css
/* Fondos */
background: #253d36; /* Verde Oscuro - Secciones principales */

/* Botones Principales */
background: #c0d400; /* Verde - CTAs innovación */
background: #ff4c17; /* Rojo-Naranja - Acciones urgentes */

/* Botones Secundarios */
background: #00b8a3; /* Agua Marina */

/* Enlaces */
color: #0068ff; /* Azul - Links y elementos interactivos */

/* Alertas y Destacados */
background: #ffca00; /* Amarillo - Llamadas de atención */

/* Textos */
color: #ffffff; /* Blanco sobre fondos oscuros */
color: #253d36; /* Verde oscuro sobre fondos claros */
```

---

## ✍️ Tipografías

### Famille Primaria: Neue Haas Grotesk

**Uso:** Títulos y grandes encabezados

- **Bold/Black:** Titulares principales (H1, H2)
- **Roman/Italic:** Subtítulos y énfasis
- **Características:** Sans serif, limpia, moderna

```css
font-family: 'Neue Haas Grotesk', 'Helvetica Neue', Arial, sans-serif;
```

**Fallback web-safe:**

```css
font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
```

### Familia Secundaria: Source Sans Pro

**Uso:** Textos de párrafo y contenidos largos

- **Pesos:** Light (300) → Bold (700) según jerarquía
- **Características:** Alta legibilidad en tamaños pequeños/medianos
- **Disponible en:** Google Fonts

```css
@import url('https://fonts.googleapis.com/css2?family=Source+Sans+Pro:wght@300;400;600;700&display=swap');
font-family: 'Source Sans Pro', sans-serif;
```

### Jerarquía Tipográfica

```css
/* H1 - Títulos principales */
font-family: 'Neue Haas Grotesk', sans-serif;
font-weight: 700; /* Bold */
font-size: 2.5rem;
line-height: 1.2;

/* H2 - Secciones */
font-family: 'Neue Haas Grotesk', sans-serif;
font-weight: 600;
font-size: 2rem;
line-height: 1.3;

/* H3 - Subsecciones */
font-family: 'Neue Haas Grotesk', sans-serif;
font-weight: 500;
font-size: 1.5rem;
line-height: 1.4;

/* Body - Párrafos */
font-family: 'Source Sans Pro', sans-serif;
font-weight: 400;
font-size: 1rem;
line-height: 1.6;

/* Small - Textos pequeños */
font-family: 'Source Sans Pro', sans-serif;
font-weight: 300;
font-size: 0.875rem;
line-height: 1.5;

/* CTA - Botones */
font-family: 'Source Sans Pro', sans-serif;
font-weight: 600;
font-size: 1rem;
letter-spacing: 0.5px;
text-transform: uppercase;
```

---

## 🖼️ Logo, Composición e Iconografía

### Logo

**Ubicaciones:**

- `logoNegro.png` - Uso sobre fondos claros
- `logoBlanco.png` - Uso sobre fondos oscuros

**Reglas de uso:**

1. **Área de reserva:** Margen mínimo de 2X (siendo X la altura de la "n" en el logo)
2. **Tamaño mínimo:** 120px de ancho (web), 80px (móvil)
3. **NO:**
   - Deformar (mantener aspect ratio)
   - Recolorear (solo negro o blanco)
   - Añadir sombras, contornos o efectos
   - Superponer sobre fondos complejos sin barra sólida

```jsx
// Ejemplo React
<img 
  src={theme === 'dark' ? logoBlanco : logoNegro} 
  alt="Ruta N" 
  style={{ minWidth: '120px', margin: '2rem' }}
/>
```

### Iconografía

**Estilo:** Outline, línea delgada, minimalista

- **Grosor de línea:** 1.5px - 2px
- **Estilo:** Sin rellenos sólidos, contornos simples
- **Librería recomendada:** Heroicons (outline), Feather Icons

```jsx
// Ejemplo con Heroicons
import { DocumentTextIcon, CheckCircleIcon } from '@heroicons/react/24/outline'

<DocumentTextIcon className="w-6 h-6 stroke-2" />
```

### Fotografías

**Características:**

- Personas reales, latinas
- Contextos: ciudad, innovación, tecnología
- Luz cálida, planos medio/americano
- Sensación de bienestar y colaboración
- Evitar: stock genérico, poses forzadas

---

## ✍️ Voz, Tono y Estilo de Textos

### Voz de Marca

**Comprometida, Abierta, Conectora**

- Facilita colaboración entre actores
- Orientada a movilizar acción colectiva
- Promueve innovación y transformación

### Tono

| Característica | Descripción | Ejemplo |
|----------------|-------------|---------|
| **Inspirador** | Invita a soñar y ver posibilidades | "Imagina un futuro donde..." |
| **Motivador** | Llamado explícito a participar | "Únete a la transformación" |
| **Líder** | Habla desde el "nosotros" | "Juntos construimos..." |
| **Realizador** | Muestra resultados concretos | "Ya hemos validado 85% de ahorro" |

### Principios de Escritura

1. **Claridad:** Evitar tecnicismos sin explicación
2. **Cercanía:** Lenguaje profesional pero accesible
3. **Acción:** Verbos de movimiento y transformación
4. **Datos:** Respaldar con indicadores cuando sea posible

### Palabras Clave

**Usar frecuentemente:**

- Innovación, colaboración, transformación
- Ciudad, sostenibilidad, futuro
- Talento, digital, conocimiento
- Ecosistema, red, comunidad

**Evitar:**

- Jerga técnica sin contexto
- Protagonismo individual ("yo", "mi")
- Lenguaje pasivo sin llamado a acción

### Ejemplos de Microcopy

```jsx
// ✅ Bueno
<button>Validar y Activar Documento</button>
<p>Estamos procesando tu consulta. Este análisis colaborativo toma solo unos segundos.</p>

// ❌ Evitar
<button>Submit</button>
<p>Processing... Please wait.</p>
```

---

## 🎨 Tailwind Config (Referencia)

```javascript
// tailwind.config.js
export default {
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
        'haas': ['Neue Haas Grotesk', 'system-ui', 'sans-serif'],
        'source': ['Source Sans Pro', 'system-ui', 'sans-serif'],
      },
    },
  },
}
```

---

**Última actualización:** 20-nov-2025
