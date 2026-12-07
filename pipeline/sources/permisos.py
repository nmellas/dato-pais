"""Permisos de edificación del INE: viviendas autorizadas por comuna (obras nuevas y ampliaciones).

Se agregan las bases anuales («Base edificación AAAA», planilla Base_Lineal) por comuna. Las bases anteriores
a 2016 vienen en Access (.mdb) y no se usan. Para no descargar ~20 MB por año cada día, los años ya
procesados se toman del JSON publicado y solo se descargan los años nuevos."""
import io
import json
import os
import re
import zipfile

from .. import common as c
from .. import lib_comunas as L
from .. import lib_ine as ine
from .. import lib_xl as xl

NAME = "permisos"
PAGE_PATH = "industria-energia-y-construccion/permisos-de-edificacion"
PAGE = "https://www.ine.gob.cl/estadisticas-por-tema/" + PAGE_PATH
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = "Datos abiertos del INE (https://www.ine.gob.cl/terminos-de-uso-y-licencia-de-datos-abiertos), citar la fuente"
ID_N = "ine-viviendas-autorizadas-comuna"
ID_R = "ine-viviendas-autorizadas-por-mil-comuna"
NOTE = ("Viviendas autorizadas en permisos de edificación de obras nuevas y ampliaciones (destinos habitacionales: casas "
        "y edificios de departamentos), sector público y privado, según el año de emisión del permiso. Se excluyen las "
        "regularizaciones, igual que en las cifras oficiales del INE. Agregado por comuna en este sitio a partir de la base "
        "de datos anual del INE; el total nacional coincide con el publicado (86.013 viviendas en 2024). Un permiso no "
        "garantiza que la obra se construya, y los proyectos grandes hacen que una comuna salte de un año a otro. "
        "Años disponibles: 2016 y desde 2019; las bases de 2017, 2018 y anteriores a 2016 solo están en formato Access "
        "y no se incluyen. ")


def _year_files():
    out = {}
    for path, f in ine.find_files(PAGE_PATH, ".*", r"Base Edificaci", None):
        m = re.search(r"(\d{4})$", (f.get("Titulo") or "").strip())
        if m:
            out[m.group(1)] = ine.clean_url(f["Url"])
    return out


def _aggregate(url):
    z = zipfile.ZipFile(io.BytesIO(ine.download(url)))
    name = next((n for n in z.namelist() if n.lower().endswith((".xlsx", ".xls"))), None)
    if not name:
        return None  # formato Access: se omite
    b = z.read(name)
    sheet = next(s for s in xl.sheet_names(b) if s.lower().startswith("edific"))
    rows = xl.read_sheet(b, sheet)
    i = {str(k).strip(): j for j, k in enumerate(rows[0]) if k}
    out = {}
    for r in rows[1:]:
        try:
            dest, perm = int(r[i["cod_destino"]]), int(r[i["cod_permiso"]])
        except (TypeError, ValueError):
            continue
        if not (100 <= dest < 200) or perm not in (1, 2):
            continue
        cut = str(int(r[i["Cod_comuna"]])).zfill(5)
        out[cut] = out.get(cut, 0) + int(xl.num(r[i["cantidad_unidad"]]) or 0)
    return out


def run():
    files = _year_files()
    if not files:
        raise RuntimeError("no se encontraron bases de edificación")
    data = {}
    p = os.path.join(c.SERIES_DIR, ID_N + ".json")
    if os.path.exists(p):
        for r in json.load(open(p, encoding="utf-8"))["data"]:
            data.setdefault(r["date"], {})[r["comuna_code"]] = r["value"]
    for y in sorted(files):
        # solo años nuevos: los ya publicados y los que vienen en Access (2017-2018) no se vuelven a descargar
        if y in data or int(y) < 2016 or (data and int(y) < int(max(data))):
            continue
        try:
            agg = _aggregate(files[y])
            if agg:
                data[y] = agg
                c.log(f"[permisos] {y}: {sum(agg.values())} viviendas en {len(agg)} comunas")
        except Exception as e:
            c.record_error(NAME, f"base {y}: {e}")
    if not data:
        raise RuntimeError("sin años procesados")
    years = sorted(data)
    pop = {}
    pp = os.path.join(c.SERIES_DIR, "ine-poblacion-proyectada-comuna.json")
    if os.path.exists(pp):
        for r in json.load(open(pp, encoding="utf-8"))["data"]:
            pop[(r["comuna_code"], r["date"])] = r["value"]
    cite = c.citation(AUTHOR, f"Permisos de edificación, bases de datos anuales {years[0]}-{years[-1]}", "INE, " + PAGE)
    extra = {"comuna_code_system": "CUT-5"}
    rows = [L.comuna_row(cut, y, v) for y in years for cut, v in data[y].items() if cut in L.COMUNAS]
    meta = c.make_meta(ID_N, "Viviendas autorizadas por comuna (permisos de edificación)",
                       "Número de viviendas autorizadas en permisos de edificación de obras nuevas y ampliaciones, por comuna y año.",
                       "vivienda", "comuna", "A", "viviendas", AUTHOR, "INE", PAGE, files[years[-1]], LICENSE, cite,
                       dict(extra, notes=NOTE))
    L.save_comunal_dataset(meta, rows)
    rows = [L.comuna_row(cut, y, round(v / pop[(cut, y)] * 1000, 2))
            for y in years for cut, v in data[y].items() if pop.get((cut, y), 0) >= 1000]
    meta = c.make_meta(ID_R, "Viviendas autorizadas por cada 1.000 habitantes, por comuna",
                       "Viviendas autorizadas en permisos de edificación (obras nuevas y ampliaciones) por cada 1.000 habitantes de la comuna.",
                       "vivienda", "comuna", "A", "viviendas por 1.000 habitantes", AUTHOR, "INE", PAGE, files[years[-1]], LICENSE, cite,
                       dict(extra, notes=NOTE + "Tasa calculada en este sitio con la población proyectada del INE "
                            "(ine-poblacion-proyectada-comuna); se omite en comunas con menos de 1.000 habitantes. "))
    L.save_comunal_dataset(meta, rows)
