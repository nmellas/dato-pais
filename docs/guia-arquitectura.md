# Cómo funciona Dato País: guía de arquitectura

Esta guía explica, sin dar nada por sabido, cómo está construido el sitio. La idea es que puedas explicarlo en una entrevista o presentación y que sepas dónde tocar cuando algo falla.

## La idea en una frase

Un programa en Python descarga cada día los datos de 17 instituciones, los deja todos en el mismo formato, y otro programa (Astro) convierte esos archivos en un sitio web estático que se publica gratis en GitHub Pages.

**No hay servidor ni base de datos.** Todo son archivos: JSON y CSV para los datos, HTML para las páginas. Esto hace que el sitio sea gratis, rápido, difícil de botar y fácil de archivar (Zenodo).

## Las cuatro piezas

```
          ┌──────────────────────────────────────────────┐
          │ 1. PIPELINE (Python, carpeta pipeline/)      │
 Fuentes  │  descarga → limpia → mismo formato → valida  │
 (BCCh,   │                                              │
 INE, BM, │  escribe web/public/data/series/<id>.json    │
 SINIM…)  │          web/public/data/series/<id>.csv     │
   ───────▶          web/public/data/catalog.json        │
          └──────────────────────┬───────────────────────┘
                                 │
          ┌──────────────────────▼───────────────────────┐
          │ 2. SITIO (Astro, carpeta web/)               │
          │  lee los archivos y genera ~1.300 páginas    │
          │  HTML; gráficos y mapas se dibujan en el     │
          │  navegador del visitante                     │
          └──────────────────────┬───────────────────────┘
                                 │ GitHub Pages (datopais.cl)
          ┌──────────────────────▼───────────────────────┐
          │ 3. AUTOMATIZACIÓN (GitHub Actions)           │
          │  diario: actualizar datos → publicar sitio   │
          │  mensual: archivar en Zenodo (DOI)           │
          └──────────────────────────────────────────────┘
          ┌──────────────────────────────────────────────┐
          │ 4. SERVIDOR MCP (Cloudflare Worker,          │
          │  carpeta mcp-worker/): permite que Claude,   │
          │  ChatGPT y otros asistentes consulten datos  │
          └──────────────────────────────────────────────┘
```

## 1. El pipeline de datos (`pipeline/`)

**Qué hace:** cada fuente tiene un "conector" en `pipeline/sources/` (por ejemplo `bcch.py`, `ine.py`, `sinim.py`). Cada conector:

1. Descarga los datos de la fuente (API, Excel, CSV o planilla).
2. Los transforma a una tabla simple: `fecha, valor` y, si corresponde, `código de región` o `código comunal (CUT)`.
3. Agrega los metadatos: título, unidad, frecuencia, fuente, cita y licencia.
4. Guarda un `.json` y un `.csv` por serie en `web/public/data/series/`.

**Archivos clave:**
- `run.py`: corre todos los conectores (o uno: `python3 pipeline/run.py sinim`). Si un conector falla, se registra el error y **se conserva el archivo anterior**, así una fuente caída no rompe el sitio.
- `common.py`, `lib_*.py`: funciones compartidas (descargas con reintentos, lectura de Excel, tabla de las 346 comunas, cruce de nombres de comunas a códigos).
- `validate.py`: revisa todas las series (campos faltantes, fechas raras, saltos bruscos, títulos sin traducción, series sin explicación) y avisa antes de publicar.
- `zenodo.py`: arma el ZIP con toda la base y lo sube a Zenodo cada mes.
- `manual/explicaciones_gen.py`: genera la explicación de una línea de cada serie.

**Decisión de diseño:** solo se usa la biblioteca estándar de Python (más dos librerías para leer Excel). Menos dependencias = menos cosas que se rompen con el tiempo.

**El formato común** está documentado en `docs/contrato-datos.md`. Es el "contrato" entre el pipeline y el sitio: mientras el pipeline lo respete, el sitio funciona.

## 2. El sitio web (`web/`)

Está hecho con **Astro**, un generador de sitios estáticos: en el momento de compilar (`npm run build`) lee los datos y escribe un archivo HTML por página.

**Dónde está cada cosa:**

