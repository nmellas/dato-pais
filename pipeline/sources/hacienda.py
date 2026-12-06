"""Ministerio de Hacienda, Oficina de la Deuda Pública: evolución del stock de deuda del Gobierno Central.
La URL de la página 'Evolución de la Deuda (excel)' entrega directamente el XLSX."""
import datetime

from .. import common as c
from .. import lib_http as h
from .. import lib_xl as xl

NAME = "hacienda"
URL = ("https://www.hacienda.cl/areas-de-trabajo/finanzas-internacionales/oficina-de-la-deuda-publica/"
       "estadisticas/evolucion-de-la-deuda-excel")
SRC_PAGE = ("https://www.hacienda.cl/areas-de-trabajo/finanzas-internacionales/oficina-de-la-deuda-publica/estadisticas")
SRC = "Ministerio de Hacienda, Oficina de la Deuda Pública"
LICENSE = "Información pública del Ministerio de Hacienda (https://www.hacienda.cl); citar la fuente"
NOTES = ("Stock de deuda del Gobierno Central al cierre de cada año (Oficina de la Deuda Pública). La planilla agrega al final "
         "una fila con un corte intermedio más reciente (fecha completa, p. ej. 30-09-2025) que no se incluye para no mezclar "
         "cierres anuales con cortes parciales; la serie trimestral actualizada está en los datasets dipres-deuda-bruta-gc-*. "
         "'Deuda neta' es deuda bruta menos activos financieros del Tesoro según la definición de Hacienda. "
         "El % del PIB viene redondeado a 2 decimales en fracción (precisión de 1 punto porcentual), por lo que es poco preciso; "
         "para el ratio exacto usar la serie de DIPRES.")


def _rows(sheet, cols):
    rows = xl.read_sheet(DATA[0], sheet)
    out = {k: [] for k in cols}
    for r in rows:
        if r and isinstance(r[0], (int, float)) and 1980 < r[0] < 2100:
            for k, j in cols.items():
                v = xl.num(r[j]) if j < len(r) else None
                if v is not None:
                    out[k].append({"date": str(int(r[0])), "value": v})
    return out


DATA = []


def run():
    DATA.clear()
    DATA.append(h.fetch(URL, ua=h.BROWSER_UA))
    if DATA[0][:2] != b"PK":
        raise RuntimeError("la URL de Hacienda ya no entrega un XLSX")
    usd = _rows("Deuda US$", {"bruta_usd": 1, "bruta_pib": 2, "neta_usd": 3, "neta_pib": 4})
    clp = _rows("Deuda Pesos", {"bruta": 1, "neta": 2})
    defs = [
        ("hacienda-deuda-bruta-gc-mmclp", "Deuda bruta del Gobierno Central, stock anual (millones de pesos)", clp["bruta"], "millones de pesos corrientes"),
        ("hacienda-deuda-neta-gc-mmclp", "Deuda neta del Gobierno Central, stock anual (millones de pesos)", clp["neta"], "millones de pesos corrientes"),
        ("hacienda-deuda-bruta-gc-musd", "Deuda bruta del Gobierno Central, stock anual (millones de dólares)", usd["bruta_usd"], "millones de US$"),
        ("hacienda-deuda-neta-gc-musd", "Deuda neta del Gobierno Central, stock anual (millones de dólares)", usd["neta_usd"], "millones de US$"),
        ("hacienda-deuda-bruta-gc-pib", "Deuda bruta del Gobierno Central, % del PIB (stock anual)",
         [{"date": r["date"], "value": round(r["value"] * 100, 1)} for r in usd["bruta_pib"]], "% del PIB"),
        ("hacienda-deuda-neta-gc-pib", "Deuda neta del Gobierno Central, % del PIB (stock anual)",
         [{"date": r["date"], "value": round(r["value"] * 100, 1)} for r in usd["neta_pib"]], "% del PIB"),
    ]
    for id_, title, obs, unit in defs:
        try:
            meta = c.make_meta(id_, title, "Stock de deuda pública del Gobierno Central al cierre de cada año, según la Oficina de la Deuda Pública.",
                               "fiscal", "pais", "A", unit, SRC, "Hacienda", SRC_PAGE, URL, LICENSE,
                               c.citation("Ministerio de Hacienda", "Evolución de la deuda del Gobierno Central, Oficina de la Deuda Pública",
                                          "Estadísticas de deuda pública, hacienda.cl"),
                               {"notes": NOTES})
            c.save_dataset(meta, obs)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
