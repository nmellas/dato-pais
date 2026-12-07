// @ts-check
import { defineConfig } from 'astro/config';

// En GitHub Pages el sitio vive en /dato-pais (lo fija el flujo de despliegue con SITE_URL y BASE_PATH).
// Con dominio propio basta con BASE_PATH=/ y SITE_URL=https://datopais.cl.
export default defineConfig({
  site: process.env.SITE_URL || 'http://localhost:4321',
  base: process.env.BASE_PATH || '/',
  // CSS dentro de cada página: una página guardada en caché nunca queda sin estilos tras un despliegue
  build: { inlineStylesheets: 'always' },
});
