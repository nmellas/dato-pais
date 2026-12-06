"""SII, Estadísticas de Empresas por comuna (PUB_COMU.xlsb): empresas, trabajadores y ventas por comuna y año comercial.
Lee el .xlsb con pyxlsb (pipeline/requirements.txt)."""
import io
from .. import common as c
from .. import lib_comunas as L

NAME = "sii-comunas"
PAGE = "https://www.sii.cl/sobre_el_sii/estadisticas_de_empresas.html"
URL = "https://www.sii.cl/sobre_el_sii/empresas/PUB_COMU.xlsb"
AUTHOR = "Servicio de Impuestos Internos"
LICENSE = ("Información pública del SII (https://www.sii.cl/sobre_el_sii/estadisticas_de_empresas.html); "
           "sin licencia explícita: citar la fuente")
CAVEAT = ("Las cifras provienen de información tributaria autodeclarada y asignan cada empresa a la comuna de su "
          "domicilio o casa matriz (no a donde opera). Las celdas con reserva estadística ('*') se omiten. "
          "Año comercial 2005-2025; fecha de la última actualización según el SII: octubre 2026.")

COLS = {"empresas": "Número de empresas", "ventas": "Ventas anuales en UF",
        "trabajadores": "Número de trabajadores dependientes informados"}


def _read(data):
    try:
        from pyxlsb import open_workbook
    except ImportError as e:
        raise RuntimeError("falta pyxlsb: pip install -r pipeline/requirements.txt") from e
    import tempfile, os
    with tempfile.NamedTemporaryFile(suffix=".xlsb", delete=False) as f:
        f.write(data)
        path = f.name
    try:
        out, header = [], None
        with open_workbook(path) as wb:
            with wb.get_sheet("Datos") as sh:
                for r in sh.rows():
                    v = [x.v for x in r]
                    if header is None:
                        if v and v[0] == "Año Comercial":
                            header = {h: i for i, h in enumerate(v) if h}
                        continue
                    if v[0] is None:
                        continue
                    out.append(v)
        return header, out
    finally:
        os.unlink(path)


def run():
    raw = L.download(URL)
    header, rows = _read(raw)
    idx = {k: header[v] for k, v in COLS.items()}
    ic, ir = header["Comuna del domicilio o casa matriz"], header["Región del domicilio o casa matriz"]
    series = {k: [] for k in COLS}
    unmatched = set()
    base = {}  # (cut, año) -> {empresas, ventas, trabajadores}
    for v in rows:
        name = v[ic]
        if name == "Sin Información":
            continue
        cut = L.cut_from_name(name)
        if not cut:
            unmatched.add(name)
            continue
        year = str(int(v[0]))
        for k, i in idx.items():
            val = v[i]
            if isinstance(val, (int, float)):
                series[k].append(L.comuna_row(cut, year, round(float(val), 2) if k == "ventas" else int(round(val))))
                base.setdefault((cut, year), {})[k] = float(val)
    if unmatched:
        c.record_error(NAME, f"comunas SII sin CUT: {sorted(unmatched)}")

    cite = c.citation(AUTHOR, "Estadísticas de Empresas por comuna (PUB_COMU), años comerciales 2005-2025",
                      "Servicio de Impuestos Internos, " + PAGE)
    defs = [
        ("sii-empresas-comuna", "Número de empresas por comuna", "empresas",
         "Número de empresas (contribuyentes identificados como empresa) con domicilio o casa matriz en la comuna, por año comercial.",
         "empresas", series["empresas"], ""),
        ("sii-trabajadores-dependientes-comuna", "Trabajadores dependientes informados por comuna", "empleo",
         "Número de trabajadores dependientes informados por las empresas con casa matriz en la comuna (declaraciones juradas), por año comercial.",
         "trabajadores", series["trabajadores"], ""),
        ("sii-ventas-comuna", "Ventas anuales de las empresas por comuna", "empresas",
         "Ventas anuales de las empresas con casa matriz en la comuna, en UF, por año comercial.",
         "UF anuales", series["ventas"], ""),
    ]
    derived = []
    for (cut, year), d in base.items():
        if d.get("ventas") is not None and d.get("trabajadores"):
            derived.append(L.comuna_row(cut, year, round(d["ventas"] / d["trabajadores"], 2)))
    defs.append(("sii-ventas-por-trabajador-comuna", "Ventas por trabajador dependiente, por comuna", "empresas",
                 "Derivada: ventas anuales (UF) de las empresas con casa matriz en la comuna dividido por el número de "
                 "trabajadores dependientes informados por esas mismas empresas. Es un indicador grueso de productividad "
                 "aparente: las ventas se asignan a la casa matriz, así que comunas con sedes de grandes empresas "
                 "(p. ej. Santiago, Las Condes) quedan sobredimensionadas.",
                 "UF por trabajador", derived, " Fórmula: ventas / trabajadores dependientes."))
    defs.append(("sii-ventas-por-empresa-comuna", "Ventas promedio por empresa, por comuna", "empresas",
                 "Derivada: ventas anuales (UF) dividido por el número de empresas con casa matriz en la comuna.",
                 "UF por empresa", [L.comuna_row(cut, year, round(d["ventas"] / d["empresas"], 2))
                                     for (cut, year), d in base.items()
                                     if d.get("ventas") is not None and d.get("empresas")], " Fórmula: ventas / empresas."))
    for id_, title, topic, desc, unit, rws, extra in defs:
        try:
            meta = c.make_meta(id_, title, desc, topic, "comuna", "A", unit, AUTHOR, "SII", PAGE, URL, LICENSE, cite,
                               {"comuna_code_system": "CUT-5", "notes": CAVEAT + extra})
            L.save_comunal_dataset(meta, rws)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
