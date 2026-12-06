"""CASEN / SAE: pobreza por ingresos y multidimensional comunal (estimaciones para áreas pequeñas, MDSF).
Descarga las planillas XLSX del Observatorio Social y las lee con openpyxl (pipeline/requirements.txt).
Si la descarga falla, usa un respaldo en pipeline/manual/casen_sae_comunal.csv (ver pipeline/manual/README.md)."""
import csv
import io
import os
from .. import common as c
from .. import lib_comunas as L

NAME = "casen-comunal"
BASE = "https://observatorio.ministeriodesarrollosocial.gob.cl/storage/docs/pobreza-comunal"
PAGE = "https://observatorio.ministeriodesarrollosocial.gob.cl/pobreza-comunal"
AUTHOR = "Ministerio de Desarrollo Social y Familia"
LICENSE = ("Datos públicos del Observatorio Social del MDSF (https://observatorio.ministeriodesarrollosocial.gob.cl/); "
           "sin licencia explícita: citar la fuente")
MANUAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manual", "casen_sae_comunal.csv")

# indicador -> [(año, ruta bajo BASE, palabra clave del nombre de hoja o None si hay una sola)]
FILES = {
    "ingresos": [
        (2015, "2015/PLANILLA_Estimaciones_comunales_tasa_pobreza_por_ingresos_multidimensional_2015.xlsx", "ingres"),
        (2017, "2017/PLANILLA_Estimaciones_comunales_tasa_pobreza_por_ingresos_multidimensional_2017.xlsx", "ingres"),
        (2020, "2020/Estimaciones_de_Tasa_de_Pobreza_por_Ingresos_por_Comunas_2020_revisada2022_09.xlsx", None),
        (2022, "2022/Estimaciones_Tasa_Pobreza_Ingresos_Comunas_2022.xlsx", None),
        (2024, "2024/SAE_ingresos_2024.xlsx", None),
    ],
    "multidimensional": [
        (2015, "2015/PLANILLA_Estimaciones_comunales_tasa_pobreza_por_ingresos_multidimensional_2015.xlsx", "multi"),
        (2017, "2017/PLANILLA_Estimaciones_comunales_tasa_pobreza_por_ingresos_multidimensional_2017.xlsx", "multi"),
        (2022, "2022/Estimaciones_Indice_Pobreza_Multidimensional_Comunas_2022.xlsx", None),
        (2024, "2024/SAE_multidimensional_2024.xlsx", None),
    ],
}


def _parse(data, sheet_kw):
    try:
        import openpyxl
    except ImportError as e:
        raise RuntimeError("falta openpyxl: pip install -r pipeline/requirements.txt") from e
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    if sheet_kw:
        ws = next(w for w in wb.worksheets if sheet_kw in w.title.lower())
    code_i = pct_i = None
    out = {}
    for row in ws.iter_rows(values_only=True):
        if code_i is None:
            heads = [str(h or "").lower() for h in row]
            if "código" in heads:
                code_i = heads.index("código")
                pct_i = next(i for i, h in enumerate(heads) if h.startswith("porcentaje"))
            continue
        code, pct = row[code_i], row[pct_i]
        if not isinstance(code, (int, float)) or not isinstance(pct, (int, float)):
            continue
        cut = f"{int(code):05d}"
        if cut in L.COMUNAS:
            out[cut] = round(pct * 100, 2)
    return out


def _from_manual():
    res = {"ingresos": [], "multidimensional": []}
    if not os.path.exists(MANUAL):
        return res
    with open(MANUAL, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(l for l in f if not l.startswith("#")):
            if r["indicador"] in res and r["comuna_code"] in L.COMUNAS and r["value"] != "":
                res[r["indicador"]].append(L.comuna_row(r["comuna_code"], r["year"], float(r["value"])))
    return res


def run():
    manual = None
    defs = {
        "ingresos": ("casen-pobreza-ingresos-comunal", "Tasa de pobreza por ingresos comunal (CASEN, SAE)",
                     "Porcentaje de personas en situación de pobreza por ingresos en la comuna, estimado con metodología "
                     "de estimación para áreas pequeñas (SAE) sobre la CASEN. Años CASEN: 2015, 2017, 2020, 2022 y 2024.",
                     "Estimaciones modelo-dependientes (directa, sintética o Fay-Herriot según presencia de la comuna en la "
                     "muestra); comunas pequeñas tienen intervalos de confianza amplios (no incluidos aquí). 2020 corresponde "
                     "a la versión revisada en 2022. La línea de pobreza y su actualización cambian entre años: "
                     "comparar con cautela."),
        "multidimensional": ("casen-pobreza-multidimensional-comunal", "Pobreza multidimensional comunal (CASEN, SAE)",
                             "Porcentaje de personas en situación de pobreza multidimensional en la comuna, estimado con "
                             "SAE sobre la CASEN. Años CASEN: 2015, 2017, 2022 y 2024 (2020 no tiene estimación comunal multidimensional).",
                             "La medición multidimensional cambió: 2015 y 2017 usan las 4 dimensiones de entonces y desde 2022 se "
                             "agrega Entorno y Redes (la planilla 2015 declara estimar 'considerando Entorno y Redes'); "
                             "verificar comparabilidad entre años antes de graficar tendencias."),
    }
    for ind, (id_, title, desc, notes) in defs.items():
        rows, urls = [], []
        for year, path, kw in FILES[ind]:
            url = f"{BASE}/{path}"
            try:
                vals = _parse(L.download(url), kw)
                if len(vals) < 300:
                    raise ValueError(f"solo {len(vals)} comunas reconocidas")
                rows += [L.comuna_row(k, year, v) for k, v in vals.items()]
                urls.append(url)
            except Exception as e:
                c.record_error(NAME, f"{id_} {year}: {e}")
        if not rows:  # respaldo manual
            manual = manual or _from_manual()
            rows = manual[ind]
            if rows:
                c.log(f"AVISO [{NAME}] {id_}: usando pipeline/manual/casen_sae_comunal.csv")
        if not rows:
            continue
        try:
            meta = c.make_meta(
                id_, title, desc, "social", "comuna", "A", "% de personas", AUTHOR, "MDSF", PAGE,
                urls[0] if urls else PAGE, LICENSE,
                c.citation(AUTHOR, title.replace(" (CASEN, SAE)", "") + ", estimaciones SAE de la Encuesta CASEN",
                           "Observatorio Social, " + PAGE),
                {"comuna_code_system": "CUT-5", "notes": notes})
            L.save_comunal_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
