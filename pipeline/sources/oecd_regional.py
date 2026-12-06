"""OCDE SDMX, estadísticas regionales (agencia OECD.CFE.EDS), nivel TL2 de Chile.
Las claves SDMX filtran las 16 regiones (códigos OCDE CL01..CL16 = CUT).

Se descarga cada dataflow una sola vez (una request por flujo, con pausa y reintento ante 429) y de él se
extraen las series pedidas filtrando por columnas SDMX (MEASURE, ACTIVITY, UNIT_MEASURE...). Cada clave
fue verificada con una llamada real (ver pipeline/README.md)."""
import os
from .. import common as c
from .. import lib_oecd as ox

NAME = "oecd-regional"

# Dataflows usados: nombre corto -> (flujo con versión, n.º de dimensiones, nombre legible para la cita)
FLOWS = {
    "GDP": ("DSD_REG_ECO@DF_GDP,2.4", 8, "Gross domestic product - Regions"),
    "GVA": ("DSD_REG_ECO@DF_GVA,2.4", 8, "Gross value added by main economic activity - Regions"),
    "EMPA": ("DSD_REG_ECO@DF_EMP,2.4", 8, "Employment by main economic activity - Regions"),
    "LPR": ("DSD_REG_ECO@DF_LPR,2.4", 8, "Labour productivity by main economic activity - Regions"),
    "INC": ("DSD_REG_ECO@DF_INC,2.4", 8, "Income - Regions"),
    "TRAD": ("DSD_REG_ECO@DF_TRAD,2.4", 8, "International trade - Regions"),
    "RATES": ("DSD_REG_LAB@DF_RATES,2.4", None, "Labour indicators rates - Regions"),
    "DENS": ("DSD_REG_DEMO@DF_DENSITY,2.4", 8, "Population density - Regions"),
    "BROAD": ("DSD_REG_DEMO@DF_POP_BROAD,2.4", 8, "Population by broad age groups - Regions"),
    "DEPEND": ("DSD_REG_DEMO@DF_DEPEND,2.4", 8, "Dependency rates - Regions"),
    "FERT": ("DSD_REG_DEMO@DF_FERTILITY,2.4", 8, "Fertility - Regions"),
    "LIFE": ("DSD_REG_DEMO@DF_LIFE_EXP,2.4", 8, "Life expectancy - Regions"),
    "DEATH": ("DSD_REG_DEMO@DF_DEATH_5Y,2.4", 8, "Deaths by 5-year age groups - Regions"),
    "MIGR": ("DSD_REG_DEMO@DF_MIGR_FLOW,2.4", 8, "International migration flows - Regions"),
    "MOB": ("DSD_REG_DEMO@DF_MOBILITY,2.4", 8, "Population mobility within the country - Regions"),
    "ATTAIN": ("DSD_REG_EDU@DF_ATTAIN,2.5", 10, "Educational attainment - Regions"),
    "ENROL": ("DSD_REG_EDU@DF_ENROL,2.5", 10, "Students enrolment - Regions"),
    "EXCLU": ("DSD_REG_EDU@DF_EXCLU,2.5", 10, "Youth exclusion from education - Regions"),
    "TRAIN": ("DSD_REG_EDU@DF_TRAINING,2.5", 10, "Adult training - Regions"),
    "ENECONS": ("DSD_REG_ENE@DF_ENE_CONSUMPTION,2.5", 7, "Final energy consumption - Regions"),
    "ELEC": ("DSD_REG_ENE@DF_PROD_ELEC,2.5", 7, "Electricity generation - Regions"),
    "GHG": ("DSD_REG_CLIM@DF_GHG,2.4", 10, "Greenhouse gas emissions - Regions"),
    "TEMP": ("DSD_REG_CLIM@DF_AIR_TEMP,2.5", 10, "Air temperature, hot days, tropical nights and icing days - Regions"),
    "PREC": ("DSD_REG_CLIM@DF_PRECIPITATION,2.4", 10, "Precipitation - Regions"),
}

# Actividades económicas de la OCDE (ISIC rev.4)
ACT = {
    "A": "agricultura, silvicultura y pesca", "BTE": "industria (minería, manufactura, energía y agua)",
    "C": "manufactura", "F": "construcción", "GTI": "comercio, transporte, alojamiento y comida",
    "J": "información y comunicaciones", "K": "actividades financieras y de seguros",
    "L": "actividades inmobiliarias", "M_N": "servicios profesionales y administrativos",
    "OTQ": "administración pública, defensa, educación y salud", "RTU": "otros servicios",
}

SPECS = []  # (id, flujo, {filtros}, título, topic, unidad, descripción)


def add(id_, flow, filt, title, topic, unit, desc):
    SPECS.append((id_, flow, filt, title, topic, unit, desc))


