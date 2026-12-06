"""Censo de Población y Vivienda 2024 (INE) por comuna, desde las planillas XLSX de https://censo2024.ine.gob.cl/estadisticas/.
Cada planilla trae hojas numeradas (región / comuna). Aquí se leen solo las hojas comunales. Fecha de referencia: 2024
(el Censo se levantó entre el 9 de marzo y el 31 de julio de 2024; "año" = 2024)."""
import re
from .. import common as c
from .. import lib_comunas as L
from .. import lib_xl as X

NAME = "censo"
PAGE = "https://censo2024.ine.gob.cl/estadisticas/"
BASE = "https://censo2024.ine.gob.cl/wp-content/uploads/"
FILES = {
    "D1": "2025/03/D1_Poblacion-censada-por-sexo-y-edad-en-grupos-quinquenales.xlsx",
    "D2": "2025/03/D2_Indice-de-envejecimiento-por-sexo.xlsx",
    "D4": "2025/04/D4_Inmigracion-Internacional.xlsx",
    "D6": "2025/04/D6_Fecundidad.xlsx",
    "V1": "2025/03/V1_Viviendas-y-hogares-censados.xlsx",
    "V3": "2025/05/V3_N-de-dormitorios-hacinamiento-y-viv-con-mas-de-un-hogar.xlsx",
    "P1": "2025/06/P1-Discapacidad.xlsx",
    "P2": "2025/06/P2-Pueblos-indigenas.xlsx",
    "P7": "2025/06/P7_Educacion.xlsx",
}
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = ("Información pública del INE, Censo 2024 (https://censo2024.ine.gob.cl/); "
           "el INE permite su uso citando la fuente (sin licencia explícita en las planillas)")
NOTE = ("Resultados del Censo 2024 publicados por el INE (población efectivamente censada, no proyección). "
        "Los resultados definitivos pueden diferir de las proyecciones y estimaciones previas basadas en el Censo 2017. "
        "Las comunas sin dato en una planilla (p. ej. Antártica en algunos indicadores) quedan fuera del dataset. ")


def _table(data, sheet):
    """Filas de una hoja comunal como dicts {encabezado: valor} (omite la fila País y las vacías)."""
    rows = X.read_sheet(data, sheet)
    hi = next(i for i, r in enumerate(rows) if r and str(r[0]).strip().lower().startswith("código región"))
    head = [re.sub(r"\s*/[A-Z]\s*$", "", str(h or "").strip()) for h in rows[hi]]
    out = []
    for r in rows[hi + 1:]:
        code = next((v for h, v in zip(head, r) if h.lower().replace("ó", "o").startswith("codigo comuna")), None)
        if not isinstance(code, (int, float)) or int(code) == 0:
            continue
        d = {h: v for h, v in zip(head, r)}
        d["_cut"] = "%05d" % int(code)
        out.append(d)
    return out


def _col(row, startswith):
    for k, v in row.items():
        if k.lower().startswith(startswith.lower()):
            return v
    raise KeyError(startswith)


def _num(v):
    return float(v) if isinstance(v, (int, float)) else None


