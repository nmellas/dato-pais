"""Victimización de hogares por comuna: ENUSC con estimación de áreas pequeñas (SAE), INE.
Estadística experimental. El archivo se descubre en la página del INE (widget de carpetas)."""
import io
import re

import openpyxl

from .. import common as c
from .. import lib_comunas as L
from .. import lib_ine as ine

NAME = "enusc"
PAGE = "https://www.ine.gob.cl/estadisticas-experimentales/seguridad-ciudadana"
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = ("Información pública del INE (https://www.ine.gob.cl/); el INE permite su uso citando la fuente "
           "(sin licencia explícita en las planillas)")
NOTE = ("Estadística experimental del INE: estimación de áreas pequeñas (SAE) a partir de la Encuesta Nacional Urbana de "
        "Seguridad Ciudadana (ENUSC). Cubre solo las comunas urbanas del marco de la encuesta. Cada estimación tiene "
        "intervalo de confianza y tipo de estimación (directa y sintética o solo sintética) en la planilla original; "
        "las estimaciones sintéticas dependen del modelo y deben usarse con cautela. ")


def run():
    for path, d in ine.walk(PAGE, ine.top_folders(PAGE)["CUADROS ESTADÍSTICOS"]):
        if not re.search(r"sae", d["Url"], re.I):
            continue
        year = re.search(r"(20\d\d)", d["Url"]).group(1)
        url = ine.clean_url(d["Url"])
        wb = openpyxl.load_workbook(io.BytesIO(ine.download(url)), read_only=True, data_only=True)
        rows, lo, hi = [], {}, {}
        for r in wb.worksheets[0].iter_rows(values_only=True):
            if not r or not r[0] or not str(r[0]).strip().isdigit() or not isinstance(r[2], (int, float)):
                continue
            cut = str(r[0]).strip().zfill(5)
            if cut not in L.COMUNAS:
                continue
            rows.append(L.comuna_row(cut, year, round(r[2] * 100, 2)))
        cite = c.citation(AUTHOR, f"Estimaciones comunales de victimización, ENUSC {year} (SAE)", "INE, " + PAGE)
        meta = c.make_meta("enusc-victimizacion-violenta-comuna",
                           "Hogares víctimas de delitos violentos, % (ENUSC, áreas pequeñas) por comuna",
                           "Porcentaje de hogares de la comuna en que algún miembro fue víctima de un delito violento en los últimos "
                           "12 meses, según la definición de delitos violentos de la ENUSC, estimado por el INE.",
                           "seguridad", "comuna", "A", "% de los hogares", AUTHOR, "INE", PAGE, url, LICENSE, cite,
                           {"notes": NOTE})
        L.save_comunal_dataset(meta, rows)
