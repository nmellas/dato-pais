"""Superintendencia de Pensiones: afiliados, cotizantes, ingreso imponible y pensiones pagadas, nacional y regional.
Las planillas ('.xls') de series_afp son estables; las de pensiones pagadas se obtienen mes a mes desde el
Centro de Estadísticas (devuelve tablas HTML con extensión .xls)."""
import html
import re

from .. import common as c
from .. import lib_http as h
from .. import lib_xl as xl

NAME = "spensiones"
SITE = "https://www.spensiones.cl"
SERIES = SITE + "/inf_estadistica/series_afp/"
PAGE_COT = SITE + "/apps/centroEstadisticas/paginaCuadrosCCEE.php?menu=sest&menuN1=sistpens&menuN2=cotiz"
PAGE_AFIL = SITE + "/apps/centroEstadisticas/paginaCuadrosCCEE.php?menu=sest&menuN1=sistpens&menuN2=afil"
PAGE_PEN = SITE + "/apps/centroEstadisticas/paginaCuadrosCCEE.php?menu=sci&menuN1=pensypape&menuN2=penspag"
PEN_URL = (SITE + "/apps/loadEstadisticas/siSP.php?id={id}.xls&menu=sci&menuN1=pensypape&menuN2=penspag&orden=450&ext=.xls")
SRC = "Superintendencia de Pensiones"
LICENSE = "Información pública de la Superintendencia de Pensiones (https://www.spensiones.cl); citar la fuente"
FIRST_PENSION_MONTH = "2018-01"

ROMAN = {"I": "01", "II": "02", "III": "03", "IV": "04", "V": "05", "VI": "06", "VII": "07", "VIII": "08", "IX": "09",
         "X": "10", "XI": "11", "XII": "12", "XIV": "14", "XV": "15", "XVI": "16"}


def reg_code(label):
    s = str(label or "").strip().upper().replace(" ", "")
    if s in ROMAN:
        return ROMAN[s]
    if s.startswith("R.M") or s.startswith("R.METROP") or s.startswith("METROPOLITANA"):
        return "13"
    return None


def _meta(id_, title, desc, geo, freq, unit, page, url, cite_title, notes, topic="pensiones"):
    ex = {"notes": notes}
    if geo == "region":
        ex["region_code_system"] = "CUT-2"
    return c.make_meta(id_, title, desc, topic, geo, freq, unit, SRC, "SP", page, url, LICENSE,
                       c.citation("Superintendencia de Pensiones", cite_title, "Centro de Estadísticas, spensiones.cl"), ex)


REGION_NOTE = ("Las regiones XIV (Los Ríos), XV (Arica y Parinacota) y XVI (Ñuble) existen solo desde 2007 y 2018; antes sus afiliados "
               "figuran en las regiones de origen (X, I y VIII), por lo que esas regiones no son comparables en el tiempo. "
               "La categoría 'Sin información' se excluye. La región corresponde a la que registra la AFP, no necesariamente al lugar de trabajo. ")


def _annual_by_region(rows, hdr_label="REGION"):
    """Tabla con años en columnas y regiones en filas -> ({cut: [(año, valor)]}, [(año, total)])"""
    hi = next(i for i, r in enumerate(rows) if r and str(r[0]).strip().upper() == hdr_label)
    years = [(j, str(int(v))) for j, v in enumerate(rows[hi]) if isinstance(v, (int, float)) and v > 1900]
    reg, tot = {}, []
    for r in rows[hi + 1:]:
        if not r or not r[0]:
            continue
        lab = str(r[0]).strip()
        if lab.upper() == "TOTAL":
            tot = [(y, xl.num(r[j])) for j, y in years if j < len(r) and xl.num(r[j]) is not None]
            continue
        cut = reg_code(lab)
        if cut:
            reg[cut] = [(y, xl.num(r[j])) for j, y in years if j < len(r) and xl.num(r[j]) is not None]
    return reg, tot


