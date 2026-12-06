"""DIPRES (Dirección de Presupuestos): Estado de Operaciones del Gobierno Central (anual y trimestral)
y deuda bruta trimestral del Gobierno Central. Las planillas se descubren raspando las páginas índice."""
import html
import re
import unicodedata

from .. import common as c
from .. import lib_http as h
from .. import lib_xl as xl

NAME = "dipres"
BASE = "https://www.dipres.gob.cl/598/"
P_ANUAL = BASE + "w4-propertyvalue-15494.html"      # Estado de Operaciones Anuales / Gobierno Central
P_TRIM = BASE + "w3-propertyvalue-25270.html"       # Estado de Operaciones Trimestrales
P_DEUDA = BASE + "w4-propertyvalue-24801.html"      # Deuda Bruta Trimestral
SRC = "Dirección de Presupuestos, Ministerio de Hacienda"
LICENSE = "Información pública de DIPRES (https://www.dipres.gob.cl); citar la fuente"


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", s).strip()


def _page(url):
    return h.fetch_text(url, ua=h.BROWSER_UA)


def _links(page_html):
    return [html.unescape(m) for m in re.findall(r'href="([^"]+\.xlsx?[^"]*)"', page_html, re.I)]


def _abs(href):
    return href if href.startswith("http") else BASE + href.lstrip("/")


def _strip_ts(u):
    return u.split("?")[0]


# ---- Estado de operaciones: filas que se publican
ITEMS = [
    ("ingresos-totales", "TOTAL INGRESOS", "Ingresos totales del Gobierno Central",
     "Ingresos totales (corrientes más venta de activos físicos) del Gobierno Central Total."),
    ("gastos-totales", "TOTAL GASTOS", "Gastos totales del Gobierno Central",
     "Gastos totales (gastos corrientes más adquisición neta de activos no financieros) del Gobierno Central Total."),
    ("balance", "PRESTAMO NETO/ENDEUDAMIENTO NETO", "Balance efectivo del Gobierno Central (préstamo neto / endeudamiento neto)",
     "Balance efectivo: ingresos totales menos gastos totales (positivo = superávit, negativo = déficit)."),
    ("ingresos-tributarios", "INGRESOS TRIBUTARIOS NETOS", "Ingresos tributarios netos del Gobierno Central",
     "Ingresos tributarios netos del Gobierno Central Total."),
]


def _find_row(rows, label):
    for r in rows:
        if r and _norm(r[0]) == label:
            return r
    raise RuntimeError(f"fila no encontrada: {label}")


def _annual(rows):
    hdr = next(r for r in rows if r and r[0] is None and isinstance(r[1], (int, float)) and r[1] >= 1980)
    years = [(j, str(int(v))) for j, v in enumerate(hdr) if isinstance(v, (int, float))]
    return years


def run_anual():
    index = _page(P_ANUAL)
    found = {}
    for u in _links(index):
        m = re.search(r"_xls_(GCT[123])\.xlsx", u)
        if m:
            found[m.group(1)] = _abs(u)
    for k in ("GCT1", "GCT3"):
        if k not in found:
            raise RuntimeError(f"no se encontró {k} en {P_ANUAL}")
    src_page = P_ANUAL
    for code, unit, suffix in (("GCT1", "millones de pesos de cada año", "mmclp"), ("GCT3", "% del PIB", "pib")):
        url = found[code]
        data = h.fetch(url, ua=h.BROWSER_UA)
        rows = xl.read_sheet(data, 0)
        years = _annual(rows)
        title_row = next((str(r[0]) for r in rows if r and r[0] and "ESTADO DE OPERACIONES" in str(r[0]).upper()), "")
        for slug, label, title, desc in ITEMS:
            try:
                row = _find_row(rows, label)
                obs = [{"date": y, "value": xl.num(row[j])} for j, y in years if j < len(row) and xl.num(row[j]) is not None]
                notes = ("Serie anual del Estado de Operaciones del Gobierno Central Total (consolidado, moneda nacional más extranjera), "
                         "clasificación económica según el Manual de Estadísticas de Finanzas Públicas. La cifra del año más reciente puede ser "
                         "provisoria y las cifras pueden revisarse en cada actualización. "
                         + ("Los montos están en pesos corrientes de cada año (no reales). " if code == "GCT1" else
                            "El PIB usado como denominador es el de Cuentas Nacionales del Banco Central; cambios de base o revisiones del PIB "
                            "modifican retroactivamente el porcentaje. ")
                         + f"Planilla: {title_row.title() if title_row else 'Estado de Operaciones de Gobierno'}.")
                meta = c.make_meta(
                    f"dipres-gc-{slug}-{suffix}", f"{title} ({'millones de pesos' if code == 'GCT1' else '% del PIB'})",
                    desc, "fiscal", "pais", "A", unit, SRC, "DIPRES", src_page, url, LICENSE,
                    c.citation("Dirección de Presupuestos", f"Estado de Operaciones del Gobierno Central, {title.split(' del ')[0].lower()}, anual",
                               "Estadísticas de las Finanzas Públicas, dipres.gob.cl"),
                    {"notes": notes})
                c.save_dataset(meta, obs)
            except Exception as e:
                c.record_error(NAME, f"anual {code} {slug}: {e}")


