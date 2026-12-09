"""ENCLA — Encuesta Laboral de la Dirección del Trabajo (empresas formales de 5 o más trabajadores).
Los indicadores con serie histórica se publican en los informes PDF; los valores viven en
pipeline/manual/encla_nacional.csv (ver su encabezado). Microdatos por ola: https://dt.gob.cl/portal/1629/w3-propertyvalue-188836.html"""
import csv
import os
from .. import common as c

NAME = "encla"
MANUAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manual", "encla_nacional.csv")
PAGE = "https://dt.gob.cl/portal/1629/w3-propertyvalue-188830.html"
REPORT = "https://www.dt.gob.cl/portal/1629/articles-127353_recurso_1.pdf"
AUTHOR = "Dirección del Trabajo"
LICENSE = "Publicación pública de la Dirección del Trabajo; sin licencia explícita: citar la fuente"
UNIVERSE = ("Universo: empresas formales de 5 o más trabajadores contratados directamente, reguladas por el Código del "
            "Trabajo; la Encla se levanta cada 2 a 5 años (1998-2023; la de 2023 en conjunto con el INE). ")
DEFS = {
    "contratos_indefinidos": ("encla-contratos-indefinidos", "Trabajadores con contrato indefinido (ENCLA)",
                              "Porcentaje de los trabajadores con contrato indefinido en las empresas encuestadas por la Encla. ",
                              "% de trabajadores", ""),
    "empresas_domingo": ("encla-empresas-trabajo-domingo", "Empresas con trabajo en día domingo (ENCLA)",
                         "Porcentaje de empresas en que se trabaja en día domingo. ", "% de empresas",
                         "Las cifras de 2019 y 2023 se refieren a noviembre de 2018 y de 2022; las de 2008-2014, al momento de la encuesta. "),
    "trabajadores_domingo": ("encla-trabajadores-domingo", "Trabajadores que laboran en día domingo (ENCLA)",
                             "Porcentaje de los trabajadores que laboran en día domingo. ", "% de trabajadores",
                             "Las cifras de 2019 y 2023 se refieren a noviembre de 2018 y de 2022; las de 2008-2014, al momento de la encuesta. "),
}


def run():
    rows = {}
    with open(MANUAL, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            rows.setdefault(r["indicador"], []).append({"date": r["year"], "value": float(r["value"])})
    for key, (id_, title, desc, unit, extra) in DEFS.items():
        try:
            meta = c.make_meta(id_, title, desc + UNIVERSE, "empleo", "pais", "A", unit, AUTHOR, "DT (Encla)", PAGE,
                               REPORT, LICENSE,
                               c.citation(AUTHOR, "Informe de Resultados Encla 2023, Décima Encuesta Laboral", REPORT),
                               {"notes": extra + "Valores transcritos del Informe de Resultados Encla 2023 (Empleadores, "
                                "cuestionario autoaplicado). Olas no equiespaciadas: 1999, 2002, 2004, 2006, 2008, 2011, 2014, 2019 y 2023."})
            c.save_dataset(meta, rows.get(key, []))
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
