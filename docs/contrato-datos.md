# Contrato de datos (lo que el pipeline escribe y la web lee)

Todo va en `web/public/data/`. El pipeline (`pipeline/`) es la única pieza que escribe ahí.

## catalog.json
```json
{ "generated": "2026-12-06T12:00:00Z",
  "datasets": [ {
    "id": "pib-crecimiento-real",          // slug, único
    "title": "Crecimiento real del PIB",
    "description": "…",
    "topic": "macro" | "regional" | "precios" | "empleo" | "externo" | "fiscal" | "desigualdad",
    "geo_level": "pais" | "region" | "comuna",
    "frequency": "A" | "Q" | "M" | "D",
    "unit": "% anual",
    "source": "Fondo Monetario Internacional",
    "source_short": "FMI",
    "source_url": "https://…",               // página humana de la fuente
    "api_url": "https://…",                  // endpoint usado (sin credenciales)
    "license": "…",
    "citation": "International Monetary Fund (2026). World Economic Outlook, octubre 2026. NGDP_RPCH. Consultado el 2026-12-06.",
    "last_observation": "2025",
    "updated": "2026-12-06",                 // fecha de la extracción
    "files": { "json": "series/pib-crecimiento-real.json", "csv": "series/pib-crecimiento-real.csv" }
  } ] }
```

## series/<id>.json
`{ "meta": {…la misma entrada del catálogo…}, "data": [ {"date":"2024","value":2.6} ] }`
Regional: cada fila agrega `"region_code":"13","region":"Metropolitana de Santiago"`.
Fechas: año `"2024"`, trimestre `"2024-Q3"`, mes `"2024-07"` y día `"2024-07-15"`.

## series/<id>.csv
UTF-8 con BOM (para Excel), separador `,`. Columnas: `date,value` (más `region_code,region` si es regional).
Las primeras líneas son comentarios `# fuente: …`, `# cita: …` y `# licencia: …`.

## geo/regiones.topo.json
TopoJSON simplificado (menos de 150 KB), objeto `regiones`. Cada feature trae `properties.cut` (2 dígitos, string) y `properties.nombre`.

## Ampliación (v2)
- `topic` admite estos valores: macro, precios, empleo, externo, fiscal, desigualdad, regional, social, salud, educacion, demografia, energia, medioambiente, empresas, finanzas, gobernanza, vivienda, pensiones, comunal.
- Comunal: `geo_level: "comuna"`. Cada fila trae `"comuna_code":"13101","comuna":"Santiago","region_code":"13"`. El CSV agrega esas columnas.
- `geo/comunas.topo.json`: objeto `comunas` con `properties.cut` (5 dígitos, string), `nombre` y `region` (2 dígitos). Debe pesar menos de 1,5 MB.
- Campo opcional `notes` en meta: advertencias metodológicas, como cambios de base o series empalmadas.
- Reglas para los agentes:
  - Cada conector vive en su propio archivo `pipeline/sources/<nombre>.py`, y `run.py` lo descubre o importa.
  - No se modifica `common.py`. Los helpers nuevos van en `pipeline/lib_<nombre>.py`.
  - Las dependencias externas solo se declaran en `pipeline/requirements.txt` cuando son imprescindibles (por ejemplo pyxlsb u openpyxl).
