# Cargas manuales (nivel comunal)

Hoy ningún conector comunal depende de archivos manuales: CASEN/SAE, SII y SINIM se descargan solos. Esta carpeta es el respaldo.

## `casen_sae_comunal.csv` (respaldo de `sources/casen.py`)
`casen.py` lo lee solo si falla la descarga automática de un indicador. No existe por defecto: solo se crea si el Observatorio cambia las URL.

Formato (UTF-8, separador `,`, líneas que empiezan con `#` se ignoran):
```
indicador,year,comuna_code,value
ingresos,2024,01101,16.17
multidimensional,2024,01101,18.55
```
- `indicador`: `ingresos` (pobreza por ingresos) o `multidimensional`.
- `value`: porcentaje de personas en pobreza (0-100), no fracción.
- `comuna_code`: CUT de 5 dígitos con cero inicial (`lib_comunas.COMUNAS`).

### Cómo actualizar
1. Entrar a https://observatorio.ministeriodesarrollosocial.gob.cl/pobreza-comunal y abrir la página del año nuevo (`/pobreza-comunal-AAAA`; hoy 2011, 2013, 2015, 2017, 2020, 2022 y 2024).
2. Las planillas viven en `https://observatorio.ministeriodesarrollosocial.gob.cl/storage/docs/pobreza-comunal/AAAA/<archivo>.xlsx`. Las URL vigentes (2026-12-06) están en `FILES` de `pipeline/sources/casen.py`: al aparecer un año nuevo basta agregar una línea ahí.
3. Si la planilla cambia de formato, descargarla y volcar a este CSV las columnas "Código" y "Porcentaje de personas en situación de pobreza ..." (multiplicadas por 100 si vienen como fracción).
4. `python3 pipeline/run.py casen`.
