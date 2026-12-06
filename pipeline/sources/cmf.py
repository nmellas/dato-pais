"""CMF (Comisión para el Mercado Financiero): estadísticas regionales del sistema bancario.

Automatizado: índice de morosidad regional por cartera (comercial, consumo, vivienda), mensual desde 2008.
Las colocaciones por región (montos) ya no se publican mensualmente en planilla desde abril de 2020;
ver pipeline/manual/PENDIENTES.md. La deuda de hogares regional se aproxima con las carteras de consumo y
vivienda (colocaciones de personas) y, mientras no haya montos, con su índice de mora."""
import html
import re

from .. import common as c
from .. import lib_http as h
from .. import lib_xl as xl

NAME = "cmf"
BASE = "https://www.cmfchile.cl/portal/estadisticas/626/"
PAGE = BASE + "w4-propertyvalue-29497.html"
SRC = "Comisión para el Mercado Financiero"
LICENSE = "Información pública de la CMF (https://www.cmfchile.cl); citar la fuente"

ROMAN = {"XV": "15", "I": "01", "II": "02", "III": "03", "IV": "04", "V": "05", "R.M.": "13", "RM": "13",
         "VI": "06", "VII": "07", "VIII": "08", "XVI": "16", "IX": "09", "XIV": "14", "X": "10", "XI": "11", "XII": "12"}
CARTERAS = {"Comercial": ("comercial", "comerciales (empresas)"),
            "Consumo": ("consumo", "de consumo (personas)"),
            "Hipotecario": ("vivienda", "hipotecarias para la vivienda (personas)")}


def _find_article(page_html, title_re):
    """id del artículo de la página regional cuyo título calza title_re (el más reciente: el primero)."""
    for m in re.finditer(r'<a [^>]*href="[^"]*w4-article-(\d+)\.html"[^>]*>(.*?)</a>', page_html, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", m.group(2)))).strip()
        if re.search(title_re, t, re.I):
            return m.group(1), t
    raise RuntimeError(f"no se encontró artículo CMF: {title_re}")


def _parse_mora(data):
    rows = xl.read_sheet(data, "Nacional")
    hi = next(i for i, r in enumerate(rows) if len(r) > 7 and r[4] == "Cartera")
    head = rows[hi]
    cols = {}
    for j, v in enumerate(head):
        if isinstance(v, str):
            key = v.replace(" Región", "").strip()
            if key in ROMAN:
                cols[j] = ROMAN[key]
    if len(cols) != 16:
        raise RuntimeError(f"regiones reconocidas: {len(cols)} de 16")
    out = {k: [] for k in CARTERAS}
    cart = year = None
    for r in rows[hi + 1:]:
        if len(r) < 8:
            continue
        if isinstance(r[4], str) and r[4].strip() in CARTERAS:
            cart = r[4].strip()
        if isinstance(r[5], (int, float)):
            year = int(r[5])
        mes = str(r[6] or "").strip().lower()[:3]
        if not (cart and year and mes in xl.MONTHS):
            continue
        d = xl.ym(year, xl.MONTHS[mes])
        for j, cut in cols.items():
            v = xl.num(r[j]) if j < len(r) else None
            if v is not None:
                out[cart].append({"date": d, "value": round(v, 4), "region_code": cut, "region": c.REGIONS[cut]})
    return out


def run():
    page = h.fetch_text(PAGE, ua=h.BROWSER_UA)
    for key, title_re, label, short in (
            ("mora90", r"mora 90 d[ií]as o m[aá]s", "mora de 90 días o más", "90+"),
            ("mora-menor90", r"mora menor a 90", "mora menor a 90 días", "<90")):
        try:
            art, art_title = _find_article(page, title_re)
            url = f"{BASE}articles-{art}_recurso_1.xlsx"
            data = h.fetch(url, ua=h.BROWSER_UA, timeout=180)
            series = _parse_mora(data)
            for cart, (slug, desc_c) in CARTERAS.items():
                household = cart in ("Consumo", "Hipotecario")
                desc = (f"Índice de morosidad ({label}) de las colocaciones {desc_c} del sistema bancario, por región, "
                        "como porcentaje de las colocaciones de esa cartera en la región. ")
                if household:
                    desc += ("Sirve como indicador regional de la calidad de la deuda de los hogares con la banca: la deuda de hogares por "
                             "región no se publica como tal; sus componentes bancarios son las carteras de consumo y de vivienda "
                             "(las colocaciones de personas).")
                notes = ("Solo sistema bancario (excluye cooperativas, casas comerciales no bancarias y otros oferentes de crédito), por lo "
                         "que subestima la deuda total de los hogares. Es un ratio mora/colocaciones, no un monto de deuda. La asignación regional sigue la metodología de la CMF (ver su Informe Anual de Estadísticas Regionales); "
                         "una cartera registrada en una región no implica que los deudores residan allí. "
                         "Ñuble (16) tiene datos solo desde octubre de 2018 (creación de la región; antes sus créditos figuran en Biobío), por lo que Biobío no es comparable antes y después de esa fecha. "
                         "El último mes es provisorio y la CMF puede corregir cifras en publicaciones siguientes. "
                         f"Archivo anual actualizado mensualmente: «{art_title}».")
                meta = c.make_meta(
                    f"cmf-{key}-{slug}-regional", f"Índice de morosidad {short} días, cartera {slug}, por región", desc,
                    "finanzas", "region", "M", "% de las colocaciones de la cartera", SRC, "CMF", PAGE, url, LICENSE,
                    c.citation("Comisión para el Mercado Financiero", f"Índice de morosidad por región y cartera, {label}, cartera {slug}",
                               "Estadísticas regionales del sistema bancario, cmfchile.cl"),
                    {"notes": notes, "region_code_system": "CUT-2"})
                c.save_dataset(meta, series[cart])
        except Exception as e:
            c.record_error(NAME, f"{key}: {e}")
