"""Estimaciones y proyecciones de población del INE.
- Comunal: base Censo 2017, 2002-2035 (CSV por comuna, sexo y edad simple). Es la última base con detalle comunal publicada
  (la base 2024 se publicó el 30-11-2026 solo a nivel país y región).
- Regional: base Censo 2024, 2002-2050 (XLSX «Nivel regional, base de datos»).
Las URL de los archivos se descubren cada vez en la página del INE (lib_ine)."""
import csv
import re
import datetime
import io

from .. import common as c
from .. import lib_comunas as L
from .. import lib_ine as ine
from .. import lib_xl as X

NAME = "poblacion"
PAGE_PATH = "demografia-y-poblacion/estimaciones-y-proyecciones-de-poblacion"
PAGE = "https://www.ine.gob.cl/estadisticas-por-tema/demografia-y-poblacion/estimaciones-y-proyecciones-de-poblacion"
AUTHOR = "Instituto Nacional de Estadísticas (INE)"
LICENSE = ("Información pública del INE (https://www.ine.gob.cl/); el INE permite su uso citando la fuente "
           "(sin licencia explícita en las planillas)")
NOTE_COM = ("Estimaciones (2002-2017) y proyecciones (2018-2035) de población del INE con base en el Censo 2017, suma de sexo y edad simple. "
            "Esta base NO incorpora el Censo 2024: sus totales difieren de la población censada en 2024 (ver datasets censo2024-*) y, "
            "para calcular indicadores per cápita recientes, hay que tener presente esa diferencia. El INE publicó en noviembre de 2026 la base 2024 "
            "solo a nivel país y región; cuando publique las comunales, este conector debe migrarse. "
            "Fecha de referencia de la población: ver la metodología del INE de la base 2017 (no indicada en el CSV). ")
NOTE_REG = ("Estimaciones y proyecciones de población del INE con base en el Censo 2024 (2002-2050), suma de sexo y edad simple. "
            "Los años recientes y futuros son proyecciones. La planilla indica como fecha de referencia el 1 de enero de cada año; "
            "no es comparable en nivel con la base 2017. ")


def _find(title_re, file_re):
    res = ine.find_files(PAGE_PATH, r"CUADROS", title_re, file_re)
    if not res:
        raise RuntimeError(f"no se encontró el archivo del INE ({title_re} {file_re})")
    return ine.clean_url(res[0][1]["Url"])


def _comunal():
    url = _find(r"base 2017", r"2002-2035_base-2017_comunas[0-9a-f]*\.csv")
    raw = ine.download(url)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    rd = csv.reader(io.StringIO(text))
    head = next(rd)
    years = {i: h.split()[-1] for i, h in enumerate(head) if h.startswith("Poblacion ")}
    ic, isex, iage = head.index("Comuna"), 6, 7
    tot, old, kid = {}, {}, {}
    for r in rd:
        if len(r) < len(head):
            continue
        cut = "%05d" % int(r[ic])
        if cut not in L.COMUNAS:
            raise RuntimeError(f"CUT desconocido en proyecciones INE: {cut}")
        age = int(r[iage])
        for i, y in years.items():
            v = int(r[i])
            k = (cut, y)
            tot[k] = tot.get(k, 0) + v
            if age >= 65:
                old[k] = old.get(k, 0) + v
            if age <= 14:
                kid[k] = kid.get(k, 0) + v
    return url, tot, old, kid, years


def _regional():
    url = _find(r"base 2024", r"nivel_regional_base-de-datos")
    rows = X.read_sheet(ine.download(url), 0)
    head = [str(h).strip().upper() for h in rows[0]]
    ic, idt, ip = head.index("CODIGO_REGION"), head.index("FECHA"), head.index("POBLACION")
    isx = head.index("SEXO") if "SEXO" in head else None
    # El archivo trae H, M y T (total) y puede traer dos fechas por año (1-ene y 30-jun): usar T y 30-jun si existe
    fechas = {str(r[idt]) for r in rows[1:] if r and r[idt] is not None}
    mid = any(re.match(r"^30/06", f) or "-06-30" in f for f in fechas)
    tot = {}
    for r in rows[1:]:
        if not r or r[ic] is None:
            continue
        if isx is not None and str(r[isx]).strip().upper() != "T":
            continue
        f = str(r[idt])
        if mid and not (f.startswith("30/06") or "-06-30" in f):
            continue
        code = str(r[ic]).zfill(2)
        if code == "00" or code not in c.REGIONS:
            continue
        d = r[idt]
        year = str(d.year) if isinstance(d, (datetime.date, datetime.datetime)) else str(d).strip()[-4:]
        tot[(code, year)] = tot.get((code, year), 0) + int(r[ip])
    return url, tot