def run():
    data = {}
    for k, f in FILES.items():
        try:
            data[k] = L.download(BASE + f)
        except Exception as e:
            c.record_error(NAME, f"no se pudo descargar {k}: {e}")

    cite = c.citation(AUTHOR, "Censo de Población y Vivienda 2024, resultados por comuna (planillas D1, D2, D4, D6, V1, V3, P1, P2, P7)",
                      "INE, " + PAGE, 2025)
    pop = {}  # cut -> población censada
    defs = []  # (id, título, descripción, unidad, topic, rows, extra_note)

    def add(id_, title, desc, unit, topic, vals, extra=""):
        defs.append((id_, title, desc, unit, topic, [L.comuna_row(k, "2024", v) for k, v in vals.items() if v is not None], extra))

    if "D1" in data:
        t = _table(data["D1"], "2")
        pt = {r["_cut"]: _num(_col(r, "Población censada")) for r in t}
        pop = {k: v for k, v in pt.items() if v}
        add("censo2024-poblacion-comuna", "Población censada 2024 por comuna",
            "Población total efectivamente censada en la comuna en el Censo 2024.", "personas", "demografia", pt)
        add("censo2024-hombres-comuna", "Hombres censados 2024 por comuna",
            "Población masculina censada en la comuna en el Censo 2024.", "personas", "demografia",
            {r["_cut"]: _num(r["Hombres"]) for r in t})
        add("censo2024-mujeres-comuna", "Mujeres censadas 2024 por comuna",
            "Población femenina censada en la comuna en el Censo 2024.", "personas", "demografia",
            {r["_cut"]: _num(r["Mujeres"]) for r in t})
        add("censo2024-razon-hombre-mujer-comuna", "Razón hombre-mujer 2024 por comuna",
            "Hombres por cada 100 mujeres censados en la comuna (Censo 2024), según lo publicado por el INE.",
            "hombres por 100 mujeres", "demografia", {r["_cut"]: _num(_col(r, "Razón")) for r in t})
    if pop and "D2" in data:
        t = [r for r in _table(data["D2"], "2") if str(r["Sexo"]).startswith("Total")]
        g = lambda key: {r["_cut"]: _num(r[key]) for r in t}
        for key, tid, title in (("0-14", "0-14", "Población de 0 a 14 años"), ("15-64", "15-64", "Población de 15 a 64 años"),
                                ("65 años o más", "65mas", "Población de 65 años o más")):
            add(f"censo2024-poblacion-{tid}-comuna", f"{title} (Censo 2024) por comuna",
                f"{title} censada en la comuna (Censo 2024).", "personas", "demografia", g(key))
            add(f"censo2024-pct-{tid}-comuna", f"{title}, % de la población (Censo 2024)",
                f"Porcentaje de la población censada de la comuna que tiene {title.lower().replace('población de ', '')}.", "% de la población",
                "demografia", {k: round(v / pop[k] * 100, 2) for k, v in g(key).items() if v is not None and k in pop},
                "Derivada: tramo de edad / población censada de la comuna. ")
        add("censo2024-indice-envejecimiento-comuna", "Índice de envejecimiento 2024 por comuna",
            "Personas de 65 años o más por cada 100 personas de 0 a 14 años (Censo 2024), según lo publicado por el INE.",
            "mayores de 64 por 100 menores de 15", "demografia", g("Índice de envejecimiento"))
    if "V1" in data:
        t = _table(data["V1"], "2")
        add("censo2024-viviendas-comuna", "Viviendas censadas 2024 por comuna",
            "Total de viviendas (particulares y colectivas) censadas en la comuna.", "viviendas", "vivienda",
            {r["_cut"]: _num(r["Viviendas censadas"]) for r in t})
        add("censo2024-viviendas-ocupadas-comuna", "Viviendas particulares ocupadas 2024 por comuna",
            "Viviendas particulares ocupadas (con moradores presentes o ausentes) censadas en la comuna.", "viviendas", "vivienda",
            {r["_cut"]: _num(r["Viviendas particulares ocupadas"]) for r in t})
        add("censo2024-pct-viviendas-desocupadas-comuna", "Viviendas particulares desocupadas, % del total (Censo 2024)",
            "Viviendas particulares desocupadas (en venta o arriendo, de temporada, abandonadas u otra razón) como % de las viviendas censadas.",
            "% de las viviendas censadas", "vivienda",
            {r["_cut"]: round(r["Viviendas particulares desocupadas"] / r["Viviendas censadas"] * 100, 2)
             for r in t if _num(r["Viviendas censadas"])},
            "Derivada: viviendas particulares desocupadas / viviendas censadas. Las comunas turísticas tienen muchas viviendas de temporada. ")
        t = _table(data["V1"], "6")
        add("censo2024-hogares-comuna", "Hogares censados 2024 por comuna",
            "Número de hogares censados en la comuna.", "hogares", "demografia", {r["_cut"]: _num(_col(r, "Hogares censados")) for r in t})
        add("censo2024-personas-por-hogar-comuna", "Promedio de personas por hogar 2024 por comuna",
            "Promedio de personas por hogar censado en la comuna, según el INE.", "personas por hogar", "demografia",
            {r["_cut"]: _num(_col(r, "Promedio de personas")) for r in t})
    if "V3" in data:
        t = _table(data["V3"], "4")
        vals = {}
        for r in t:
            tot = _num(_col(r, "Viviendas particulares ocupadas"))
            m, cr = _num(_col(r, "Viviendas con hacinamiento medio")), _num(_col(r, "Viviendas con hacinamiento crítico"))
            if tot and m is not None and cr is not None:
                vals[r["_cut"]] = round((m + cr) / tot * 100, 2)
        add("censo2024-pct-hacinamiento-comuna", "Viviendas con hacinamiento (medio o crítico), % (Censo 2024)",
            "Porcentaje de viviendas particulares ocupadas con moradores presentes en situación de hacinamiento medio o crítico.",
            "% de las viviendas ocupadas con moradores presentes", "vivienda", vals,
            "Derivada: (hacinamiento medio + crítico) / viviendas ocupadas con moradores presentes (incluye las con índice ignorado en el denominador). "
            "Índice de hacinamiento según la definición del INE (personas por dormitorio). ")
    if pop and "D4" in data:
        t = [r for r in _table(data["D4"], "4") if str(_col(r, "País o continente")).startswith("Total nacidos fuera")]
        imm = {r["_cut"]: _num(_col(r, "Inmigrantes internacionales")) for r in t}
        add("censo2024-inmigrantes-comuna", "Inmigrantes internacionales 2024 por comuna",
            "Personas nacidas fuera de Chile residentes en la comuna según el Censo 2024.", "personas", "demografia", imm)
        add("censo2024-pct-inmigrantes-comuna", "Inmigrantes internacionales, % de la población (Censo 2024)",
            "Personas nacidas fuera de Chile como % de la población censada de la comuna.", "% de la población", "demografia",
            {k: round(v / pop[k] * 100, 2) for k, v in imm.items() if v is not None and k in pop},
            "Derivada: inmigrantes / población censada (el denominador incluye las personas con lugar de nacimiento no declarado, "
            "por lo que el porcentaje subestima levemente la proporción de inmigrantes). ")
    if pop and "P2" in data:
        t = _table(data["P2"], "2")
        ind = {r["_cut"]: _num(_col(r, "Población que es o se considera")) for r in t}
        add("censo2024-pueblos-originarios-comuna", "Población perteneciente a pueblos originarios 2024 por comuna",
            "Personas que son o se consideran pertenecientes a un pueblo indígena u originario (autoidentificación) en el Censo 2024.",
            "personas", "demografia", ind)
        add("censo2024-pct-pueblos-originarios-comuna", "Pueblos originarios, % de la población (Censo 2024)",
            "Personas que se identifican con un pueblo indígena u originario como % de la población censada de la comuna.",
            "% de la población", "demografia", {k: round(v / pop[k] * 100, 2) for k, v in ind.items() if v is not None and k in pop},
            "Derivada: población indígena / población censada. Se basa en la autoidentificación; revisar la nota metodológica del INE antes de comparar con el Censo 2017. ")
    if "P7" in data:
        t = [r for r in _table(data["P7"], "4") if str(r["Sexo"]).startswith("Total")]
        add("censo2024-escolaridad-promedio-comuna", "Años de escolaridad promedio 2024 por comuna",
            "Años de escolaridad promedio de la población de la comuna (todas las edades), Censo 2024.", "años de estudio", "educacion",
            {r["_cut"]: _num(_col(r, "Años de escolaridad promedio")) for r in t},
            "Incluye a niños y jóvenes que aún estudian; para comparar comunas es mejor la versión de 18 años o más. ")
        add("censo2024-escolaridad-18mas-comuna", "Años de escolaridad promedio de la población de 18 años o más, 2024 por comuna",
            "Años de escolaridad promedio de las personas de 18 años o más en la comuna, Censo 2024.", "años de estudio", "educacion",
            {r["_cut"]: _num(_col(r, "Años de escolaridad promedio para la población de 18")) for r in t})
        t = _table(data["P7"], "2")
        add("censo2024-pct-educacion-superior-comuna", "Población con educación superior como nivel más alto alcanzado, % (Censo 2024)",
            "Porcentaje de la población censada cuyo nivel educativo más alto alcanzado es educación superior.",
            "% de la población", "educacion",
            {r["_cut"]: round(r["Superior"] / r["Población censada"] * 100, 2) for r in t if _num(r["Población censada"])},
            "Derivada: personas con nivel superior / población censada (todas las edades, incluidos niños y personas con nivel no declarado). ")
        t = _table(data["P7"], "8")
        for key, tid, nm in (("Parvularia", "parvularia", "educación parvularia"), ("Básica", "basica", "educación básica"),
                             ("Media", "media", "educación media"), ("Superior", "superior", "educación superior")):
            add(f"censo2024-asistencia-neta-{tid}-comuna", f"Tasa de asistencia neta, {nm} (Censo 2024) por comuna",
                f"Porcentaje de personas en el tramo de edad oficial de {nm} que asisten a ese nivel, según el Censo 2024.",
                "%", "educacion", {r["_cut"]: _num(_col(r, f"Tasa de asistencia neta Educación {key}")) for r in t},
                "Definición y tramos de edad según la nota metodológica del INE. ")
        t = _table(data["P7"], "10")
        by = {}
        for r in t:
            by.setdefault(r["_cut"], {})[str(_col(r, "Sabe leer y escribir")).split(" /")[0]] = _num(r["Población de 5 años o más"])
        add("censo2024-pct-alfabetismo-comuna", "Población de 5 años o más que sabe leer y escribir, % (Censo 2024)",
            "Porcentaje de la población de 5 años o más que declara saber leer y escribir.", "%", "educacion",
            {k: round(d["Sí"] / (d["Sí"] + d["No"]) * 100, 2) for k, d in by.items() if d.get("Sí") is not None and d.get("No") is not None},
            "Derivada: Sí / (Sí + No); se excluyen los casos no declarados. ")
    if "P1" in data and "P7" in data:
        p5 = {}
        for r in _table(data["P7"], "10"):
            if str(_col(r, "Sabe leer y escribir")).startswith("Total"):
                p5[r["_cut"]] = _num(r["Población de 5 años o más"])
        t = [r for r in _table(data["P1"], "2") if str(_col(r, "Grupos de edad")).startswith("Total")]
        add("censo2024-pct-discapacidad-comuna", "Población de 5 años o más con discapacidad, % (Censo 2024)",
            "Porcentaje de la población de 5 años o más con discapacidad (según la definición del INE para el Censo 2024).",
            "% de la población de 5 años o más", "social",
            {r["_cut"]: round(_num(_col(r, "Población de 5 años o más con discapacidad")) / p5[r["_cut"]] * 100, 2)
             for r in t if p5.get(r["_cut"]) and _num(_col(r, "Población de 5 años o más con discapacidad")) is not None},
            "Derivada: personas con discapacidad / población de 5 años o más. La definición de discapacidad es la del INE para el Censo 2024 (no comparable con ENDISC ni Censo 2017). ")
    if "D6" in data:
        t = _table(data["D6"], "6")
        add("censo2024-paridez-media-comuna", "Hijos nacidos vivos por mujer de 15-49 años (paridez media), Censo 2024",
            "Promedio de hijos nacidos vivos de las mujeres de 15 a 49 años (paridez media a lo largo de la vida) en la comuna.",
            "hijos por mujer", "demografia", {r["_cut"]: _num(_col(r, "Promedio de hijos")) for r in t},
            "No es la tasa global de fecundidad (TGF): es un promedio acumulado de hijos de mujeres de 15-49 años. ")

    for id_, title, desc, unit, topic, rows, extra in defs:
        try:
            if not rows:
                raise ValueError("sin filas")
            meta = c.make_meta(id_, title, desc, topic, "comuna", "A", unit, AUTHOR, "INE", PAGE, BASE + "…(planillas XLSX del Censo 2024)",
                               LICENSE, cite, {"comuna_code_system": "CUT-5", "notes": NOTE + extra + "Fecha de referencia: Censo 2024."})
            L.save_comunal_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
