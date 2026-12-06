# Pendientes de datos que no se pueden automatizar (conectores ine, dipres, hacienda, cmf, spensiones, bcch_files)

Revisado el 2026-12-06. Cada ítem trae la URL y el motivo; no se inventó ninguna cifra.

## CMF: colocaciones por región (consumo, vivienda, comercial), en montos
- **Motivo:** la CMF dejó de publicar planillas mensuales de colocaciones por región en abril de 2020. Lo vigente es un PDF anual y la API BEST con clave. Lo que sí se automatiza (`sources/cmf.py`) es el **índice de morosidad regional por cartera**, no montos de deuda.
- Planillas históricas (mensuales, ago-2012 a abr-2020, por vigencia y moneda o por actividad económica, **sin** apertura por consumo/vivienda): https://www.sbif.cl/sbifweb/servlet/InfoFinanciera?indice=4.1&idCategoria=2135&tipocont=0 (descarga en `https://www.sbif.cl/sbifweb3/internet/archivos/Info_Fin_<idContenido>_<idArchivo>.xlsx`).
- Informe Anual de Estadísticas Regionales del Sector Financiero (PDF; Tabla 2.1 = colocaciones totales por región a marzo de cada año, MM$ nominales, solo banca; Tabla 13 = participación regional por cartera personas/empresas y variación real de la deuda promedio): https://www.cmfchile.cl/portal/estadisticas/626/articles-84463_recurso_1.pdf (edición 2024). Extraerlo exigiría `pdftotext` y el PDF cambia de URL cada año.
- BEST (series temporales CMF): https://best.cmfchile.cl/ . Es una SPA que pide `apikey` (registro gratuito); la API de la CMF ya figuraba como "requiere apikey" en `docs/fuentes.md`. Con clave se podrían obtener colocaciones por cartera, pero no se verificó que existan por región.
- Informe de Endeudamiento (anual; deudores, deuda promedio y carga financiera por región, solo PDF): https://www.cmfchile.cl/portal/estadisticas/626/articles-102985_doc_pdf.pdf (edición 2025) y https://www.cmfchile.cl/portal/estadisticas/626/articles-89609_doc_pdf.pdf (2024). El gráfico/tabla regional no viene en planilla.
- **Mientras tanto:** la deuda de hogares regional se aproxima con las carteras de consumo y vivienda; hoy se publica solo su índice de mora (`cmf-mora90-consumo-regional`, `cmf-mora90-vivienda-regional`, `cmf-mora-menor90-*`).

## INE: ESI (ingreso medio y mediano) 2022 en adelante
- **Motivo:** los cuadros Excel por región solo llegan a 2021 (`ingreso-medio-mensual-por-región-2010---2021.xlsx`, ya incorporado como `esi-ingreso-medio-regional`). Para 2022-2025 el INE publica síntesis regionales en PDF y microdatos en RData: https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/encuesta-suplementaria-de-ingresos (carpeta "Publicaciones y anuarios / Síntesis de resultados Regiones"). Calcular medias y medianas desde los microdatos exige leer `.rdata` y aplicar factores de expansión.
- El **ingreso mediano por región** no figura en los cuadros Excel de ninguna edición.

## INE: otros
- Banco de Datos ENE (http://bancodatosene.ine.cl/): aplicación ASP.NET con formulario de perfil y postback; no tiene exportación CSV consultable. No hizo falta porque las planillas "series trimestrales (vigentes)" traen los mismos indicadores.
- `stat.ine.cl` (.Stat) solo publica medioambiente; no contiene IPC ni empleo.
- INACER (actividad económica regional, base 2014): la planilla del INE llega solo hasta 2018. El sustituto es el PIB regional trimestral del BCCh (`bcch-pib-regional-real-trimestral`).
- IPC por división: antes de 2019 las 12 divisiones COICOP y las 13 del CCIF 2018 no son comparables; la serie empalmada de divisiones (`serie-histórica-empalmada-divisiones...`) llega solo a diciembre de 2023 y no se usó. IPC por producto, subclase y región no se incorporó (miles de series; el contrato no tiene dimensión de producto).
- Archivos del IPC marcados "a la fecha" que en realidad están detenidos: la serie empalmada (CSV) termina en mayo de 2024 y el análitico de divisiones en febrero de 2024; el conector usa el archivo oficial base 2023 para lo posterior.

## Hacienda
- La planilla "Evolución de la deuda" (https://www.hacienda.cl/areas-de-trabajo/finanzas-internacionales/oficina-de-la-deuda-publica/estadisticas/evolucion-de-la-deuda-excel) trae una fila con corte parcial al 30-09-2025 que no se carga (mezclaría cierres anuales con un trimestre). La serie trimestral actual está en DIPRES (`dipres-deuda-bruta-gc-*`).
- "Composición de la deuda" (moneda, acreedor, legislación; `.../estadisticas/composicion-de-la-deuda-excel`) es una planilla anual con categorías; el contrato no tiene dimensión de categoría. No incorporada.

## DIPRES
- Ejecución presupuestaria **mensual** del Gobierno Central: los cuadros mensuales son PDF (https://www.dipres.gob.cl/598/w4-propertyvalue-15491.html). La serie trimestral (`dipres-gc-*-trimestral`) viene del Estado de Operaciones Trimestrales y parte en 2017.
- Ejecución por programas / ministerios (planillas por informe en https://www.dipres.gob.cl/598/w4-propertyvalue-15492.html): un archivo por trimestre con miles de líneas; sin serie histórica unificada.

## Superintendencia de Pensiones
- Pensiones pagadas por región y modalidad hay en archivos mensuales desde 2003; el conector carga desde enero de 2018 para limitar peticiones (edite `FIRST_PENSION_MONTH` en `sources/spensiones.py`).
- Cotizantes mensuales por región: solo hay cotizantes anuales (diciembre) por región; los mensuales están por AFP, no por región. Cotizantes por tramos de ingreso y región son trimestrales (`cotizantes_region_tramos_ingreso_imponible.xls`), sin incorporar (agregaría una dimensión de tramo).

## BCCh sin credenciales
- Encuesta Financiera de Hogares (EFH): las páginas https://www.bcentral.cl/areas/encuestas-economicas/encuesta-financiera-de-hogares y .../documentacion-encuestas-anteriores-efh devolvieron respuestas casi vacías (contenido cargado por JavaScript); no se verificó ninguna URL directa de planilla. Los indicadores descriptivos están en https://www.efhweb.cl y las bases son microdatos (no cuadros XLSX).
- La BDE regional ofrece más cuadros públicos que se leen igual con `lib_bde.py` y no se incorporaron: indicadores económicos regionales mensuales (`EST_REG_IND_ECO_01..16`: electricidad, permisos de edificación, supermercados, turismo), cuentas corrientes y vista por región (`EST_REG_IND_FIN_01..16`), mora por cartera y región (`EST_REG_IND_FIN_DD_01..16`, equivale a lo de la CMF) y PIB por actividad regional (`CCNN2018_PIB_<REGION>_ACT[_T]`). Ruta: `https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/CAP_ESTADIST_REGIONAL/MN_REGIONAL1/<cuadro>/<cuadro>`.
- El PIB regional de la BDE se ve redondeado a miles de millones de pesos (grilla HTML); la descarga Excel de la BDE exige token anti-falsificación y sesión.
