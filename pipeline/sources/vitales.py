"""Nacimientos y defunciones por comuna de residencia: anuarios de estadísticas vitales del INE
(tabla «Nacidos vivos, defunciones generales, menores de 5 años y fetales... por comuna de residencia»).
Las comunas vienen por nombre (sin código); se asignan con lib_comunas.cut_from_name. Las filas de región (en mayúsculas)
se omiten; una provincia que se llama como su capital viene antes que la comuna, cuya fila la sobrescribe."""
import io
import re

import openpyxl

from .. import common as c
from .. import lib_comunas as L
from .. import lib_ine as ine

NAME = "vitales"
PAGE_PATH = "demografia-y-poblacion/estadisticas-vitales"
PAGE = "https://www.ine.gob.cl/estadisticas-por-tema/demografia-y-poblacion/estadisticas-vitales"
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = ("Información pública del INE (https://www.ine.gob.cl/); el INE permite su uso citando la fuente "
           "(sin licencia explícita en las planillas)")
NOTE = ("Anuarios de estadísticas vitales del INE (cifras oficiales, elaboradas con el Registro Civil y el DEIS del Minsal), "
        "por comuna de residencia de la madre (nacimientos) o del fallecido (defunciones). En comunas pequeñas las tasas "
        "varían mucho de un año a otro por el bajo número de casos. ")
NOTE_RATE = ("Tasa calculada en este sitio: casos / población estimada por el INE (base Censo 2017, dataset "
             "ine-poblacion-proyectada-comuna) × 1.000. El INE no publica aún proyecciones comunales base 2024. Se omite en comunas con menos de 1.000 habitantes. ")


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def _parse(b):
    """Devuelve {cut: {nac, def, inf}} o None. Soporta dos diseños de la tabla 1.2.2-04:
    2021+ (grupos por sexo; menores de 28 días y de 28 días a 11 meses) y 2010-2020 (una columna por hecho;
    «Menores de 1 año» en dos columnas: menor de 28 días y 28 días y más)."""
    wb = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(max_row=500, values_only=True))
        head = " ".join(_norm(x) for r in rows[:6] for x in r if x)
        if not ("comuna" in head and "residencia" in head and "nacidos vivos" in head and "fetal" in head):
            continue
        # encabezados repartidos en varias filas: se buscan etiquetas en las filas previas a «TOTAL»
        try:
            first = next(i for i, r in enumerate(rows[:15]) if _norm(next((x for x in r[:3] if x), "")).startswith("total"))
        except StopIteration:
            continue
        labels = {}  # columna -> etiqueta (de cualquier fila de encabezado)
        for r in rows[:first]:
            for j, x in enumerate(r):
                if j > 0 and _norm(x) and len(_norm(x)) < 45:
                    labels.setdefault(j, []).append(_norm(x))
        def col(*pats):
            return next((j for j in sorted(labels) if any(p in l for l in labels[j] for p in pats)), None)
        starts = sorted(labels)
        def span(j, stop_pats=None):
            stop = col(*stop_pats) if stop_pats else None
            end = stop if stop and stop > j else min([q for q in starts if q > j] or [j + 1])
            return range(j, end)
        nac, dfg = col("nacidos vivos"), col("generales")
        if nac is None or dfg is None:
            continue
        groups = {"nac": span(nac), "def": span(dfg)}
        neo, post = col("menores de 28 días", "menor de 28", "menor 28", "menores de 28"), col("28 días a 11")
        if post is not None:  # diseño 2021+: grupos por sexo (cada grupo llega hasta el inicio del siguiente)
            gs = sorted(j for j in (nac, dfg, neo, post, col("1 a 4"), col("fetal"), col("matrimonios"), col("acuerdo de uni")) if j is not None)
            gspan = lambda j: range(j, min([q for q in gs if q > j] or [j + 3]))
            groups = {"nac": gspan(nac), "def": gspan(dfg), "neo": gspan(neo), "post": gspan(post)}
        else:
            inf1 = col("menores de 1 año", "menores de un año", "menor de 1 año")
            if inf1 is None:
                continue
            groups["inf1"] = span(inf1, ("fetal",))
        # en el diseño antiguo «generales» y «nacidos vivos» ocupan una sola columna
        if "inf1" in groups:
            groups["nac"], groups["def"] = range(nac, nac + 1), range(dfg, dfg + 1)
        out = {}
        for r in rows[first:]:
            name = next((x for x in r[:3] if isinstance(x, str) and x.strip()), None)
            if not name or name.strip().isupper():  # región en mayúsculas
                continue
            # provincias: llevan el nombre de su capital y vienen antes de sus comunas; la fila comunal posterior sobrescribe
            if False:
                continue
            cut = L.cut_from_name(name)
            if not cut:
                continue
            num = lambda rg: sum(v for v in (r[j] for j in rg) if isinstance(v, (int, float)))
            inf = num(groups["inf1"]) if "inf1" in groups else num(groups.get("neo", [])) + num(groups.get("post", []))
            out[cut] = {"nac": num(groups["nac"]), "def": num(groups["def"]), "inf": inf}
        if len(out) > 300:
            return out
    return None


