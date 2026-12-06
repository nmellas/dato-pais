# Geodatos: regiones de Chile (`regiones.topo.json`)

Archivo TopoJSON simplificado con las 16 regiones de Chile (ADM1), objeto `regiones`.

## Fuente

- **Proveedor:** geoBoundaries (gbOpen), versión construida el 2 de noviembre de 2026 (`buildDate` de la API).
- **Metadatos (API):** https://www.geoboundaries.org/api/current/gbOpen/CHL/ADM1/
- **Geometría usada:** versión simplificada (`simplifiedGeometryGeoJSON`):
  https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/CHL/ADM1/geoBoundaries-CHL-ADM1_simplified.geojson
- **Fuente original declarada por geoBoundaries:** La Biblioteca del Congreso Nacional de Chile (BCN) y OCHA ROLAC. Referencia: https://data.humdata.org/dataset/chile-administrative-level-0-country-1-region-region
- **Año representado:** 2020 (`boundaryYearRepresented`).
- **ID del límite:** `CHL-ADM1-47653553`

## Licencia

Licencia declarada por geoBoundaries para Chile (campo `boundaryLicense`):

> Creative Commons Attribution 3.0 Intergovernmental Organisations (CC BY 3.0 IGO)

El campo `licenseDetail` de la API viene vacío. La licencia declarada apunta a la fuente de HDX indicada arriba. Atribución requerida: citar geoBoundaries y la fuente original (BCN / OCHA).

## Cita

Runfola, D. et al. (2020). geoBoundaries: A global database of political administrative boundaries. *PLoS ONE* 15(4): e0231866. https://doi.org/10.1371/journal.pone.0231866

## Procesamiento

Fecha: 6 de diciembre de 2026.

1. Descarga de metadatos y de la geometría simplificada con `curl` (archivos crudos en una carpeta de trabajo fuera del repositorio).
2. Normalización de nombres: el campo `shapeName` llega con codificación UTF-8 interpretada como Latin-1 (p. ej. `RegiÃ³n`); se re-decodifica y se mapea a código CUT y nombre corto.
3. Eliminación de partes insulares lejanas: se descartan los polígonos cuyo punto más al oeste está al oeste de -78° (Isla de Pascua, Salas y Gómez y Juan Fernández, todas asociadas a Valparaíso). Ninguna parte continental cae en ese rango (el continente llega a aprox. -75.7°).
4. Simplificación y conversión con mapshaper:

```
npx -y mapshaper regiones_prep.geojson -simplify visvalingam 7% keep-shapes -clean -rename-layers regiones -o format=topojson quantization=100000 regiones.topo.json force
```

Resultado: 16 features, tamaño 134.709 bytes (< 150 KB). Propiedades por feature: `cut` (código CUT de 2 dígitos) y `nombre`.

Verificación: 16 features, códigos únicos `01` a `16` (incluye Ñuble, código `16`).

## Uso

Las coordenadas están en grados (EPSG:4326). Para dibujar, usar `topojson-client` (`topojson.feature(topo, topo.objects.regiones)`).

---

# Geodatos: comunas de Chile (`comunas.topo.json`)

TopoJSON simplificado con las comunas de Chile (ADM3), objeto `comunas`. Cada feature trae `properties.cut` (código CUT de 5 dígitos, string), `nombre` (nombre oficial CUT) y `region` (2 dígitos).

## Fuente

- **Proveedor:** geoBoundaries (gbOpen), `buildDate` 2 de noviembre de 2026, año representado 2020, ID `CHL-ADM3-31580391`.
- **Metadatos (API):** https://www.geoboundaries.org/api/current/gbOpen/CHL/ADM3/
- **Geometría usada:** `simplifiedGeometryGeoJSON` (345 features):
  https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/CHL/ADM3/geoBoundaries-CHL-ADM3_simplified.geojson
- **Fuente original declarada:** Biblioteca del Congreso Nacional de Chile (BCN) y OCHA ROLAC.
- **Licencia:** CC BY 3.0 IGO (campo `boundaryLicense`). Atribución: geoBoundaries y BCN / OCHA.
- **Cita:** Runfola, D. et al. (2020). geoBoundaries: A global database of political administrative boundaries. *PLoS ONE* 15(4): e0231866. https://doi.org/10.1371/journal.pone.0231866

## Códigos CUT

geoBoundaries no trae el CUT (`shapeISO` viene vacío). El cruce se hizo por nombre normalizado (sin tildes, minúsculas, solo alfanuméricos) contra la tabla oficial de la SUBDERE "Códigos Únicos Territoriales (CUT) 2018 v04" (346 comunas; https://www.subdere.gov.cl/sites/default/files/documentos/CUT_2018_v04.xls, descargada el 6-12-2026), que está guardada en `pipeline/lib_comunas.py`.

Resultado del cruce: **345 de 346 comunas** de geoBoundaries cruzaron con un CUT.
- Coincidencia exacta tras normalizar (re-decodificando nombres mojibake latin-1 -> utf-8): 343.
- Variantes ortográficas resueltas a mano: `Marchigüe` = Marchihue (06204) y `Paihuano` = Paiguano (04103).
- Error de geoBoundaries corregido: dos features se llaman `Tocopilla`. El de lat -21,6 a -19,9 y lon -70,1 a -68,9 es en realidad Pozo Almonte (01401); se reasignó por posición.
- Sin geometría en geoBoundaries: **Antártica (12202)**. Aparece en `COMUNAS` y en los datos, pero no se dibuja.

## Procesamiento (6 de diciembre de 2026)

1. Descarga con `curl`.
2. Cruce por nombre a CUT (arriba); `region` = primeros 2 dígitos del CUT; `nombre` = nombre oficial SUBDERE.
3. Se eliminaron los polígonos con su punto más occidental al oeste de -78°. Eso saca del mapa por completo a **Isla de Pascua (05201)** y **Juan Fernández (05104)**, cuyas geometrías son todas insulares; ninguna comuna continental perdió partes. Esas dos comunas siguen en los datos pero no tienen forma en el TopoJSON (la web puede dibujarlas como recuadro aparte).
4. Simplificación y conversión con mapshaper:

```
npx -y mapshaper prep.geojson -simplify visvalingam 30% keep-shapes -clean -rename-layers comunas -o format=topojson quantization=100000 comunas.topo.json force
```

Resultado: 343 features, 640.642 bytes (< 1,5 MB; el 50% daba 976 KB). Códigos únicos verificados.

## Uso

Coordenadas en grados (EPSG:4326). `topojson.feature(topo, topo.objects.comunas)`.
