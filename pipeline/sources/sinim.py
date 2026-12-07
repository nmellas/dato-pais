"""SINIM (SUBDERE), indicadores municipales por comuna. Usa la exportación a "planilla Excel" de
https://datos.sinim.gov.cl/datos_municipales.php, que es un GET sin autenticación que devuelve SpreadsheetML (XML).
Un indicador por consulta, todos los años (periodos 2..26 = 2001..2025) y todas las comunas."""
import xml.etree.ElementTree as ET
from .. import common as c
from .. import lib_comunas as L

NAME = "sinim"
PAGE = "https://datos.sinim.gov.cl/datos_municipales.php"
EXPORT = "https://datos.sinim.gov.cl/datos_municipales/obtener_datos_municipales.php"
AUTHOR = "Subsecretaría de Desarrollo Regional y Administrativo (SUBDERE)"
LICENSE = ("Datos públicos del SINIM (https://www.sinim.gov.cl/); el sitio declara Creative Commons Reconocimiento 2.0 Chile "
           "(http://creativecommons.org/licenses/by/2.0/cl/) en su pie de página")
NS = {"s": "urn:schemas-microsoft-com:office:spreadsheet"}
PERIODS = ",".join(str(i) for i in range(26, 1, -1))  # id de periodo = año - 1999
NOTE = ("Valores de cada año en pesos nominales (sin corrección monetaria) y declarados por los municipios; "
        "no son comparables en términos reales entre años sin deflactar. ")

# id, titulo, área, subárea, variable, topic, unidad, descripción
VARS = [
    ("sinim-ingresos-municipales", "Ingresos municipales totales", 1, 21, 1110, "fiscal", "miles de pesos nominales",
     "Ingresos municipales (ingreso total percibido, indicador IADM01 del SINIM) de la municipalidad de la comuna."),
    ("sinim-ingresos-municipales-per-capita", "Ingresos municipales per cápita (disponibilidad presupuestaria por habitante)",
     1, 21, 1092, "fiscal", "miles de pesos nominales por habitante",
     "Disponibilidad presupuestaria municipal por habitante (IADM10 del SINIM): ingresos municipales por habitante."),
    ("sinim-ingresos-propios-permanentes-per-capita", "Ingresos propios permanentes per cápita (IPPP)", 1, 21, 1262,
     "fiscal", "miles de pesos nominales por habitante",
     "Ingresos propios permanentes por habitante (IADM74 del SINIM): patentes, permisos de circulación, impuesto territorial, etc., sin Fondo Común Municipal ni transferencias."),
    ("sinim-dependencia-fcm", "Dependencia del Fondo Común Municipal sobre los ingresos propios", 1, 191, 1272,
     "fiscal", "%",
     "Dependencia del Fondo Común Municipal sobre los ingresos propios (IADM75 del SINIM). Mide cuánto de los ingresos propios de la municipalidad proviene del FCM."),
    ("sinim-participacion-fcm-ingreso-total", "Participación del Fondo Común Municipal en el ingreso total", 1, 191, 1087,
     "fiscal", "%", "Participación del Fondo Común Municipal en el ingreso total municipal (IADM03 del SINIM)."),
    ("sinim-participacion-ipp-ingreso-total", "Participación de los ingresos propios permanentes en el ingreso total", 1, 191, 1086,
     "fiscal", "%", "Participación de los Ingresos Propios Permanentes en el ingreso total municipal (IADM02 del SINIM)."),
    ("sinim-gastos-municipales", "Gasto municipal total", 1, 22, 1093, "fiscal", "miles de pesos nominales",
     "Gasto total devengado de la municipalidad de la comuna (IADM11 del SINIM)."),
    ("sinim-participacion-inversion-gasto-total", "Participación de la inversión en el gasto municipal total", 1, 170, 1095,
     "fiscal", "%", "Participación de la inversión en el gasto total municipal (IADM14 del SINIM)."),
    ("sinim-aporte-municipal-educacion", "Aporte municipal a educación respecto del ingreso municipal", 3, 35, 1260,
     "educacion", "%", "Aporte municipal al sector educación respecto del ingreso total percibido de la municipalidad (IEDU022 del SINIM)."),
    ("sinim-gasto-educacion-municipal", "Gasto municipal en educación", 3, 36, 936, "educacion",
     "miles de pesos nominales", "Gasto total devengado del área de educación municipal (IEDU025 del SINIM)."),
    ("sinim-gasto-salud-municipal", "Gasto municipal en salud", 2, 28, 1128, "salud",
     "miles de pesos nominales", "Gasto total devengado del área de salud municipal (ISAL018 del SINIM)."),
]


