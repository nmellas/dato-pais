# Pipeline de datos

Solo biblioteca estándar de Python 3 (probado con 3.14). Escribe en `web/public/data/series/` y `web/public/data/catalog.json` (formato en `docs/contrato-datos.md`). No toca `geo/` ni `web/src`.

## Ejecutar
```
python3 pipeline/run.py
```
Cada conector corre aislado: si falla se registra el error y se conserva el archivo anterior. `catalog.json` se regenera siempre a partir de todos los `series/*.json`.

## Variables de entorno
- `BCCH_USER`, `BCCH_PASS`: credenciales gratuitas de la BDE del Banco Central (https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/index.htm). Sin ellas el conector se omite con un aviso.

## Qué se actualiza solo
| Módulo | Datasets |
|---|---|
| `sources/worldbank.py` | 5 originales (pib-per-capita-ppa, gini, inflacion-ipc, desempleo, exportaciones-pib) + 85 de la ampliación, con ids terminados en `-bm`: macro, externo, fiscal (gobierno central), finanzas, distribución del ingreso por quintil y pobreza por línea internacional, empleo por sexo, demografía, salud, educación, energía, medioambiente, gobernanza (WGI), conectividad y logística. Cada código se verificó contra la API para Chile y solo se mantienen los que tienen datos desde 2016. Descarga en paralelo (6 hilos, ~5 min). Si agregas indicadores, edita el bloque `_EXTRA` (`slug|código|título|topic|unidad`). Sin datos para Chile en el Banco Mundial: informalidad, WGI antiguo (`CC.EST` etc., se usan los `GOV_WGI_*`), deuda del gobierno central reciente (`GC.DOD.TOTL.GD.ZS` solo 2000) |
| `sources/imf.py` | 27 series del DataMapper: WEO (PIB, PIB per cápita nominal y PPA, inflación, población, cuenta corriente, desempleo, balance y deuda bruta del gobierno general), Fiscal Monitor (ingresos, gasto, balance primario, balance ajustado por ciclo, deuda neta), Global Debt Database (deuda de hogares, empresas y privada) y métricas de reservas (ARA). `projection_from` = año en curso, porque DataMapper no marca qué años son proyección |
| `sources/cepal.py` | 26 datasets de CEPALSTAT (incluye el original pib-por-habitante-cepal) filtrados a Chile (pobreza, pobreza extrema y multidimensional con línea CEPAL; Gini y quintiles; participación del 1% superior y del 50% inferior; gasto público social por función; carga tributaria; deuda pública y externa; participación laboral y desocupación por sexo; informalidad; salario medio y mínimo real; participación del trabajo en el PIB). El filtro de dimensiones está en `SPECS`; si un filtro deja más de un valor por año, el dataset falla con error. |
| `sources/oecd_regional.py` | pib-regional-per-capita, pib-regional-real, desocupacion-regional (OCDE SDMX, TL2, códigos OCDE CL01..CL16 = CUT) |
| `sources/bcch.py` | dolar-observado (requiere credenciales) |

## Qué requiere acción manual
- Crear cuenta BDE y definir las variables de entorno.
- Completar en `sources/bcch.py` la lista `SERIES` (UF, TPM, IMACEC, PIB regional) tras confirmar los códigos con `function=SearchSeries`; hoy están como TODO.
- Revisar licencias de cada fuente antes de redistribuir (en especial CEPAL y FMI).
- No hizo falta `pipeline/manual/`: la OCDE entrega datos regionales por API. Ojo: la OCDE solo llega a 2024 y la desocupación es de 15-64 años, no la ENE del INE. Si se quiere la ENE del INE, no hay API confirmada.

## Notas técnicas
- HTTP con 3 reintentos, timeout y User-Agent `datos-economicos-chile/0.1`. En macOS, si el Python no trae certificados, se cargan las raíces del llavero del sistema (TLS sigue verificado).
- Un servidor puede responder 403 a ciertos clientes (el FMI lo hizo a `curl`, no a `urllib`); no se simulan otros User-Agent.