def _rows_reg(reg):
    return [{"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]} for cut, s in reg.items() for d, v in s]


def run_cotizantes():
    url = SERIES + "cotizantes/cotizantes_region.xls"
    reg, tot = _annual_by_region(xl.read_sheet(h.fetch(url, ua=h.BROWSER_UA), 0))
    notes = ("Número de afiliados que cotizaron en diciembre de cada año (por remuneraciones devengadas el mes anterior), sistema de AFP. "
             "Cifras a diciembre. " + REGION_NOTE)
    c.save_dataset(_meta("sp-cotizantes-regional", "Cotizantes del sistema de AFP por región (diciembre de cada año)",
                         "Número de cotizantes en el mes de diciembre, por región.", "region", "A", "personas", PAGE_COT, url,
                         "Cotizantes por región, series AFP", notes), _rows_reg(reg))
    c.save_dataset(_meta("sp-cotizantes-nacional", "Cotizantes del sistema de AFP, total país (diciembre de cada año)",
                         "Número de cotizantes en diciembre, total del sistema (incluye 'Sin información' de región).", "pais", "A",
                         "personas", PAGE_COT, url, "Cotizantes totales, series AFP",
                         "Cotizantes que cotizaron en diciembre de cada año; total del sistema de AFP."),
                   [{"date": d, "value": v} for d, v in tot])


def run_afiliados():
    url = SERIES + "afiliados/afiliados_region.xls"
    reg, tot = _annual_by_region(xl.read_sheet(h.fetch(url, ua=h.BROWSER_UA), 0))
    notes = ("Afiliados con cuenta individual de cotizaciones obligatorias o voluntarias que no han fallecido ni se han pensionado, "
             "a diciembre de cada año. " + REGION_NOTE)
    c.save_dataset(_meta("sp-afiliados-regional", "Afiliados al sistema de AFP por región (diciembre de cada año)",
                         "Número de afiliados al sistema de pensiones de capitalización individual, por región.", "region", "A",
                         "personas", PAGE_AFIL, url, "Afiliados por región, series AFP", notes), _rows_reg(reg))
    url2 = SERIES + "afiliados/afiliados.xls"
    rows = xl.read_sheet(h.fetch(url2, ua=h.BROWSER_UA), 0)
    hi = next(i for i, r in enumerate(rows) if r and str(r[0]).strip().upper() == "FECHA")
    j = [str(x).strip().upper() for x in rows[hi]].index("SISTEMA")
    obs = []
    for r in rows[hi + 1:]:
        d = xl.parse_month_label(r[0])
        if d and xl.num(r[j]) is not None:
            obs.append({"date": d, "value": xl.num(r[j])})
    c.save_dataset(_meta("sp-afiliados-nacional", "Afiliados al sistema de AFP, total país (mensual)",
                         "Número de afiliados al sistema de pensiones de capitalización individual, total sistema, mensual desde 1981.",
                         "pais", "M", "personas", PAGE_AFIL, url2, "Afiliados por AFP y total del sistema",
                         "Personas con cuenta individual que no han fallecido ni se han pensionado (Informe Estadístico de Afiliados y "
                         "Cotizantes). Incluye afiliados voluntarios. Incluye a quienes no cotizan actualmente; no equivale a cotizantes "
                         "ni a trabajadores activos."), obs)


def run_ingreso():
    url = SERIES + "cotizantes/ingreso_imponible_promedio_region.xls"
    rows = xl.read_sheet(h.fetch(url, ua=h.BROWSER_UA), 0)
    hi = next(i for i, r in enumerate(rows) if r and str(r[0]).strip().upper().startswith("AÑOS") or (r and str(r[0]).strip().upper() == "AÑOS"))
    head = [str(x).strip() for x in rows[hi]]
    reg, tot = {}, []
    for r in rows[hi + 1:]:
        d = xl.parse_month_label(r[0]) if r and r[0] is not None and not isinstance(r[0], str) else None
        if not d:
            continue
        y = d[:4]
        for j, lab in enumerate(head):
            if j == 0 or j >= len(r):
                continue
            v = xl.num(r[j])
            if v is None:
                continue
            if lab.upper() == "TOTAL":
                tot.append((y, v))
            elif reg_code(lab):
                reg.setdefault(reg_code(lab), []).append((y, v))
    notes = ("Ingreso imponible promedio en pesos corrientes de diciembre de cada año de los afiliados que cotizaron ese mes (no deflactado; "
             "tiene tope legal de renta imponible y no equivale al ingreso total ni al salario medio de la economía). " + REGION_NOTE)
    c.save_dataset(_meta("sp-ingreso-imponible-regional", "Ingreso imponible promedio de los cotizantes por región (diciembre)",
                         "Ingreso imponible promedio de los cotizantes del sistema de AFP, por región.", "region", "A",
                         "pesos corrientes por mes", PAGE_COT, url, "Ingreso imponible promedio por región, series AFP", notes),
                   _rows_reg(reg))
    c.save_dataset(_meta("sp-ingreso-imponible-nacional", "Ingreso imponible promedio de los cotizantes, total país (diciembre)",
                         "Ingreso imponible promedio de los cotizantes del sistema de AFP, total.", "pais", "A", "pesos corrientes por mes",
                         PAGE_COT, url, "Ingreso imponible promedio, series AFP", notes.split(" Las regiones")[0]),
                   [{"date": d, "value": v} for d, v in tot])


# ---- Pensiones pagadas (cuadro 45): un archivo por mes
def _cells(tr):
    return [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", x))).strip()
            for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]


def _parse_pen_month(text):
    trs = re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S | re.I)
    rows = [_cells(t) for t in trs]
    head = next(r for r in rows if r and r[0] == "I")
    cols = {j: ("TOTAL" if lab.upper() == "TOTAL" else reg_code(lab)) for j, lab in enumerate(head)}
    out = {}  # (tipo, medida) -> {col_code: valor}
    tipo = None
    for r in rows:
        if len(r) < 3:
            continue
        if r[1].upper() == "NÚMERO":
            tipo = r[0].upper()
            medida = "N"
            vals = r[2:]
        elif r[0].upper() == "MONTO PROMEDIO" and tipo:
            medida = "UF"
            vals = r[1:]
        else:
            continue
        # el encabezado tiene una columna por región; los valores se alinean a partir de la columna 0 del encabezado
        out[(tipo, medida)] = {cols[j]: xl.num(v) for j, v in enumerate(vals) if cols.get(j) and xl.num(v) is not None}
    return out


def run_pensiones():
    page = h.fetch_text(PAGE_PEN, ua=h.BROWSER_UA)
    seg = page[page.find('name="aaaamm44"'):]
    seg = seg[:seg.find("</select>")]
    ids = [(m.group(2) + "-" + m.group(3), m.group(1)) for m in
           re.finditer(r'value="(/inf_estadistica/afipen/mensual/(\d{4})/(\d{2})/m59)"', seg)]
    ids = sorted([i for i in ids if i[0] >= FIRST_PENSION_MONTH])
    if not ids:
        raise RuntimeError("no se encontró la lista de meses del cuadro de pensiones pagadas")
    series = {}  # (tipo, medida) -> {code: [(fecha, valor)]}
    fails = 0
    for date, ident in ids:
        try:
            data = h.fetch(PEN_URL.format(id=ident), ua=h.BROWSER_UA, retries=2, timeout=60)
            parsed = _parse_pen_month(data.decode("latin-1"))
        except Exception as e:
            fails += 1
            if fails <= 3:
                c.log(f"AVISO [spensiones] pensiones {date}: {str(e)[:100]}")
            continue
        for key, byc in parsed.items():
            for code, v in byc.items():
                series.setdefault(key, {}).setdefault(code, []).append((date, v))
    if fails:
        c.log(f"AVISO [spensiones] {fails} de {len(ids)} meses de pensiones pagadas no disponibles")
    url = PEN_URL.format(id=ids[-1][1])
    base_note = ("Pensiones pagadas por el sistema de AFP y compañías de seguros en el mes (cuadro 45 del Centro de Estadísticas, "
                 "'según región y tipo de pensión'), mensual desde enero de 2018 (serie de archivos mensuales; la SP puede corregir "
                 "cifras). Monto promedio en UF del mes, no en pesos: cambia con la UF y con la composición de pensiones. "
                 "Región según la planilla de la SP (ver su definición en el cuadro 45). Región XVI (Ñuble) solo desde que existe en la planilla. "
                 "Corresponde a pensiones del sistema de capitalización individual; no se verificó que incluya beneficios solidarios "
                 "(Pilar Solidario, PGU), por lo que no debe leerse como el ingreso total de los pensionados.")
    defs = [
        (("TOTAL", "N"), "sp-pensiones-pagadas-numero", "Número de pensiones pagadas en el mes (todos los tipos)", "pensiones", "Total de pensiones pagadas"),
        (("TOTAL", "UF"), "sp-pension-promedio", "Monto promedio de las pensiones pagadas en el mes (todos los tipos)", "UF por mes", "Monto promedio de pensiones pagadas"),
        (("VEJEZ EDAD", "UF"), "sp-pension-vejez-edad-promedio", "Monto promedio de las pensiones de vejez edad pagadas en el mes", "UF por mes", "Monto promedio de pensiones de vejez edad"),
    ]
    for key, slug, title, unit, ct in defs:
        byc = series.get(key)
        if not byc:
            c.record_error(NAME, f"pensiones: sin datos para {key}")
            continue
        reg_rows = [{"date": d, "value": v, "region_code": code, "region": c.REGIONS[code]}
                    for code, s in byc.items() if code not in (None, "TOTAL") for d, v in s]
        c.save_dataset(_meta(f"{slug}-regional", title + ", por región", title + ", por región.", "region", "M", unit,
                             PAGE_PEN, url, ct + ", por región", base_note), reg_rows)
        if "TOTAL" in byc:
            c.save_dataset(_meta(f"{slug}-nacional", title + ", total país", title + ", total país.", "pais", "M", unit,
                                 PAGE_PEN, url, ct + ", total país", base_note),
                           [{"date": d, "value": v} for d, v in byc["TOTAL"]])


def run():
    for fn in (run_cotizantes, run_afiliados, run_ingreso, run_pensiones):
        try:
            fn()
        except Exception as e:
            c.record_error(NAME, f"{fn.__name__}: {e}")
