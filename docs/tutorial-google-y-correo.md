# Tutorial: Google Search Console y alertas por correo

Las dos cosas son gratis y toman unos 20 minutos en total.

---

## Parte 1. Google Search Console

**Para qué sirve:** le avisa a Google que el sitio existe, le entrega la lista de páginas (sitemap) y te muestra qué búsquedas llevan gente a datopais.cl.

### Paso 1. Agregar el dominio

1. Entra a **search.google.com/search-console** con tu cuenta de Google.
2. Aprieta **Agregar propiedad**.
3. Elige **Dominio**, el recuadro de la izquierda. Esa opción cubre datopais.cl, www y https de una vez.
4. Escribe `datopais.cl` y continúa.

### Paso 2. Verificar que el dominio es tuyo

Google muestra un registro TXT parecido a `google-site-verification=AbC123...`.

- **Si aparece el botón «Verificar con Cloudflare»** (o «Iniciar verificación»), úsalo: Google abre Cloudflare, tú autorizas y el registro se crea solo.
- **Si no aparece:**
  1. Copia el texto completo del registro TXT.
  2. En **dash.cloudflare.com** entra a `datopais.cl`, luego a **DNS → Records → Add record**.
  3. Completa así:
     - Tipo: **TXT**
     - Nombre: `@`
     - Contenido: el texto que copiaste
     - TTL: Auto
  4. Guarda, vuelve a Search Console y aprieta **Verificar**. Si falla, espera unos minutos y reintenta.

No borres ese registro TXT después: Google lo revisa de vez en cuando.

### Paso 3. Enviar el sitemap

1. En el menú izquierdo entra a **Sitemaps**.
2. En «Agregar un sitemap nuevo» escribe `sitemap.xml`. Google muestra la dirección completa, `https://datopais.cl/sitemap.xml`.
3. Aprieta **Enviar**. El estado debe quedar en «Correcto», con unas 424 páginas descubiertas.

Las páginas tardan entre días y semanas en salir en Google. En **Rendimiento** verás las búsquedas cuando empiecen a llegar visitas.

### Extra: Bing, 2 minutos

En **bing.com/webmasters** elige **Importar desde Google Search Console**. Así también apareces en Bing, DuckDuckGo y ChatGPT Search.

---

## Parte 2. Alertas por correo

El sitio ya publica un RSS en `https://datopais.cl/feed.xml` con las series que tienen datos nuevos. Un servicio de **RSS a correo** lee ese feed y manda un email a quienes se suscriban. Tú no programas nada ni guardas correos de nadie.

### Opción recomendada: follow.it, gratis

1. Entra a **follow.it** y busca la opción para dueños de sitios («for publishers» o «Add a follow button to your site»).
2. Cuando pida la dirección del feed, pega `https://datopais.cl/feed.xml`.
3. Crea tu cuenta. El correo y la contraseña los pones tú.
4. En la configuración:
   - Elige la frecuencia **semanal** (weekly digest). El feed cambia casi todos los días porque hay series diarias, como el dólar y la UF; con envío diario los suscriptores recibirían demasiados correos.
   - Pon como nombre del remitente «Dato País».
5. follow.it te entrega un **código HTML** para un formulario de suscripción, o un enlace. Cópialo y pásamelo: yo lo pongo en el sitio, en la página Acerca de y al pie de cada serie.

**Alternativas, si prefieres otra:**
- **Blogtrottr:** cada persona se suscribe por su cuenta pegando el feed, sin cuenta tuya. Es la más simple, pero sin formulario propio.
- **Mailchimp o Brevo:** tienen campañas «RSS a email» con diseño personalizable y lista de suscriptores, pero son más complejas y sus planes gratis cambian seguido. Conviene si más adelante quieres hacer la **nota mensual**.

### Ojo con la privacidad

Los correos de los suscriptores quedan en el servicio que elijas, no en tu repositorio. Si agregas el formulario, conviene una línea en la página Acerca de: «Los correos se gestionan con follow.it y solo se usan para enviar las alertas».

---

## Qué pasarme cuando termines

- **Google:** nada. Si quieres, avísame cuando el sitemap aparezca como «Correcto».
- **Correo:** el código del formulario o el enlace de suscripción que te dé el servicio.
