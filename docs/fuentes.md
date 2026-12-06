# Catálogo de fuentes (investigación del 2026-12-06)

Marcas: VERIFICADO = se probó y respondió; NO VERIFICADO = falta comprobarlo.

## Automatizables por API (capa automática)
| Fuente | Endpoint de ejemplo | Registro | Estado |
|---|---|---|---|
| Banco Mundial API v2 | `https://api.worldbank.org/v2/country/CHL/indicator/SI.POV.GINI?format=json` | No | VERIFICADO |
| FMI DataMapper | `https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/CHL` (filtrar CHL) | No | VERIFICADO |
| CEPALSTAT | `https://api-cepalstat.cepal.org/cepalstat/api/v1/indicator/2206/data?lang=es&format=json` | No | VERIFICADO |
| datos.gob.cl (CKAN) | `https://datos.gob.cl/api/3/action/package_search?q=casen` | No | VERIFICADO |
| BCCh BDE | `https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx?user=..&pass=..&function=GetSeries&timeseries=F073.TCO.PRE.Z.D&firstdate=..&lastdate=..` (ISO-8859-1; `function=SearchSeries&frequency=QUARTERLY` para listar) | **Sí** | Solo la estructura está verificada |
| OCDE SDMX | `https://sdmx.oecd.org/public/rest/` (regional TL2/TL3) | No | Los dataflows sí responden; los datos no (403) |
| CMF API | `https://api.cmfchile.cl/api-sbifv3/recursos_api/uf?apikey=..&formato=json` | **Sí (apikey)** | NO VERIFICADO |

## Semi-manuales (scripts que bajan y leen XLSX/CSV)
- INE: ENE regional, IPC, producción industrial, ESI, Censo 2024. Sin API confirmada.
- SII: estadísticas de empresas (`https://www.sii.cl/sobre_el_sii/estadisticas_de_empresas.html`, .xlsb por región, provincia y comuna).
- CASEN 2024 y estimaciones SAE comunales (Observatorio Social, MDSF).
- SINIM, DIPRES, Hacienda (deuda pública), Superintendencia de Pensiones, CMF (banca), BCCh (IEF y EFH), CORFO (solo tablero Power BI), ICVU.

## Geografía
- BCN SIIT (oficial, bloquea las descargas automáticas). La alternativa es geoBoundaries (CC BY 4.0).
- Hay que validar los códigos CUT: región de 2 dígitos (Ñuble = 16) y comuna de 5.

## Pendientes
- Deuda de hogares regional: el BCCh no la publica; revisar el Informe de Endeudamiento de la CMF.
- Revisar la licencia de cada fuente antes de redistribuir sus datos.

## Agregadas el 2026-12-06 (brechas frente a otros sitios)
- **INE, ENUSC con estimación de áreas pequeñas** (`pipeline/sources/enusc.py`): % de hogares víctimas de delitos violentos, 136 comunas urbanas, 2024. Estadística experimental.
- **INE, anuarios de estadísticas vitales** (`pipeline/sources/vitales.py`): nacidos vivos, defunciones, mortalidad infantil, natalidad y mortalidad general por comuna, 2010-2023.
- **Pendientes**:
  - CEAD (casos policiales por comuna): el portal no ofrece descarga directa estable.
  - DEIS/Minsal (egresos hospitalarios, defunciones por causa): el certificado TLS de repositoriodeis.minsal.cl venció el 2026-12-05; reintentar cuando lo renueven.
  - ICVU (UC): solo se publica en PDF, con niveles cualitativos y sin puntajes descargables.
