"""ICVU: Índice de Calidad de Vida Urbana (Cámara Chilena de la Construcción + Instituto de Estudios Urbanos y
Territoriales UC). Solo se publica en informes PDF, así que los valores viven en pipeline/manual/icvu_comunal.csv,
extraídos con pipeline/manual/icvu_extract.py (ver su docstring para agregar un año nuevo)."""
import csv
import os
from .. import common as c
from .. import lib_comunas as L

NAME = "icvu"
MANUAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manual", "icvu_comunal.csv")
PAGE = "https://estudiosurbanos.uc.cl/"
AUTHOR = "Instituto de Estudios Urbanos y Territoriales UC y Cámara Chilena de la Construcción"
LICENSE = "Informes públicos del Instituto de Estudios Urbanos y Territoriales UC; sin licencia explícita: citar la fuente"
SOURCES = {
    2018: "https://estudiosurbanos.uc.cl/wp-content/uploads/2020/01/Arturo-Orellana_ICVU_2018-1.pdf",
    2019: "https://estudiosurbanos.uc.cl/wp-content/uploads/2021/06/ICVU-2019-Resumen-Ejecutivo.pdf",
    2021: "https://estudiosurbanos.uc.cl/wp-content/uploads/2022/06/Informe-Ejecutivo-ICVU-2021-1.pdf",
    2022: "https://estudiosurbanos.uc.cl/wp-content/uploads/2023/05/Informe-Ejecutivo-ICVU-2022-1.pdf",
    2023: "https://estudiosurbanos.uc.cl/wp-content/uploads/2025/06/261024_ICVU.pdf",
    2024: "https://estudiosurbanos.uc.cl/wp-content/uploads/2025/06/Informe-ICVU-2024-1.pdf",
    2025: "https://estudiosurbanos.uc.cl/wp-content/uploads/2026/07/DOCUMENTO-ICVU-2025-1.pdf",
}
DIM = ("condiciones laborales, ambiente de negocios, condiciones socioculturales, conectividad y movilidad, "
       "salud y medio ambiente, y vivienda y entorno")


def run():
    rows = {"puntaje": [], "nivel": []}
    with open(MANUAL, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if r["comuna_code"] in L.COMUNAS:
                rows[r["indicador"]].append(L.comuna_row(r["comuna_code"], r["year"], float(r["value"])))
    informes = " ".join(f"{y}: {u}" for y, u in SOURCES.items())
    defs = [
        ("puntaje", "icvu-puntaje-comunal", "Índice de Calidad de Vida Urbana, puntaje (ICVU)",
         "Puntaje de 0 a 100 del Índice de Calidad de Vida Urbana para las ~99 comunas de ciudades de más de 50 mil "
         f"habitantes. Combina seis dimensiones: {DIM}. Más alto es mejor. Años con puntaje publicado: 2018, 2019 y 2021.",
         "Puntaje 0-100",
         "Las variables y sus pesos cambian entre ediciones: el puntaje sirve para ordenar comunas dentro de un año más "
         "que para medir cambios entre años. 2018 cubre 93 comunas. Desde 2022 los informes publican solo el nivel "
         "(ver icvu-nivel-comunal). Valores transcritos de los informes PDF: " + informes),
        ("nivel", "icvu-nivel-comunal", "Índice de Calidad de Vida Urbana, nivel (ICVU)",
         "Nivel de calidad de vida urbana de cada comuna según el ICVU: 1 = Bajo, 2 = Medio bajo, 3 = Medio alto, "
         f"4 = Alto. Cubre las ~99 comunas de ciudades de más de 50 mil habitantes y resume seis dimensiones: {DIM}.",
         "Nivel (1 = Bajo, 4 = Alto)",
         "Desde 2022 el ICVU se publica en cuatro niveles en lugar de puntaje. 2021 corresponde al nivel recalculado en "
         "el informe 2022 y 2015 al que informa el ICVU 2025 para comparar una década. Los cortes entre niveles se "
         "definen en cada edición. Valores transcritos de los informes PDF: " + informes),
    ]
    for key, id_, title, desc, unit, notes in defs:
        if not rows[key]:
            c.record_error(NAME, f"{id_}: sin filas en {MANUAL}")
            continue
        try:
            meta = c.make_meta(
                id_, title, desc, "vivienda", "comuna", "A", unit, AUTHOR, "ICVU UC-CChC", PAGE,
                SOURCES[max(SOURCES)], LICENSE,
                c.citation("Orellana, A. (ed.), " + AUTHOR, "Índice de Calidad de Vida Urbana (ICVU), varias ediciones",
                           PAGE),
                {"comuna_code_system": "CUT-5", "notes": notes})
            L.save_comunal_dataset(meta, rows[key])
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
