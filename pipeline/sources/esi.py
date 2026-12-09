"""INE — Encuesta Suplementaria de Ingresos (ESI): ingresos laborales de las personas ocupadas, nacional y regional.

Se calcula desde los microdatos oficiales (CSV «Personas» de cada año, ine.gob.cl), igual que el INE:
ocupados (ocup_ref = 1), ingreso de la ocupación principal (ing_t_p), ponderado por fact_cal_esi.
Media ponderada y mediana ponderada (primer valor cuyo peso acumulado alcanza la mitad del total).
Verificado contra cifras oficiales: 2025 media $962.945 y mediana $680.000; 2023 media $826.535.

Cada base pesa ~85-120 MB, así que los agregados se guardan en pipeline/manual/esi_agregados.csv y solo se
descargan los años que faltan. Para recalcular un año, borrar sus filas de ese archivo."""
import csv
import io
import os
import re
from .. import common as c
from .. import lib_ine as I
from .. import lib_comunas as L

NAME = "esi"
PAGE_PATH = "mercado-laboral/encuesta-suplementaria-de-ingresos"
PAGE = "https://www.ine.gob.cl/estadisticas-por-tema/mercado-laboral/encuesta-suplementaria-de-ingresos"
DB_FOLDER = "BASES DE DATOS"
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manual", "esi_agregados.csv")
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = "Términos de uso y licencia de datos abiertos del INE (https://www.ine.gob.cl): citar la fuente"
SEX = {"1": "hombres", "2": "mujeres"}


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except ValueError:
        return None


def _wstats(v):
    """(media, mediana) ponderadas de [(valor, peso)]."""
    v = sorted(v)
    W = sum(w for _, w in v)
    mean = sum(a * w for a, w in v) / W
    acc = 0.0
    for a, w in v:
        acc += w
        if acc >= W / 2:
            return mean, a


def aggregate(data):
    """Agregados de un CSV de personas: {(geo, sexo, estadístico): valor}; geo = '00' (país) o código de región."""
    text = data.decode("utf-8-sig", errors="replace")
    groups = {}
    for d in csv.DictReader(io.StringIO(text)):
        if d.get("ocup_ref") != "1":
            continue
        y, w = _num(d.get("ing_t_p")), _num(d.get("fact_cal_esi"))
        if y is None or not w:
            continue
        reg = f"{int(d['region']):02d}"
        sx = SEX.get(d.get("sexo", ""), "")
        for g in (("00", "total"), (reg, "total"), ("00", sx), (reg, sx)):
            if g[1]:
                groups.setdefault(g, []).append((y, w))
    out = {}
    for (geo, sx), v in groups.items():
        mean, med = _wstats(v)
        out[(geo, sx, "media")], out[(geo, sx, "mediana")] = round(mean), round(med)
    return out


def _urls():
    """{año: url del CSV de personas} (en 2010-2012, la versión «sin becas»)."""
    folders = I.top_folders(PAGE_PATH)
    out = {}
    for path, d in I.walk(PAGE_PATH, folders[DB_FOLDER]):
        t = d.get("Titulo") or ""
        if not path or path[0].upper() != "CSV" or "ersonas" not in t or "con beca" in t.lower():
            continue
        m = re.search(r"(20\d\d)", t)
        if m:
            out[int(m.group(1))] = d["Url"].replace("http://", "https://", 1)
    return out


def _load_cache():
    rows = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(l for l in f if not l.startswith("#")):
                rows[(int(r["year"]), r["geo"], r["sexo"], r["estadistico"])] = float(r["value"])
    return rows