def _num(x):
    if x is None:
        return None
    try:
        return float(x.replace(",", ".")) if "," in x and "." not in x else float(x)
    except ValueError:
        return None


def parse_export(text):
    """Devuelve [(cut, año, valor)] desde el SpreadsheetML del SINIM."""
    root = ET.fromstring(text.lstrip())
    rows = []
    for r in root.findall(".//s:Row", NS):
        cells = []
        for cell in r.findall("s:Cell", NS):
            d = cell.find("s:Data", NS)
            cells.append(d.text if d is not None else None)
        rows.append(cells)
    hi = next(i for i, r in enumerate(rows) if r and r[0] == "CODIGO")
    years = rows[hi][2:]
    out, unmatched = [], set()
    for r in rows[hi + 1:]:
        if not r or not r[0]:
            continue
        cut = r[0] if r[0] in L.COMUNAS else L.cut_from_name(r[1] or "")
        if not cut:
            unmatched.add(r[1])
            continue
        for y, v in zip(years, r[2:]):
            val = _num(v)
            if val is not None and y:
                out.append((cut, y.strip(), val))
    return out, unmatched


def run():
    cite_t = "Sistema Nacional de Información Municipal (SINIM), Datos Municipales"
    for id_, title, area, sub, var, topic, unit, desc in VARS:
        try:
            url = (f"{EXPORT}?area[]={area}&subarea[]={sub}&variables[]={var}&periodos[]={PERIODS}"
                   f"&regiones[]=T&municipios[]=T&corrmon=false")
            text = c.http_get(url, headers={"Referer": PAGE}, timeout=180)
            vals, unmatched = parse_export(text)
            if unmatched:
                c.log(f"AVISO [{NAME}] {id_}: municipios sin CUT {sorted(unmatched)}")
            meta = c.make_meta(
                id_, title, desc, topic, "comuna", "A", unit, AUTHOR, "SINIM", PAGE, url, LICENSE,
                c.citation("SUBDERE", f"{title}. {cite_t}", "datos.sinim.gov.cl"),
                {"comuna_code_system": "CUT-5", "notes": NOTE + "Cobertura: 345 municipios (Antártica no aparece en el SINIM); algunas comunas no informan salud municipal."})
            L.save_comunal_dataset(meta, [L.comuna_row(k, y, v) for k, y, v in vals])
            if var == 1093:
                _per_capita(vals, cite_t)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")


def _per_capita(gastos, cite_t):
    """Gasto municipal por habitante: gasto total (M$) / población proyectada del INE, en pesos."""
    import json, os
    pp = os.path.join(c.SERIES_DIR, "ine-poblacion-proyectada-comuna.json")
    if not os.path.exists(pp):
        return
    pop = {(r["comuna_code"], r["date"]): r["value"] for r in json.load(open(pp, encoding="utf-8"))["data"]}
    rows = [L.comuna_row(k, y, round(v * 1000 / pop[(k, y)])) for k, y, v in gastos if pop.get((k, y), 0) >= 500]
    title = "Gasto municipal por habitante"
    meta = c.make_meta(
        "sinim-gasto-municipal-per-capita", title,
        "Gasto total devengado de la municipalidad (IADM11 del SINIM) dividido por la población proyectada de la comuna.",
        "fiscal", "comuna", "A", "pesos nominales por habitante", AUTHOR, "SINIM", PAGE, PAGE, LICENSE,
        c.citation("SUBDERE", f"Gasto municipal total. {cite_t}", "datos.sinim.gov.cl"),
        {"comuna_code_system": "CUT-5", "notes": NOTE + "Calculado en este sitio con la población proyectada del INE "
         "(ine-poblacion-proyectada-comuna); se omiten comunas con menos de 500 habitantes."})
    L.save_comunal_dataset(meta, rows)