def run():
    pop = {}
    try:
        import json, os
        p = os.path.join(c.SERIES_DIR, "ine-poblacion-proyectada-comuna.json")
        for r in json.load(open(p, encoding="utf-8"))["data"]:
            pop[(r["comuna_code"], r["date"])] = r["value"]
    except Exception as e:
        c.record_error(NAME, f"sin población comunal para tasas: {e}")
    data, urls = {}, []
    for path, d in ine.walk(PAGE_PATH, ine.top_folders(PAGE_PATH)["CUADROS ESTADÍSTICOS"]):
        u = d["Url"]
        fname = ine.clean_url(u).rsplit("/", 1)[-1]
        if "anuario" not in fname or re.search(r"matrimonio|fetales", fname):
            continue
        year = (re.search(r"(20\d\d)", " / ".join(path)) or re.search(r"(20\d\d)", u)).group(1)
        if year in data:
            continue
        try:
            parsed = _parse(ine.download(u))
        except Exception as e:
            c.record_error(NAME, f"{year}: {e}")
            continue
        if parsed:
            data[year] = parsed
            urls.append(ine.clean_url(u))
    if not data:
        raise RuntimeError("no se pudo leer ninguna tabla comunal de los anuarios")
    years = sorted(data)
    cite = c.citation(AUTHOR, f"Anuarios de estadísticas vitales {years[0]}-{years[-1]}", "INE, " + PAGE)
    specs = [
        ("vitales-nacimientos-comuna", "Nacidos vivos por comuna de residencia de la madre",
         "Número de nacidos vivos inscritos, por comuna de residencia de la madre.", "nacimientos",
         lambda cut, y, v: v["nac"], ""),
        ("vitales-defunciones-comuna", "Defunciones por comuna de residencia",
         "Número de defunciones generales, por comuna de residencia del fallecido.", "defunciones",
         lambda cut, y, v: v["def"], ""),
        ("vitales-mortalidad-infantil-comuna", "Tasa de mortalidad infantil por comuna (por 1.000 nacidos vivos)",
         "Defunciones de menores de 1 año por cada 1.000 nacidos vivos de la comuna.", "por 1.000 nacidos vivos",
         lambda cut, y, v: round(v["inf"] / v["nac"] * 1000, 2) if v["nac"] >= 50 else None,
         "Calculada en este sitio: defunciones de menores de 1 año / nacidos vivos × 1.000. Se omite cuando la comuna tuvo menos de 50 nacidos vivos en el año (tasa poco informativa). "),
        ("vitales-natalidad-comuna", "Tasa de natalidad por comuna (por 1.000 habitantes)",
         "Nacidos vivos por cada 1.000 habitantes de la comuna.", "por 1.000 habitantes",
         lambda cut, y, v: round(v["nac"] / pop[(cut, y)] * 1000, 2) if pop.get((cut, y), 0) >= 1000 else None, NOTE_RATE),
        ("vitales-mortalidad-general-comuna", "Tasa de mortalidad general por comuna (por 1.000 habitantes)",
         "Defunciones por cada 1.000 habitantes de la comuna (tasa bruta, no ajustada por edad).", "por 1.000 habitantes",
         lambda cut, y, v: round(v["def"] / pop[(cut, y)] * 1000, 2) if pop.get((cut, y), 0) >= 1000 else None,
         NOTE_RATE + "Tasa bruta: comunas más envejecidas tienen tasas más altas sin que eso indique peor salud. "),
    ]
    for id_, title, desc, unit, f, extra in specs:
        try:
            rows = [L.comuna_row(cut, y, f(cut, y, v)) for y in years for cut, v in data[y].items()]
            meta = c.make_meta(id_, title, desc, "salud", "comuna", "A", unit, AUTHOR, "INE", PAGE, urls[-1], LICENSE, cite,
                               {"comuna_code_system": "CUT-5", "notes": NOTE + extra})
            L.save_comunal_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