| Carpeta / archivo | Qué contiene |
|---|---|
| `web/src/pages/` | Una plantilla por tipo de página. `datos/[id].astro` genera las 455 páginas de series; `comuna/[cut].astro` las 346 fichas comunales; `region/[code].astro` las 16 regionales; `en/` la versión en inglés |
| `web/src/layouts/Base.astro` | Lo que se repite en todas las páginas: encabezado, menú, pie, modo oscuro |
| `web/src/lib/` | Lógica compartida: `catalog.ts` (leer datos), `profiles.ts` (calcular rankings de fichas), `imageExport.ts` (descargar imágenes PNG), `mapZoom.ts` (zoom de mapas), `en.ts` (traducciones) |
| `web/src/data/` | Textos en tablas: `en-titles.tsv` (títulos en inglés), `explicaciones.tsv` (explicación de una línea) |
| `web/src/styles/global.css` | Colores, tipografía y estilos comunes |
| `web/public/data/` | Los datos que produce el pipeline (se publican tal cual, por eso sirven como API) |

**Dos momentos distintos:**
- **Al compilar** (en GitHub): Astro calcula tablas, rankings y textos, y los escribe en el HTML. Por eso las páginas cargan rápido y Google las indexa.
- **En el navegador del visitante:** los gráficos (Observable Plot), mapas (d3), buscador, descarga combinada y descarga de imágenes se calculan con JavaScript a partir de los JSON públicos. No hay servidor que responda consultas.

**La "API"** no es un programa: son los mismos archivos JSON/CSV con direcciones estables (`datopais.cl/data/series/<id>.csv`). Cualquiera puede leerlos desde R, Python o Stata.

## 3. Automatización (`.github/workflows/`)

| Flujo | Cuándo | Qué hace |
|---|---|---|
| `actualizar-datos.yml` | Todos los días, 10:00 UTC | Corre el pipeline y el validador; si hay cambios, los guarda en el repositorio |
| `publicar.yml` | Después de cada actualización y de cada cambio de código | Compila el sitio con Astro y lo publica en GitHub Pages |
| `zenodo.yml` | Día 2 de cada mes | Publica una nueva versión del ZIP en Zenodo (DOI 10.5281/zenodo.24929455) |
| `mcp-worker.yml` | Cuando cambia `mcp-worker/` | Prueba y publica el servidor MCP en Cloudflare |

Las claves (Banco Central, Zenodo, Cloudflare) están guardadas como **secrets** de GitHub: nunca aparecen en el código.

## 4. Servidor MCP (`mcp-worker/`)

MCP es un estándar para que los asistentes de IA usen herramientas externas. El servidor (un solo archivo, `mcp-worker/src/index.js`, en Cloudflare Workers) ofrece tres herramientas: buscar series, describir una serie y obtener datos con filtros. Lee los mismos JSON públicos del sitio, así que no duplica datos.

## Cómo hago un cambio típico

- **Agregar una serie de una fuente existente:** editar el conector en `pipeline/sources/`, correr `python3 pipeline/run.py <fuente>` y `python3 pipeline/validate.py`, agregar su título en inglés en `en-titles.tsv` y su explicación en `explicaciones_gen.py`.
- **Cambiar el diseño de una página:** editar su plantilla en `web/src/pages/` o los estilos; probar con `cd web && npm run build` y revisar en el navegador.
- **Publicar:** `git push` a `main`. GitHub compila y publica en 1 o 2 minutos.

## Si algo falla

1. Revisa la pestaña **Actions** del repositorio: cada flujo muestra en rojo el paso que falló y su mensaje.
2. Si falló una fuente, el sitio sigue mostrando los datos anteriores; el problema suele ser que la fuente cambió su formato o su dirección.
3. Corre el conector localmente (`python3 pipeline/run.py <fuente>`) para ver el error completo.

## Preguntas que te pueden hacer (y cómo responderlas)

- **¿Por qué no usar una base de datos?** Porque los datos cambian una vez al día y todos los visitantes ven lo mismo. Archivos estáticos son más baratos (gratis), más rápidos y más fáciles de archivar y citar.
- **¿Cómo garantizas que los datos son correctos?** Cada serie se descarga desde la fuente oficial sin modificar los valores; el validador revisa formato, fechas y saltos bruscos; cada archivo incluye la fuente y la cita para que cualquiera pueda verificarlo.
- **¿Qué pasa si una fuente cambia?** El conector falla de forma aislada, se mantiene el último dato bueno y el error queda registrado en Actions.
- **¿Qué parte es difícil?** Unificar fuentes con formatos muy distintos (APIs, Excel antiguos, planillas municipales) y cruzar nombres de comunas escritos de distintas formas a un código único (CUT).