## Nivel comunal (conectores `sii`, `casen`, `sinim`)
Dependencias extra (`pip install -r pipeline/requirements.txt`): `pyxlsb` (SII, .xlsb) y `openpyxl` (CASEN, .xlsx). La tabla de las 346 comunas (CUT SUBDERE 2018 v04), el cruce por nombre (`cut_from_name`) y el escritor comunal (`save_comunal_dataset`, porque `common.save_dataset` no escribe `comuna_code`/`comuna`) están en `pipeline/lib_comunas.py`. Ejecutar: `python3 pipeline/run.py sii casen sinim`.

| Módulo | Datasets (todos `geo_level: comuna`, frecuencia anual) |
|---|---|
| `sources/sii.py` | `sii-empresas-comuna`, `sii-trabajadores-dependientes-comuna`, `sii-ventas-comuna` (UF), y derivadas `sii-ventas-por-trabajador-comuna` y `sii-ventas-por-empresa-comuna`. Año comercial 2005-2025, 346 comunas. Fuente: `PUB_COMU.xlsb` |
| `sources/casen.py` | `casen-pobreza-ingresos-comunal` (2015, 2017, 2020, 2022, 2024) y `casen-pobreza-multidimensional-comunal` (2015, 2017, 2022, 2024). 345 comunas (sin Antártica). Planillas XLSX SAE del Observatorio Social. Respaldo: `pipeline/manual/casen_sae_comunal.csv` |
| `sources/sinim.py` | 8 indicadores municipales 2001-2025 (ingresos totales y per cápita, IPP per cápita, dependencia y participación del FCM, participación del IPP, gasto en educación y en salud). Se consulta la exportación "planilla Excel" de `datos.sinim.gov.cl` (GET que devuelve SpreadsheetML) |