def run():
    cite_c = c.citation(AUTHOR, "Estimaciones y proyecciones de población 2002-2035, base Censo 2017, comunas", "INE, " + PAGE)
    cite_r = c.citation(AUTHOR, "Estimaciones y proyecciones de población 2002-2050, base Censo 2024, nivel regional", "INE, " + PAGE)
    try:
        url, tot, old, kid, years = _comunal()
        specs = [
            ("ine-poblacion-proyectada-comuna", "Población estimada y proyectada por comuna (base Censo 2017)",
             "Población total de la comuna estimada (2002-2017) y proyectada (2018-2035) por el INE con base en el Censo 2017.",
             "personas", tot, ""),
            ("ine-pct-65mas-proyectada-comuna", "Población de 65 años o más, % (proyección INE base 2017) por comuna",
             "Porcentaje de la población comunal de 65 años o más según las proyecciones del INE base 2017.", "% de la población",
             {k: round(old[k] / v * 100, 2) for k, v in tot.items() if v and k in old}, "Derivada: población 65+ / población total. "),
            ("ine-pct-0-14-proyectada-comuna", "Población de 0 a 14 años, % (proyección INE base 2017) por comuna",
             "Porcentaje de la población comunal de 0 a 14 años según las proyecciones del INE base 2017.", "% de la población",
             {k: round(kid[k] / v * 100, 2) for k, v in tot.items() if v and k in kid}, "Derivada: población 0-14 / población total. "),
        ]
        for id_, title, desc, unit, vals, extra in specs:
            try:
                meta = c.make_meta(id_, title, desc, "demografia", "comuna", "A", unit, AUTHOR, "INE", PAGE, url, LICENSE, cite_c,
                                   {"comuna_code_system": "CUT-5", "projection_from": "2018", "notes": NOTE_COM + extra})
                L.save_comunal_dataset(meta, [L.comuna_row(k[0], k[1], v) for k, v in vals.items()])
            except Exception as e:
                c.record_error(NAME, f"{id_}: {e}")
    except Exception as e:
        c.record_error(NAME, f"comunal: {e}")
    try:
        url, tot = _regional()
        meta = c.make_meta("ine-poblacion-proyectada-region-base2024", "Población estimada y proyectada por región (base Censo 2024)",
                           "Población total de cada región estimada y proyectada por el INE con base en el Censo 2024 (2002-2050).",
                           "demografia", "region", "A", "personas", AUTHOR, "INE", PAGE, url, LICENSE, cite_r,
                           {"projection_from": "2025", "notes": NOTE_REG})
        c.save_dataset(meta, [{"date": y, "value": v, "region_code": k, "region": c.REGIONS[k]} for (k, y), v in tot.items()])
        nat = {}
        for (k, y), v in tot.items():
            nat[y] = nat.get(y, 0) + v
        if len({k for k, _ in tot}) == 16:
            meta = c.make_meta("ine-poblacion-proyectada-nacional", "Población total de Chile (estimada y proyectada, INE)",
                               "Población total del país estimada y proyectada por el INE con base en el Censo 2024 (2002-2050): "
                               "número de habitantes de Chile al 30 de junio de cada año.",
                               "demografia", "pais", "A", "personas", AUTHOR, "INE", PAGE, url, LICENSE, cite_r,
                               {"projection_from": "2025", "notes": NOTE_REG + " Total nacional = suma de las 16 regiones."})
            c.save_dataset(meta, [{"date": y, "value": v} for y, v in sorted(nat.items())])
    except Exception as e:
        c.record_error(NAME, f"regional: {e}")
