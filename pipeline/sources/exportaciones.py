"""Exportaciones por región (Banco Central de Chile, Cuentas Nacionales Regionales, cuadros públicos de la BDE sin credenciales).
Se leen con lib_bde (grilla HTML). Banco Central no publica aquí las exportaciones regionales en US$: están en pesos."""
from .. import common as c
from .. import lib_bde as bde
from .. import lib_xl as xl
from .bcch_files import region_code, _date

NAME = "exportaciones"
SRC = "Banco Central de Chile"
SRC_URL = "https://si3.bcentral.cl/siete"
PATH = "CAP_ESTADIST_REGIONAL/MN_REGIONAL1"
LICENSE = "Información pública del Banco Central de Chile (https://www.bcentral.cl); citar la fuente"
NOTE = ("Cuentas Nacionales Regionales del Banco Central, referencia 2018: exportaciones de bienes y servicios por región de origen "
        "de la producción. Está en pesos, no en US$ (el cuadro público de la BDE no entrega dólares por región). "
        "La página de la BDE muestra los valores redondeados a miles de millones de pesos, por lo que las regiones pequeñas (p. ej. Arica, Aysén) "
        "pierden precisión. Parte de las exportaciones no se asigna a ninguna región («extrarregional») y no está en el dataset, "
        "así que las regiones no suman el total nacional. El último año es preliminar y el Banco Central revisa las cifras cada año. ")
# id, cuadro, frecuencia, título, descripción, unidad, notas extra
DEFS = [
    ("bcch-exportaciones-regional-nominal-anual", "CCNN_REG_XSE_A_01", "A", "Exportaciones de bienes y servicios por región (BCCh, precios corrientes)",
     "Exportaciones de bienes y servicios de cada región a precios corrientes, anual.", "miles de millones de pesos corrientes",
     "A precios corrientes: no comparable en el tiempo en términos reales. "),
    ("bcch-exportaciones-regional-real-anual", "CCNN_REG_XSE_A_18", "A", "Exportaciones de bienes y servicios por región (BCCh, volumen encadenado)",
     "Exportaciones de bienes y servicios de cada región en volumen a precios encadenados, referencia 2018, anual.",
     "miles de millones de pesos encadenados (ref. 2018)", "Volumen encadenado: las regiones no suman exactamente el total. "),
    ("bcch-exportaciones-bienes-regional-real-trimestral", "CCNN_REG_XBI_T_01", "Q", "Exportaciones de bienes por región (BCCh, volumen encadenado, trimestral)",
     "Exportaciones de bienes de cada región en volumen a precios encadenados, referencia 2018, trimestral.",
     "miles de millones de pesos encadenados (ref. 2018)",
     "Solo bienes; serie trimestral sin ajuste estacional, el último trimestre es preliminar. "),
]


def _obs(rows, freq):
    head = rows[0]
    cols = [(j, d) for j, d in ((j, _date(x, freq)) for j, x in enumerate(head)) if d]
    out, total = [], {}
    for r in rows[1:]:
        if len(r) < 3:
            continue
        label = str(r[1]).strip().lower()
        cut = region_code(r[1])
        for j, d in cols:
            v = xl.num(r[j]) if j < len(r) else None
            if v is None:
                continue
            if cut:
                out.append({"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]})
            elif label.startswith("exportaci") and "bienes" in label:
                total[d] = v
    return out, total


def run():
    nominal_total = None
    nominal_obs = None
    for id_, cuadro, freq, title, desc, unit, extra in DEFS:
        try:
            url = bde.cuadro_url(PATH, cuadro)
            rows, _ = bde.fetch_grid(url)
            obs, total = _obs(rows, freq)
            if len({o["region_code"] for o in obs}) != 16:
                raise RuntimeError("no se encontraron las 16 regiones")
            meta = c.make_meta(id_, title, desc, "externo", "region", freq, unit, SRC, "BCCh", SRC_URL, url, LICENSE,
                               c.citation("Banco Central de Chile", f"Cuentas Nacionales Regionales, {title}",
                                          "Base de Datos Estadísticos (BDE), si3.bcentral.cl"),
                               {"notes": NOTE + extra, "region_code_system": "CUT-2"})
            c.save_dataset(meta, obs)
            if id_.endswith("nominal-anual"):
                nominal_obs, nominal_total = obs, total
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
    if nominal_obs and nominal_total:
        try:
            part = [{"date": o["date"], "value": round(o["value"] / nominal_total[o["date"]] * 100, 2),
                     "region_code": o["region_code"], "region": o["region"]}
                    for o in nominal_obs if nominal_total.get(o["date"])]
            url = bde.cuadro_url(PATH, "CCNN_REG_XSE_A_01")
            meta = c.make_meta("bcch-exportaciones-regional-participacion", "Participación de cada región en las exportaciones nacionales (BCCh)",
                               "Exportaciones de bienes y servicios de la región como % del total nacional, a precios corrientes, anual.",
                               "externo", "region", "A", "% del total nacional", SRC, "BCCh", SRC_URL, url, LICENSE,
                               c.citation("Banco Central de Chile", "Cuentas Nacionales Regionales, exportaciones por región (participación)",
                                          "Base de Datos Estadísticos (BDE), si3.bcentral.cl"),
                               {"notes": NOTE + "Derivada: exportación regional / total nacional de bienes y servicios (incluye la parte extrarregional en el total), "
                                "por lo que las 16 regiones suman menos de 100 %. ", "region_code_system": "CUT-2"})
            c.save_dataset(meta, part)
        except Exception as e:
            c.record_error(NAME, f"participacion: {e}")