Notas:
- Los nombres de comuna del SII traen variantes (`Trehuaco`, `Coihaique`, `Titil`, `La Calera`...): se resuelven en `lib_comunas.ALIASES`. Si el SII agrega otra, el conector registra el error con el nombre sin CUT.
- SII por rubro (`PUB_COMU_RUBR.xlsb`, 17 MB) no se incorporó: el contrato no tiene dimensión de rubro y harían falta ~21 datasets por indicador.
- Antártica (12202) no tiene geometría ni estimación SAE.
- Pendiente: población comunal del Censo 2024 (INE; los resultados comunales solo se ven en el tablero https://censo2024.ine.gob.cl/resultados-dashboard/, sin planilla descargable verificada) e ICVU (PUC/CChC; no se investigó). Si el INE publica un XLSX, crear `sources/censo2024.py` con `lib_comunas`.
- SINIM: la exportación es un endpoint no documentado (`obtener_datos_municipales.php`); si SUBDERE lo cambia, el conector falla y conserva los archivos previos. Los valores son nominales. Hay ~3 minutos de ejecución (una consulta por indicador).

## Fuentes oficiales con planillas (conectores `ine`, `dipres`, `hacienda`, `cmf`, `spensiones`, `bcch_files`)
Dependencias: `openpyxl` (.xlsx) y `xlrd` (.xls antiguos del INE y de la SP, que a veces son HTML con extensión `.xls`). Helpers: `lib_http.py` (GET/POST binario con el mismo TLS verificado de `common`), `lib_xl.py` (lectura de xlsx/xls/xlsb/csv y fechas), `lib_ine.py` (descubre las planillas de una página del INE consultando el widget `hijosCarpeta/getArchivos`) y `lib_bde.py` (cuadros públicos de la BDE sin credenciales). Ejecutar: `python3 pipeline/run.py ine dipres hacienda cmf spensiones bcch_files` (~2 min; el INE y la SP hacen varias descargas). Los pendientes y su motivo están en `pipeline/manual/PENDIENTES.md`.

| Módulo | Datasets |
|---|---|
| `sources/ine.py` | `ene-{desocupacion,ocupados,fuerza-trabajo,participacion}-{nacional,regional}` (mensual, trimestre móvil: la fecha `2025-10` es el trimestre ago-oct; desde 2010); `ipc-general-{indice,variacion-mensual,variacion-12m}` y `ipc-division-NN-*` (13 divisiones CCIF 2018, var. 12 meses, 2020-); `ine-ipi-industrial`, `ine-ipmin-minera`, `ine-ipman-manufacturera`, `ine-ipega-electricidad-gas-agua` (base 2018=100); `ir-*`, `icl-*`, `ir-real-*` (Índice de Remuneraciones y de Costo Laboral, base 2023=100, índice y var. 12 meses); `esi-ingreso-medio-{regional,nacional}` (2010-2021) |
| `sources/dipres.py` | `dipres-gc-{ingresos-totales,gastos-totales,balance,ingresos-tributarios}-{mmclp,pib}` (anual 1990-2025), `...-trimestral` (2017-T1 en adelante) y `dipres-deuda-bruta-gc-{mmclp,pib}` (trimestral desde 2008) |
| `sources/hacienda.py` | `hacienda-deuda-{bruta,neta}-gc-{mmclp,musd,pib}` (anual 1991-2024, Oficina de la Deuda Pública) |
| `sources/cmf.py` | `cmf-mora90-{comercial,consumo,vivienda}-regional` y `cmf-mora-menor90-*` (mensual desde 2008, % de la cartera). La deuda de hogares regional se aproxima con las carteras de consumo y vivienda; los montos de colocaciones por región ya no se publican en planilla (ver pendientes), por lo que hoy solo se dispone de su índice de mora |
| `sources/spensiones.py` | `sp-afiliados-{nacional,regional}`, `sp-cotizantes-{nacional,regional}`, `sp-ingreso-imponible-{nacional,regional}` (anual a diciembre; afiliados nacional mensual desde 1981), `sp-pensiones-pagadas-numero-*`, `sp-pension-promedio-*`, `sp-pension-vejez-edad-promedio-*` (mensual desde 2018, UF) |
| `sources/bcch_files.py` | `bcch-pib-regional-real-anual`, `bcch-pib-regional-nominal-anual`, `bcch-pib-regional-real-trimestral`, `bcch-pib-regional-per-capita-usd` (cuadros públicos de la BDE; referencia 2018) |

Notas:
- Las URL de las planillas se descubren cada vez (INE y DIPRES cambian nombres y números de artículo por período); la ENE tiene respaldo con su URL estable.
- Los conectores de la CMF y la SP dependen de páginas con HTML antiguo; si cambian, el conector falla, registra el error y conserva los archivos previos.
- El IPC por división usa los índices publicados cuando la variación en 12 meses no existe (2024, primer año de la base 2023) y lo declara en `notes`.

## Indicadores regionales ampliados (conectores `oecd_regional`, `regional_extra`)
- `sources/oecd_regional.py` descarga cada dataflow de la OCDE (agencia `OECD.CFE.EDS`, TL2, 16 regiones, desde 2000) **una sola vez** y extrae las series filtrando por columnas SDMX. Usa `lib_oecd.py`: pausa de 1,6 s entre requests y reintento ante 429 (la OCDE bloquea con un desafío de Cloudflare si se la consulta de más; si ocurre, esperar unos minutos). Variable opcional `OECD_CACHE_DIR` guarda las respuestas crudas en disco para depurar sin volver a llamar a la API.
- La OCDE **no separa la minería** (va dentro de «industria», código BTE), y «sector público» es la agregación OTQ (administración pública, defensa, educación y salud).
- `sources/regional_extra.py` (datos.gob.cl, vía CKAN `package_show`, helpers en `lib_regional.py`): producción de cobre por región (Ministerio de Minería, 2010-2018, fuente sin actualizar desde 2019), desembarque pesquero y cosecha de acuicultura por región (SERNAPESCA, 2000-2023) y capacidad instalada de generación por región (CNE, foto del año de actualización). Cada serie se contrastó con el total nacional de la propia fuente.
- Descartado: Banco Mundial (sin series subnacionales para Chile), CEPALSTAT (sin cortes regionales de Chile verificados), «Femicidios por región» (2008-2014, licencia no comercial) y las planillas de producción minera regional (formato numérico ambiguo).