def _quarter_cols(rows):
    """Detecta (columna, 'AAAA-Qn') con la fila de años y la de trimestres (T1..T4).
    Ignora años sueltos que no estén sobre un T1 (la planilla trae una celda 'huérfana')."""
    yi = next(i for i, r in enumerate(rows) if r and r[0] is None and any(isinstance(v, (int, float)) and v >= 2000 for v in r[1:]))
    qrow = rows[yi + 1]
    out, year = [], None
    for j, q in enumerate(qrow):
        if isinstance(q, str) and re.fullmatch(r"T[1-4]", q.strip()):
            v = rows[yi][j]
            if q.strip() == "T1" and isinstance(v, (int, float)):
                year = int(v)
            if year is not None:
                out.append((j, f"{year}-Q{q.strip()[1]}"))
    return out


def run_trimestral():
    index = _page(P_TRIM)
    links = [u for u in _links(index) if re.search(r"version_excel", u, re.I)]
    if not links:
        raise RuntimeError("sin planillas trimestrales")
    url = _abs(_strip_ts(links[0]))  # la primera es la más reciente
    data = h.fetch(url, ua=h.BROWSER_UA)
    rows = xl.read_sheet(data, "Serie_Trim_GC")
    qc = _quarter_cols(rows)
    hdr_txt = " ".join(str(r[0]) for r in rows[:3] if r and r[0])
    for slug, label, title, desc in ITEMS:
        try:
            row = _find_row(rows, label)
            obs = [{"date": d, "value": xl.num(row[j])} for j, d in qc if j < len(row) and xl.num(row[j]) is not None]
            meta = c.make_meta(
                f"dipres-gc-{slug}-trimestral", f"{title} (trimestral, millones de pesos)", desc + " Frecuencia trimestral.",
                "fiscal", "pais", "Q", "millones de pesos de cada período", SRC, "DIPRES", P_TRIM, url, LICENSE,
                c.citation("Dirección de Presupuestos", f"Estado de Operaciones Trimestrales del Gobierno Central, {title.split(' del ')[0].lower()}",
                           "Estadísticas de las Finanzas Públicas, Estadísticas Trimestrales, dipres.gob.cl"),
                {"notes": ("Serie trimestral 'Serie_Trim_GC' (" + hdr_txt.title() + "), pesos corrientes de cada trimestre, Gobierno Central Total. "
                           "Las cifras del año en curso son provisorias según la propia planilla; las trimestrales no suman exactamente el anual "
                           "hasta que DIPRES publica el cierre anual. Solo desde 2017 (no hay serie trimestral más larga en este archivo). "
                           "Estacionalidad alta (ingresos tributarios concentrados en el segundo trimestre).")})
            c.save_dataset(meta, obs)
        except Exception as e:
            c.record_error(NAME, f"trimestral {slug}: {e}")


def run_deuda():
    index = _page(P_DEUDA)
    links = [u for u in _links(index) if re.search(r"version_excel", u, re.I)]
    if not links:
        raise RuntimeError("sin planillas de deuda")
    url = _abs(_strip_ts(links[0]))
    data = h.fetch(url, ua=h.BROWSER_UA)
    rows = xl.read_sheet(data, 0)
    # bloques: 'Monto en MM$' (nominal) y 'Porcentaje del PIB'; cada uno con fila de años y de trimestres
    blocks = {}
    for i, r in enumerate(rows):
        lab = _norm(r[0]) if r and r[0] else ""
        if lab in ("VALOR NOMINAL", "PORCENTAJE DEL PIB"):
            blocks[lab] = i
    notes = ("Deuda bruta del Gobierno Central según el Reporte Trimestral de Deuda Bruta de DIPRES (stock al cierre del trimestre, "
             "valor nominal). Serie desde 2008. El último trimestre es provisorio y se revisa en la siguiente publicación; "
             "el % del PIB usa el PIB de Cuentas Nacionales (se mueve cuando el Banco Central cambia año base o revisa).")
    for key, lab, unit, suffix, title in (("nominal", "VALOR NOMINAL", "millones de pesos corrientes", "mmclp", "Deuda bruta del Gobierno Central (millones de pesos)"),
                                          ("pib", "PORCENTAJE DEL PIB", "% del PIB", "pib", "Deuda bruta del Gobierno Central (% del PIB)")):
        try:
            i = blocks[lab]
            yrow, qrow = rows[i], rows[i + 1]
            gc = next(r for r in rows[i + 2:i + 8] if r and _norm(r[0]) == "GOBIERNO CENTRAL")
            obs, year = [], None
            for j, q in enumerate(qrow):
                if isinstance(yrow[j], (int, float)) and j < len(yrow):
                    year = int(yrow[j])
                if isinstance(q, str) and re.fullmatch(r"[1-4]T", q.strip()) and year and xl.num(gc[j]) is not None:
                    obs.append({"date": f"{year}-Q{q.strip()[0]}", "value": xl.num(gc[j])})
            meta = c.make_meta(
                f"dipres-deuda-bruta-gc-{suffix}", title, "Stock de deuda bruta del Gobierno Central, trimestral.",
                "fiscal", "pais", "Q", unit, SRC, "DIPRES", P_DEUDA, url, LICENSE,
                c.citation("Dirección de Presupuestos", "Reporte Trimestral de Deuda Bruta del Gobierno Central",
                           "Estadísticas de las Finanzas Públicas, Deuda Bruta Trimestral, dipres.gob.cl"),
                {"notes": notes})
            c.save_dataset(meta, obs)
        except Exception as e:
            c.record_error(NAME, f"deuda {key}: {e}")


def run():
    for fn in (run_anual, run_trimestral, run_deuda):
        try:
            fn()
        except Exception as e:
            c.record_error(NAME, f"{fn.__name__}: {e}")
