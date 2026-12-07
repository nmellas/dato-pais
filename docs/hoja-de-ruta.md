# Hoja de ruta de Dato País

Aprobado por el usuario el 2026-12-06. Ordenado por prioridad (investigadores primero) y por costo.

## Hecho (2026-12-06)

- Banco Central: historia larga (dólar desde 1986; Imacec y PIB desde 1996).
- 15 series nuevas de PIB trimestral: 9 por actividad y 6 por componente del gasto.
- Recuadro «Usar en código» (Python, R y Stata) en cada serie.
- Página /api con endpoints, ejemplos y condiciones.
- /llms.txt: índice en texto plano para IA.
- Servidor MCP `web/public/mcp/datopais_mcp.py`, descargable desde /api.
- /descargar: varias series nacionales alineadas, con frecuencia M/Q/A, variación 12 meses, base 100, valores reales (IPC) y en dólares; salida CSV o CSV para Excel.
- Corrección: el pipeline descarta valores NaN o infinitos (rompían el JSON).

- Gráficos con eje de tiempo real, etiquetas compactas y montos en pesos legibles ($14.925 millones); selector de años (desde/hasta, también por URL ?desde=&hasta=).
- Buscador: «inversión» encuentra formación bruta de capital fijo.
- /sitemap.xml, /robots.txt, /feed.xml (RSS con las series de dato más reciente) y página /acerca.
- Formulario de suscripción por correo (follow.it) en Acerca de, Calendario y cada serie.
- /descargar con territorio: una región, una comuna o panel de todas (formato largo con códigos).
- /calendario: agenda del INE (mes en curso) y fechas estimadas del BCCh; también en /data/calendario.json. Fuente del pipeline: `pipeline/sources/calendario.py`.
- Banner compacto en `marca/banner-compacto.png`.
- El pipeline ignora copias de conflicto de iCloud («archivo 2.json»), que inflaban el catálogo.

- Comparación internacional: 74 indicadores del Banco Mundial con OCDE, América Latina y el mundo superpuestos en el gráfico (`data/compare/{id}.json`).
- Vivienda: índice de precios de vivienda del BCCh (total, casas, departamentos, nuevas, usadas y 3 zonas).
- Banner compacto con el mapa de regiones de Chile.

- Fichas regionales /region/{código} (16), enlazadas desde el mapa regional, las tablas y las fichas comunales.
- Gráficos insertables: cada serie tiene «Insertar gráfico» (iframe a /datos/{id}/?embed=1, que muestra solo título, gráfico y fuente).

- Comparador de territorios (/comparar): hasta 8 regiones o comunas en un mismo indicador.
- Modo oscuro: sigue la preferencia del sistema y tiene un botón en el encabezado.
- Informalidad laboral (ENE): tasa total, de hombres y de mujeres, y ocupados informales, nacional y por región.
- Modo claro por defecto; la elección claro/oscuro queda guardada en el navegador.
- Celular: menú desplegable en el encabezado, sin desplazamiento horizontal y gráficos más altos.
- Viviendas autorizadas por comuna (permisos de edificación del INE, 2016 y 2019-2024), en número y por cada 1.000 habitantes.
- Zoom en los mapas (botones, pellizco y ctrl/⌘ + rueda), botón destacado «Ficha completa de la serie», comparador con rango de años.
- Descarga combinada rediseñada: filtros por tema y fuente, chips de series elegidas y enlace desde el catálogo y cada serie.
- Población total de Chile (INE, base Censo 2024, 2002-2050).
- Las páginas llevan su CSS incluido y el despliegue conserva los scripts anteriores 14 días (evita páginas sin estilo tras publicar).
- Comparador: descarga en CSV de la serie, territorios y años elegidos.
- /dispersion: dos indicadores regionales o comunales en un gráfico de dispersión, con correlación, recta de tendencia, escala logarítmica y descarga.
- Arriendos: IPC del grupo Arriendo (índice y variación en 12 meses, desde 2024).
- Doble eje: en cada serie nacional se puede agregar otra serie en el eje derecho (también por URL ?con=id).
- MCP remoto en línea: https://mcp.datopais.cl/mcp (Cloudflare Worker en `mcp-worker/`, se publica solo al cambiar esa carpeta). Instrucciones en /api y en /llms.txt.
- Descargar imagen (PNG) en mapas, series, comparador y dispersión: título, fuente y marca; en mapas se elige entre solo el mapa o el mapa con más altos y más bajos, y la paleta de colores.
- SINIM ampliado: gasto municipal total, gasto por habitante, inversión y aporte a educación (12 series municipales por comuna, 2001-2025).
- Zenodo: base completa archivada cada mes (`pipeline/zenodo.py`, flujo «Archivar datos en Zenodo»); DOI general 10.5281/zenodo.24929455, citado en Acerca de, /api, cada ficha y /llms.txt.
- Versión en inglés para investigadores: /en/ (presentación, notas sobre datos chilenos y cita), /en/data (catálogo con títulos y unidades traducidos, filtros y descarga), una ficha en inglés por serie (/en/data/{id}: gráfico, tabla, descarga, código y cita) y /en/api. Botón EN/ES en el encabezado y hreflang. Las traducciones de títulos están en `web/src/data/en-titles.tsv`: al agregar una serie, sumar su línea (si falta, se muestra en español y `pipeline/validate.py` lo avisa).
- Carpeta local «linea grafica» (fuera del repositorio): colores en formato #RRGGBB, tipografías, imagotipo PNG en alta resolución y mapas genéricos de Chile y Santiago, con `generar.py` para rehacerlos.
- Comparación internacional por país: 28 países (12 de América Latina y 16 de la OCDE) en las series del Banco Mundial y del FMI, con selector de países en el gráfico (?paises=PER,MEX).

## Hecho (2026-12-07)
- Explicación de una línea por serie (`web/src/data/explicaciones.tsv`, generada por `pipeline/manual/explicaciones_gen.py`; `validate.py` avisa si falta). Se muestra en la página de cada serie y en las fichas comunales.
- Página `/comuna/` (buscador y lista por región) y "Mi comuna" en el menú; fichas comunales legibles en celular y con botón para descargar todos sus indicadores (`/descargar?todas=comuna&com=<CUT>`).
- Inicio: accesos a "Ficha de tu comuna" y "Arma tu panel". En celular, idioma y modo oscuro van dentro del menú y no se muestran las categorías.
- Guía de arquitectura para el autor: `docs/guia-arquitectura.md`.

## Siguiente (en este orden)

### Investigadores
3. **Alertas por correo:** sobre el RSS ya publicado, con un servicio externo (requiere cuenta del usuario).

### Datos
5. ~~Ingresos ESI por región y sexo~~: descartado; el INE solo los publica en cuadros hasta 2017, y desde 2022 en PDF o microdatos.
6. **Vivienda:** arriendos por región o comuna, si aparece una fuente pública (el IPC solo da el nacional).
9. **DEIS y CEAD:** cuando lo permitan (ver memoria `project-estado-pendientes`).

### Interfaz

### Difusión
16. Cloudflare Web Analytics: requiere que el usuario lo active en su cuenta y entregue el token del script.
17. SEO: enviar el sitemap a Google Search Console (requiere que el usuario verifique el dominio).
18. Nota mensual con los datos destacados.