# --- Economía (los tres originales conservan id y claves) ---
add("pib-regional-per-capita", "GDP", dict(MEASURE="GDP", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD_PPP_PS"),
    "PIB regional per cápita", "regional", "US$ PPA corrientes por habitante",
    "PIB por habitante de cada región, en dólares PPA a precios corrientes.")
add("pib-regional-real", "GDP", dict(MEASURE="GDP", ACTIVITY="_T", PRICES="Q", UNIT_MEASURE="XDC"),
    "PIB regional real", "regional", "millones de pesos de 2020",
    "PIB regional en volumen (precios constantes de 2020), millones de pesos chilenos.")
add("pib-regional-corriente", "GDP", dict(MEASURE="GDP", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="XDC"),
    "PIB regional a precios corrientes", "regional", "millones de pesos corrientes",
    "PIB de cada región a precios corrientes, millones de pesos chilenos.")
add("pib-regional-real-per-capita", "GDP", dict(MEASURE="GDP", ACTIVITY="_T", PRICES="Q", UNIT_MEASURE="XDC_PS"),
    "PIB regional real per cápita", "regional", "pesos de 2020 por habitante",
    "PIB regional en volumen (precios constantes de 2020) por habitante, pesos chilenos.")
add("pib-regional-usd-ppa", "GDP", dict(MEASURE="GDP", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD_PPP"),
    "PIB regional en dólares PPA", "regional", "millones de US$ PPA corrientes",
    "PIB de cada región en millones de dólares de paridad de poder adquisitivo, a precios corrientes.")
for k, name in ACT.items():
    add(f"vab-participacion-{k.lower().replace('_', '')}-region", "GVA",
        dict(MEASURE="GVA", ACTIVITY=k, PRICES="D", UNIT_MEASURE="PT_B1G"),
        f"VAB regional: participación de {name}", "regional", "% del VAB regional",
        f"Participación de la actividad «{name}» en el valor agregado bruto (VAB) de la región. "
        "Nota: la OCDE no separa la minería, que está dentro de «industria»." if k == "BTE" else
        f"Participación de la actividad «{name}» en el valor agregado bruto (VAB) de la región.")
add("vab-regional-corriente", "GVA", dict(MEASURE="GVA", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="XDC"),
    "VAB regional a precios corrientes", "regional", "millones de pesos corrientes",
    "Valor agregado bruto total de cada región a precios corrientes, millones de pesos chilenos.")
for k, name in ACT.items():
    add(f"vab-{k.lower().replace('_', '')}-region", "GVA", dict(MEASURE="GVA", ACTIVITY=k, PRICES="V", UNIT_MEASURE="XDC"),
        f"VAB regional de {name}", "regional", "millones de pesos corrientes",
        f"Valor agregado bruto de la actividad «{name}» por región, millones de pesos corrientes.")
add("productividad-laboral-region", "LPR", dict(MEASURE="LAB_PROD", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD_PPP_WR"),
    "Productividad laboral regional", "regional", "US$ PPA corrientes por ocupado",
    "Valor agregado bruto por trabajador, en dólares PPA a precios corrientes.")
add("productividad-laboral-real-region", "LPR", dict(MEASURE="LAB_PROD", ACTIVITY="_T", PRICES="Q", UNIT_MEASURE="XDC_WR"),
    "Productividad laboral regional real", "regional", "pesos de 2020 por ocupado",
    "Valor agregado bruto en volumen (pesos de 2020) por trabajador.")
for k, name in ACT.items():
    if k in ("J", "K", "L"):
        continue  # la OCDE entrega estas con otra apertura (GTI, OTQ...) solo en algunos flujos
    add(f"productividad-{k.lower().replace('_', '')}-region", "LPR",
        dict(MEASURE="LAB_PROD", ACTIVITY=k, PRICES="V", UNIT_MEASURE="USD_PPP_WR"),
        f"Productividad laboral regional: {name}", "regional", "US$ PPA corrientes por ocupado",
        f"VAB por trabajador de la actividad «{name}», en dólares PPA a precios corrientes.")
add("ingreso-disponible-hogares-region", "INC", dict(MEASURE="B6N", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD_PPP_PS"),
    "Ingreso disponible neto de los hogares per cápita", "regional", "US$ PPA corrientes por habitante",
    "Ingreso disponible neto de los hogares por habitante, en dólares PPA a precios corrientes.")
add("exportaciones-regionales-usd", "TRAD", dict(MEASURE="X", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD"),
    "Exportaciones regionales de bienes", "externo", "millones de US$ corrientes",
    "Exportaciones de bienes por región de origen, millones de dólares corrientes.")
add("exportaciones-regionales-per-capita", "TRAD", dict(MEASURE="X", ACTIVITY="_T", PRICES="V", UNIT_MEASURE="USD_PS"),
    "Exportaciones regionales per cápita", "externo", "US$ corrientes por habitante",
    "Exportaciones de bienes por región de origen y por habitante, dólares corrientes.")

# --- Empleo ---
add("ocupados-region", "EMPA", dict(MEASURE="EMP", ACTIVITY="_T", UNIT_MEASURE="PS"),
    "Ocupados por región", "empleo", "personas (miles)",
    "Personas ocupadas en cada región, todas las actividades. Verificar escala en unit.")
for k, name in ACT.items():
    add(f"ocupados-{k.lower().replace('_', '')}-region", "EMPA", dict(MEASURE="EMP", ACTIVITY=k, UNIT_MEASURE="PS"),
        f"Ocupados en {name} por región", "empleo", "personas (miles)",
        f"Personas ocupadas en la actividad «{name}», por región.")
add("tasa-empleo-region", "EMPA", dict(MEASURE="EMP", ACTIVITY="_T", UNIT_MEASURE="PT_POP"),
    "Ocupados como porcentaje de la población", "empleo", "% de la población",
    "Ocupados sobre población total de la región (no es la tasa de ocupación de 15-64 años).")

# --- Demografía ---
add("poblacion-region", "DENS", dict(MEASURE="POP", AGE="_T", SEX="_T", UNIT_MEASURE="PS"),
    "Población por región", "demografia", "personas", "Población total de cada región.")
add("densidad-poblacional-region", "DENS", dict(MEASURE="POP", AGE="_T", SEX="_T", UNIT_MEASURE="PS_KM2"),
    "Densidad poblacional por región", "demografia", "habitantes por km²", "Población por kilómetro cuadrado.")
for age, nm in (("Y_LT15", "menor de 15 años"), ("Y15T64", "de 15 a 64 años"), ("Y_GE65", "de 65 años o más")):
    add(f"poblacion-{age.lower().replace('_', '')}-region", "BROAD", dict(MEASURE="POP", AGE=age, SEX="_T", UNIT_MEASURE="PT_POP"),
        f"Población {nm} (% del total)", "demografia", "% de la población", f"Porcentaje de la población regional {nm}.")
for age, nm in (("Y_LT15", "infantil (menores de 15 por cada 100 de 15-64)"), ("Y_GE65", "de vejez (65 o más por cada 100 de 15-64)"),
                ("Y_LT15_GE65", "total (menores de 15 y mayores de 64 por cada 100 de 15-64)")):
    add(f"dependencia-{age.lower().replace('_', '')}-region", "DEPEND",
        dict(MEASURE="DEPEND_RATIO", AGE=age, SEX="_T", UNIT_MEASURE="PT_POP_Y15T64"),
        f"Tasa de dependencia {nm.split(' (')[0]}", "demografia", "por cada 100 personas de 15-64 años",
        f"Razón de dependencia {nm}.")
add("esperanza-vida-region", "LIFE", dict(MEASURE="LFEXP", AGE="Y0", SEX="_T", UNIT_MEASURE="Y"),
    "Esperanza de vida al nacer", "salud", "años", "Esperanza de vida al nacer, ambos sexos.")
add("esperanza-vida-mujeres-region", "LIFE", dict(MEASURE="LFEXP", AGE="Y0", SEX="F", UNIT_MEASURE="Y"),
    "Esperanza de vida al nacer, mujeres", "salud", "años", "Esperanza de vida al nacer de las mujeres.")
add("esperanza-vida-hombres-region", "LIFE", dict(MEASURE="LFEXP", AGE="Y0", SEX="M", UNIT_MEASURE="Y"),
    "Esperanza de vida al nacer, hombres", "salud", "años", "Esperanza de vida al nacer de los hombres.")
add("migracion-internacional-region", "MIGR", dict(MEASURE="INMIG", AGE="_T", SEX="_T", UNIT_MEASURE="PT_POP"),
    "Inmigración internacional (% de la población)", "demografia", "% de la población",
    "Flujo anual de inmigrantes internacionales como porcentaje de la población regional.")
add("migracion-interna-neta-region", "MOB", dict(MEASURE="NETMOB", AGE="_T", SEX="_T", UNIT_MEASURE="PT_POP"),
    "Migración interna neta (% de la población)", "demografia", "% de la población",
    "Entradas menos salidas de población dentro del país, como porcentaje de la población regional.")

# --- Educación ---
for edu, nm in (("ISCED11_0T2", "hasta educación básica (CINE 0-2)"), ("ISCED11_3_4", "educación media (CINE 3-4)"),
                ("ISCED11_5T8", "educación terciaria (CINE 5-8)")):
    add(f"nivel-educacional-{edu.lower().replace('isced11_', '')}-region", "ATTAIN",
        dict(MEASURE="NEAC_SHARE_EA", AGE="Y25T64", SEX="_T", EDUCATION_LEV=edu, UNIT_MEASURE="PT_POP_SEX_AGE"),
        f"Población de 25-64 años con {nm}", "educacion", "% de la población de 25-64 años",
        f"Porcentaje de la población de 25 a 64 años cuyo mayor nivel alcanzado es: {nm}.")
add("matricula-15-19-region", "ENROL", dict(MEASURE="ENRL_RATE", AGE="Y15T19", SEX="_T", UNIT_MEASURE="PT_POP_SEX_AGE"),
    "Tasa de matrícula de 15 a 19 años", "educacion", "% de la población de 15-19 años",
    "Población de 15 a 19 años matriculada en educación formal.")
add("matricula-20-29-region", "ENROL", dict(MEASURE="ENRL_RATE", AGE="Y20T29", SEX="_T", UNIT_MEASURE="PT_POP_SEX_AGE"),
    "Tasa de matrícula de 20 a 29 años", "educacion", "% de la población de 20-29 años",
    "Población de 20 a 29 años matriculada en educación formal.")

# --- Energía y medio ambiente ---
add("consumo-energia-final-region", "ENECONS", dict(MEASURE="ENE_CONS_T", END_USE_SECTOR="_T", UNIT_MEASURE="GWH"),
    "Consumo final de energía", "energia", "GWh", "Consumo final de energía de todas las fuentes y sectores.")
add("consumo-electricidad-region", "ENECONS", dict(MEASURE="ENE_CONS_ELEC", END_USE_SECTOR="_T", UNIT_MEASURE="GWH"),
    "Consumo final de electricidad", "energia", "GWh", "Consumo final de electricidad de todos los sectores.")
add("emisiones-gei-region", "GHG", dict(MEASURE="GHG_REG_TOTAL", UNIT_MEASURE="T_CO2E"),
    "Emisiones de gases de efecto invernadero", "medioambiente", "toneladas de CO2 equivalente",
    "Emisiones totales de gases de efecto invernadero de la región (inventario EDGAR).")
add("emisiones-gei-per-capita-region", "GHG", dict(MEASURE="GHG_REG_TOTAL", UNIT_MEASURE="T_CO2E_PS"),
    "Emisiones de gases de efecto invernadero per cápita", "medioambiente", "toneladas de CO2e por habitante",
    "Emisiones totales de gases de efecto invernadero por habitante.")
add("temperatura-media-region", "TEMP", dict(MEASURE="AIR_TEMP2M", UNIT_MEASURE="C"),
    "Temperatura media del aire", "medioambiente", "°C", "Temperatura media anual del aire a 2 m.")
add("dias-calurosos-region", "TEMP", dict(MEASURE="HOT_DAYS", UNIT_MEASURE="D"),
    "Días calurosos al año", "medioambiente", "días", "Número de días al año con temperatura máxima alta según definición OCDE.")
add("precipitacion-anual-region", "PREC", dict(MEASURE="PRECIP_SUM", UNIT_MEASURE="MM"),
    "Precipitación anual", "medioambiente", "mm", "Precipitación acumulada anual.")

FLOW_DIMS_OVERRIDE = {}


def run():
    cache = os.environ.get("OECD_CACHE_DIR")
    data = {}
    for short in sorted({s[1] for s in SPECS}):
        flow, nd, flowname = FLOWS[short]
        try:
            data[short] = ox.flow_rows(flow, nd, cache)
        except Exception as e:
            c.record_error(NAME, f"{flow}: {e}")
    for id_, short, filt, title, topic, unit, desc in SPECS:
        if short not in data:
            continue
        try:
            url, rows_in = data[short]
            flow, _, flowname = FLOWS[short]
            rows = []
            for r in rows_in:
                if r["COUNTRY"] != "CHL" if "COUNTRY" in r else False:
                    continue
                if r["OBS_VALUE"] == "" or any(r.get(k) != v for k, v in filt.items()):
                    continue
                code = r["REF_AREA"][2:]
                if code not in c.REGIONS:
                    continue
                rows.append({"date": r["TIME_PERIOD"], "value": float(r["OBS_VALUE"]),
                             "region_code": code, "region": c.REGIONS[code]})
            meta = c.make_meta(
                id_, title, desc, topic, "region", "A", unit,
                "Organización para la Cooperación y el Desarrollo Económicos", "OCDE",
                "https://data-explorer.oecd.org/",
                url, "Términos de la OCDE (https://www.oecd.org/en/about/terms-conditions.html), CC BY 4.0 salvo indicación",
                c.citation("OECD", f"{flowname}, Chile, nivel territorial TL2 (regiones)",
                           f"OECD Regional Statistics ({flow.replace(',', ' v')}), OECD Data Explorer"),
                {"region_code_system": "CUT-2"})
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
