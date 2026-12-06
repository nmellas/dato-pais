"""Banco Central de Chile: cuadros públicos de la BDE sin credenciales (PIB regional, cuentas nacionales regionales).
Se leen desde las páginas de cuadros de si3.bcentral.cl (grilla HTML). Complementa a sources/bcch.py (API con credenciales)
y a la serie de PIB regional de la OCDE."""
import re

from .. import common as c
from .. import lib_bde as bde
from .. import lib_xl as xl

NAME = "bcch-files"
SRC = "Banco Central de Chile"
LICENSE = "Información pública del Banco Central de Chile (https://www.bcentral.cl); citar la fuente"
SRC_URL = "https://si3.bcentral.cl/siete"

REGION_KEYS = [("arica", "15"), ("tarapac", "01"), ("antofag", "02"), ("atacama", "03"), ("coquimbo", "04"),
               ("valpara", "05"), ("metropolitana", "13"), ("libertador", "06"), ("higgins", "06"),
               ("maule", "07"), ("uble", "16"), ("biob", "08"), ("araucan", "09"), ("ríos", "14"),
               ("rios", "14"), ("lagos", "10"), ("ays", "11"), ("magallanes", "12")]
ROMAN_Q = {"I": 1, "II": 2, "III": 3, "IV": 4}

NOTE_BASE = ("Cuentas Nacionales Regionales del Banco Central, referencia 2018. Las cifras del año más reciente son "
             "preliminares y el Banco Central las revisa cada año; los cambios de año de referencia alteran todos los niveles históricos. "
             "La suma de regiones más la producción extrarregional (no asignable a una región) da el PIB nacional: las regiones solas "
             "no suman el total. El valor de la página de la BDE se muestra redondeado a miles de millones de pesos (o a dólares enteros). ")

DEFS = [
    # id, ruta, cuadro, frecuencia, título, descripción, unidad, notas
    ("bcch-pib-regional-real-anual", "CAP_CCNN/MN_CCNN76", "CCNN2018_PIB_REGIONAL", "A",
     "PIB regional real, encadenado (BCCh, anual)", "Producto interno bruto de cada región a precios encadenados, referencia 2018.",
     "miles de millones de pesos encadenados (ref. 2018)",
     NOTE_BASE + "Volumen encadenado: las regiones no suman exactamente el total por el método de encadenamiento."),
    ("bcch-pib-regional-nominal-anual", "CAP_CCNN/MN_CCNN76", "CCNN2018_PIB_REGIONAL_N", "A",
     "PIB regional nominal (BCCh, anual)", "Producto interno bruto de cada región a precios corrientes.",
     "miles de millones de pesos corrientes", NOTE_BASE + "A precios corrientes; no comparable en el tiempo en términos reales."),
    ("bcch-pib-regional-real-trimestral", "CAP_ESTADIST_REGIONAL/MN_REGIONAL1", "CCNN2018_PIB_REGIONAL_T", "Q",
     "PIB regional real, encadenado (BCCh, trimestral)", "Producto interno bruto trimestral de cada región a precios encadenados, referencia 2018.",
     "miles de millones de pesos encadenados (ref. 2018)",
     NOTE_BASE + "Serie trimestral sin ajuste estacional; el último trimestre es preliminar."),
    ("bcch-pib-regional-per-capita-usd", "CAP_ESTADIST_REGIONAL/MN_REGIONAL1", "CCNN2018_PIB_REGIONAL_PERCAPITA", "A",
     "PIB regional per cápita (BCCh, US$ corrientes)", "PIB regional por habitante en dólares corrientes.",
     "US$ corrientes por habitante",
     NOTE_BASE + "Expresado en dólares corrientes: sensible al tipo de cambio utilizado por el Banco Central para la conversión. "
                 "Los habitantes provienen de proyecciones de población del INE, que se revisan con los censos."),
]


def region_code(label):
    s = str(label).lower()
    for k, code in REGION_KEYS:
        if k in s:
            return code
    return None


def _date(label, freq):
    s = label.strip()
    if freq == "A":
        return s if re.fullmatch(r"\d{4}", s) else None
    m = re.fullmatch(r"(I{1,3}|IV)\.(\d{4})", s)
    return f"{m.group(2)}-Q{ROMAN_Q[m.group(1)]}" if m else None


def run():
    for id_, path, cuadro, freq, title, desc, unit, notes in DEFS:
        try:
            url = bde.cuadro_url(path, cuadro)
            rows, page_unit = bde.fetch_grid(url)
            head = rows[0]
            cols = [(j, _date(x, freq)) for j, x in enumerate(head)]
            cols = [(j, d) for j, d in cols if d]
            obs = []
            for r in rows[1:]:
                if len(r) < 3:
                    continue
                cut = region_code(r[1])
                if not cut:
                    continue
                for j, d in cols:
                    v = xl.num(r[j]) if j < len(r) else None
                    if v is not None:
                        obs.append({"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]})
            meta = c.make_meta(
                id_, title, desc, "regional", "region", freq, unit, SRC, "BCCh", SRC_URL, url, LICENSE,
                c.citation("Banco Central de Chile", f"Cuentas Nacionales Regionales, {title}", "Base de Datos Estadísticos (BDE), si3.bcentral.cl"),
                {"notes": notes, "region_code_system": "CUT-2"})
            c.save_dataset(meta, obs)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
