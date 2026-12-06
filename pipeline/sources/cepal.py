"""CEPALSTAT (API api-cepalstat.cepal.org), Chile.

Cada dataset sale de un indicador CEPALSTAT filtrado a Chile y a un miembro por cada
dimensión adicional (área nacional, sexo, quintil, etc.). Los ids de indicador se
descubrieron en `thematic-tree` y se verificaron contra `indicator/<id>/data`.
Si un filtro deja más de una observación por año, el dataset se descarta con error."""
from .. import common as c

NAME = "cepal"
URL = "https://api-cepalstat.cepal.org/cepalstat/api/v1/indicator/{id}/data?lang=es&format=json"
PORTAL = "https://statistics.cepal.org/portal/cepalstat/"
COUNTRY_DIM_NAME = "País__ESTANDAR"
YEAR_DIM_NAME = "Años__ESTANDAR"
LICENSE = "Términos de uso de CEPALSTAT; revisar antes de redistribuir"

# (id dataset, indicador, título, topic, unidad, descripción, filtros {prefijo de dimensión: miembro}, notas)
SPECS = [
    ("pib-por-habitante-cepal", 2206, "PIB por habitante (precios constantes, dólares)", "macro", "US$ constantes de 2018 por habitante",
     "PIB por habitante a precios constantes en dólares. Base 2018.", {}, None),
    ("pobreza-cepal", 3347, "Pobreza según CEPAL (cifras nacionales, total nacional)", "desigualdad", "% de la población",
     "Población en situación de pobreza según la línea de pobreza de la CEPAL, total nacional.",
     {"Pobreza extrema y pobreza": "Pobreza", "Área": "Nacional"},
     "Para Chile son las cifras nacionales (CASEN) con la serie de la CEPAL; la CEPAL usa su propia línea de pobreza y publica años de encuesta (no todos los años)."),
    ("pobreza-extrema-cepal", 3347, "Pobreza extrema según CEPAL (cifras nacionales, total nacional)", "desigualdad", "% de la población",
     "Población en situación de pobreza extrema (indigencia) según la línea de la CEPAL, total nacional.",
     {"Pobreza extrema y pobreza": "Pobreza extrema", "Área": "Nacional"},
     "Años de encuesta CASEN, no todos los años. Línea de pobreza extrema de la CEPAL."),
    ("pobreza-multidimensional-cepal", 4079, "Pobreza multidimensional (incidencia, total nacional)", "desigualdad", "% de la población",
     "Incidencia (H) de la pobreza multidimensional, cifras nacionales.",
     {"Área": "Nacional"},
     "Medida nacional de pobreza multidimensional; los cambios de metodología de la CASEN pueden afectar la comparabilidad."),
    ("gini-cepal", 3289, "Índice de Gini del ingreso (CEPAL, total nacional)", "desigualdad", "índice (0-1)",
     "Índice de Gini de concentración del ingreso de las personas, total nacional.",
     {"Área": "Nacional"}, "Años de encuesta CASEN, no todos los años. Escala 0 a 1, distinta del Gini 0-100 del Banco Mundial."),
    ("ingreso-quintil-1-cepal", 3324, "Participación del quintil 1 (más pobre) en el ingreso total", "desigualdad", "% del ingreso",
     "Distribución del ingreso de las personas: porcentaje del ingreso total que recibe el 20% más pobre, total nacional.",
     {"Quintil": "Quintil 1", "Área": "Nacional"}, "Años de encuesta CASEN."),
    ("ingreso-quintil-5-cepal", 3324, "Participación del quintil 5 (más rico) en el ingreso total", "desigualdad", "% del ingreso",
     "Distribución del ingreso de las personas: porcentaje del ingreso total que recibe el 20% más rico, total nacional.",
     {"Quintil": "Quintil 5", "Área": "Nacional"}, "Años de encuesta CASEN."),
    ("razon-ingreso-q5-q1-cepal", 3295, "Relación del ingreso medio entre el quintil 5 y el quintil 1", "desigualdad", "razón (veces)",
     "Cuántas veces es el ingreso medio del 20% más rico respecto del 20% más pobre, total nacional.",
     {"Área": "Nacional"}, "Años de encuesta CASEN."),
    ("participacion-top1-ingreso-nacional-cepal", 4665, "Participación del 1% más rico en el ingreso nacional", "desigualdad", "% del ingreso nacional",
     "Participación de los percentiles 99 a 100 en el ingreso nacional (World Inequality Database, vía CEPALSTAT).",
     {"Percentil": "Percentiles 99 a 100"}, "Cifras de la World Inequality Database integradas en CEPALSTAT; combinan encuestas y registros tributarios."),
    ("participacion-50-inferior-ingreso-nacional-cepal", 4665, "Participación del 50% más pobre en el ingreso nacional", "desigualdad", "% del ingreso nacional",
     "Participación de los percentiles 1 a 50 en el ingreso nacional (World Inequality Database, vía CEPALSTAT).",
     {"Percentil": "Percentiles 1 a 50"}, "Cifras de la World Inequality Database integradas en CEPALSTAT."),
    ("gasto-social-pib-cepal", 3127, "Gasto público social del gobierno central", "fiscal", "% del PIB",
     "Gasto público social total del gobierno central según clasificación por funciones del gobierno.",
     {"Clasificación de las funciones": "Gasto social"}, "Cobertura institucional: gobierno central."),
    ("gasto-salud-publico-pib-cepal", 3127, "Gasto público en salud del gobierno central", "salud", "% del PIB",
     "Gasto del gobierno central en la función Salud.",
     {"Clasificación de las funciones": "Salud"}, "Cobertura institucional: gobierno central."),
    ("gasto-educacion-publico-pib-cepal", 3127, "Gasto público en educación del gobierno central", "educacion", "% del PIB",
     "Gasto del gobierno central en la función Educación.",
     {"Clasificación de las funciones": "Educación"}, "Cobertura institucional: gobierno central."),
    ("gasto-proteccion-social-pib-cepal", 3127, "Gasto público en protección social del gobierno central", "fiscal", "% del PIB",
     "Gasto del gobierno central en la función Protección social (incluye pensiones y asistencia).",
     {"Clasificación de las funciones": "Protección social"}, "Cobertura institucional: gobierno central."),
    ("ingresos-tributarios-pib-cepal", 821, "Ingresos tributarios del gobierno central (carga tributaria)", "fiscal", "% del PIB",
     "Total de ingresos tributarios del gobierno central, sin contribuciones sociales.",
     {"Cobertura institucional": "Gobierno central", "Clasificacion_impuestos": "Total ingresos tributarios"},
     "No incluye contribuciones a la seguridad social; las definiciones de la OCDE (Revenue Statistics) son de gobierno general y difieren."),
    ("deuda-publica-gobierno-central-pib-cepal", 1240, "Deuda pública total del gobierno central", "fiscal", "% del PIB",
     "Saldo de la deuda pública total del gobierno central, clasificación por residencia.",
     {"Cobertura institucional": "Gobierno central", "Clasificación_deuda": "Total deuda pública"}, None),
    ("ingresos-recursos-naturales-pib-cepal", 3352, "Ingresos públicos de recursos naturales no renovables (minería)", "fiscal", "% del PIB",
     "Ingresos fiscales totales provenientes de la minería (impuestos, regalías y dividendos de empresas públicas).",
     {"Clasificación económica": "Ingresos totales"}, None),
    ("deuda-externa-pib-cepal", 746, "Deuda externa total", "externo", "% del PIB",
     "Deuda externa total como porcentaje del PIB.", {}, None),
    ("participacion-laboral-cepal", 2470, "Tasa de participación en la fuerza de trabajo (ambos sexos)", "empleo", "% (tasa anual media)",
     "Tasa de participación laboral anual media, ambos sexos.", {"Sexo": "Ambos sexos"}, None),
    ("participacion-laboral-mujeres-cepal", 2470, "Tasa de participación en la fuerza de trabajo, mujeres", "empleo", "% (tasa anual media)",
     "Tasa de participación laboral anual media de las mujeres.", {"Sexo": "Mujeres"}, None),
    ("desocupacion-cepal", 127, "Tasa de desocupación (ambos sexos)", "empleo", "% (tasa anual media)",
     "Tasa de desocupación anual media, ambos sexos.", {"Sexo": "Ambos sexos"}, None),
    ("desocupacion-mujeres-cepal", 127, "Tasa de desocupación, mujeres", "empleo", "% (tasa anual media)",
     "Tasa de desocupación anual media de las mujeres.", {"Sexo": "Mujeres"}, None),
    ("empleo-informal-cepal", 5095, "Proporción de empleo informal (ambos sexos, 19ª CIET)", "empleo", "% del empleo total",
     "Empleo informal como proporción del empleo total, sin desglose por sector, ambos sexos (ODS 8.3.1).",
     {"Actividad": "Sin desglose", "Sexo": "Ambos sexos"}, "Definición de la 19ª Conferencia Internacional de Estadísticos del Trabajo (OIT)."),
    ("salario-medio-real-cepal", 341, "Salario medio real anual (índice 2018 = 100)", "empleo", "índice (2018 = 100)",
     "Índice del salario medio real anual.", {}, None),
    ("salario-minimo-real-cepal", 340, "Salario mínimo real (índice 2018 = 100)", "empleo", "índice (2018 = 100)",
     "Índice del salario mínimo real.", {}, None),
    ("participacion-trabajo-pib-cepal", 4117, "Proporción del PIB generada por el trabajo", "macro", "% del PIB",
     "Participación de las remuneraciones del trabajo en el PIB (ODS 10.4.1).", {}, None),
]