def _save_cache(rows):
    with open(CACHE, "w", encoding="utf-8", newline="") as f:
        f.write("# Agregados de la ESI calculados desde microdatos por pipeline/sources/esi.py (pesos chilenos corrientes).\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "geo", "sexo", "estadistico", "value"])
        for k in sorted(rows):
            w.writerow([*k, int(rows[k])])


def run():
    cache = _load_cache()
    have = {k[0] for k in cache}
    try:
        urls = _urls()
    except Exception as e:
        urls = {}
        c.record_error(NAME, f"no se pudo listar las bases ESI: {e}")
    for year in sorted(set(urls) - have):
        try:
            agg = aggregate(L.download(urls[year], timeout=600))
            if ("00", "total", "media") not in agg or len([k for k in agg if k[0] != "00"]) < 15 * 6:
                raise ValueError("base sin regiones o sin ocupados")
            cache.update({(year, *k): v for k, v in agg.items()})
            c.log(f"[{NAME}] ESI {year}: media {agg[('00', 'total', 'media')]}, mediana {agg[('00', 'total', 'mediana')]}")
        except Exception as e:
            c.record_error(NAME, f"ESI {year}: {e}")
    if not cache:
        return
    _save_cache(cache)

    def rows(geo_nat, sexo, stat):
        out = []
        for (y, g, sx, st), v in cache.items():
            if sx == sexo and st == stat and ((g == "00") == geo_nat):
                r = {"date": str(y), "value": v}
                if not geo_nat:
                    r.update(region_code=g, region=c.REGIONS.get(g, g))
                out.append(r)
        return out

    def gap(geo_nat):
        out = []
        for (y, g, sx, st), v in cache.items():
            if sx == "hombres" and st == "media" and ((g == "00") == geo_nat):
                m = cache.get((y, g, "mujeres", "media"))
                if m and v:
                    r = {"date": str(y), "value": round((v - m) / v * 100, 2)}
                    if not geo_nat:
                        r.update(region_code=g, region=c.REGIONS.get(g, g))
                    out.append(r)
        return out

    base_desc = ("Ingreso mensual de la ocupación principal de las personas ocupadas, en pesos corrientes, según la "
                 "Encuesta Suplementaria de Ingresos (módulo de la ENE, trimestre octubre-diciembre). ")
    notes = ("Calculado por Dato País desde los microdatos oficiales (ing_t_p, ocupados, factor fact_cal_esi), con el "
             "mismo resultado que las cifras publicadas por el INE (media 2023 y 2025 idénticas; la mediana puede diferir en "
             "pocos pesos por el método de cálculo, p. ej. 2024: $611.000 aquí y $611.162 en el comunicado del INE). Las bases vigentes usan factores de "
             "expansión recalibrados con las proyecciones de población del Censo 2017, por lo que algunos años pueden "
             "diferir levemente de los comunicados originales. Ingreso líquido: descontadas cotizaciones e impuestos. "
             "Pesos corrientes (no ajustados por inflación). En 2010-2012 se usa la base «sin becas».")
    defs = [
        ("esi-ingreso-medio-nacional", "Ingreso medio mensual de los ocupados (ESI)", "pais", rows(True, "total", "media"),
         base_desc + "Promedio, total país.", "Pesos corrientes"),
        ("esi-ingreso-mediano-nacional", "Ingreso mediano mensual de los ocupados (ESI)", "pais", rows(True, "total", "mediana"),
         base_desc + "Mediana: la mitad de los ocupados gana menos que este monto. Total país.", "Pesos corrientes"),
        ("esi-ingreso-medio-regional", "Ingreso medio mensual de los ocupados por región (ESI)", "region",
         rows(False, "total", "media"), base_desc + "Promedio por región de residencia.", "Pesos corrientes"),
        ("esi-ingreso-mediano-regional", "Ingreso mediano mensual de los ocupados por región (ESI)", "region",
         rows(False, "total", "mediana"), base_desc + "Mediana por región de residencia.", "Pesos corrientes"),
        ("esi-ingreso-medio-mujeres", "Ingreso medio mensual de las mujeres ocupadas (ESI)", "pais",
         rows(True, "mujeres", "media"), base_desc + "Promedio de las mujeres ocupadas, total país.", "Pesos corrientes"),
        ("esi-ingreso-medio-hombres", "Ingreso medio mensual de los hombres ocupados (ESI)", "pais",
         rows(True, "hombres", "media"), base_desc + "Promedio de los hombres ocupados, total país.", "Pesos corrientes"),
        ("esi-brecha-genero-nacional", "Brecha de género en el ingreso medio de los ocupados (ESI)", "pais", gap(True),
         "Diferencia porcentual entre el ingreso medio de hombres y mujeres ocupados, respecto del de los hombres: "
         "(hombres - mujeres) / hombres × 100. Total país.", "% del ingreso medio de los hombres"),
        ("esi-brecha-genero-regional", "Brecha de género en el ingreso medio de los ocupados por región (ESI)", "region",
         gap(False), "Diferencia porcentual entre el ingreso medio de hombres y mujeres ocupados, respecto del de los "
         "hombres, por región de residencia.", "% del ingreso medio de los hombres"),
    ]
    for id_, title, geo, rs, desc, unit in defs:
        try:
            ex = {"notes": notes}
            if geo == "region":
                ex["region_code_system"] = "CUT-2"
            meta = c.make_meta(id_, title, desc, "empleo", geo, "A", unit, AUTHOR, "INE", PAGE, PAGE, LICENSE,
                               c.citation(AUTHOR, "Encuesta Suplementaria de Ingresos (ESI), microdatos", PAGE), ex)
            c.save_dataset(meta, rs)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