def _fetch(ind_id):
    body = c.http_json(URL.format(id=ind_id), timeout=120)["body"]
    dims = {d["name"]: d for d in body["dimensions"]}
    return body, dims


def _select(body, dims, filters):
    cdim, ydim = dims[COUNTRY_DIM_NAME], dims[YEAR_DIM_NAME]
    chile = [m["id"] for m in cdim["members"] if m["name"] == "Chile"]
    assert len(chile) == 1, "no se halló un único miembro 'Chile'"
    ck, yk = f"dim_{cdim['id']}", f"dim_{ydim['id']}"
    years = {m["id"]: m["name"] for m in ydim["members"]}
    conds = []
    for prefix, member in filters.items():
        cand = [d for n, d in dims.items() if n.startswith(prefix) and d is not cdim and d is not ydim]
        assert len(cand) == 1, f"dimensión '{prefix}' ambigua o inexistente"
        ms = [m["id"] for m in cand[0]["members"] if m["name"] == member] or \
             [m["id"] for m in cand[0]["members"] if m["name"].startswith(member)]
        assert len(ms) == 1, f"miembro '{member}' no único en '{prefix}': {len(ms)}"
        conds.append((f"dim_{cand[0]['id']}", ms[0]))
    rows = {}
    for d in body["data"]:
        if d[ck] != chile[0] or d["value"] in (None, ""):
            continue
        if any(d[k] != v for k, v in conds):
            continue
        y = years[d[yk]]
        if y in rows:
            raise ValueError(f"más de un valor para {y}; faltan filtros")
        rows[y] = float(d["value"])
    return [{"date": y, "value": v} for y, v in rows.items()]


def run():
    cache = {}
    for id_, ind, title, topic, unit, desc, filters, notes in SPECS:
        try:
            if ind not in cache:
                try:
                    cache[ind] = _fetch(ind)
                except Exception as e:
                    cache[ind] = e
            if isinstance(cache[ind], Exception):
                raise cache[ind]
            body, dims = cache[ind]
            rows = _select(body, dims, filters)
            md = body["metadata"]
            meta = c.make_meta(
                id_, title, desc, topic, "pais", "A", unit,
                "Comisión Económica para América Latina y el Caribe", "CEPAL",
                PORTAL, URL.format(id=ind), LICENSE,
                c.citation("CEPAL", f"CEPALSTAT, indicador {ind}: {md['indicator_name']}, Chile",
                           "Comisión Económica para América Latina y el Caribe, base de datos CEPALSTAT"),
                extra={"notes": notes} if notes else None)
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
