#!/usr/bin/env python3
"""Ejecuta todos los conectores y regenera catalog.json. Un conector que falla no detiene al resto."""
import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import common as c  # noqa: E402
import importlib  # noqa: E402
import pkgutil  # noqa: E402
from pipeline import sources as _pkg  # noqa: E402

# Descubre automáticamente cada módulo de pipeline/sources/ que exponga NAME y run().
# Uso: python3 pipeline/run.py [nombre_modulo ...] para correr solo algunos.
SOURCES = []
for _m in sorted(pkgutil.iter_modules(_pkg.__path__), key=lambda m: m.name):
    if _m.name.startswith("_"):
        continue
    _mod = importlib.import_module(f"pipeline.sources.{_m.name}")
    if hasattr(_mod, "run") and hasattr(_mod, "NAME"):
        SOURCES.append(_mod)


# Licencias verificadas en los términos oficiales de cada fuente (2026-12-06). Reemplazan el texto del conector.
LICENSES = {
    "INE": ("CC BY-SA 4.0 (licencia de datos abiertos del INE: https://www.ine.gob.cl/terminos-de-uso-y-licencia-de-datos-abiertos ; "
            "https://creativecommons.org/licenses/by-sa/4.0/deed.es). Si Dato País transformó los datos (ver notas), la serie "
            "derivada se distribuye bajo la misma licencia. Dato País no está afiliado al INE ni cuenta con su respaldo."),
    "BCCh": ("Información propiedad del Banco Central de Chile. Sus términos permiten consultar, reproducir, difundir, publicar o "
             "adaptar la información de la BDE mencionando que es propiedad del Banco; cualquier adaptación es propiedad y "
             "responsabilidad exclusiva de Dato País (https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/terminos_condiciones.html)."),
    "FMI": ("Términos del FMI para datos estadísticos: se permite descargar, copiar, adaptar, publicar y distribuir con atribución "
            "(«Fuente: Fondo Monetario Internacional» y la base de datos indicada en la cita); el reuso comercial requiere permiso "
            "del FMI (https://www.imf.org/en/About/copyright-and-terms)."),
    "CEPAL": ("Datos de CEPALSTAT, Comisión Económica para América Latina y el Caribe (CEPAL), Naciones Unidas. Se reproducen con "
              "cita de la fuente y sin fines comerciales; la CEPAL conserva la propiedad intelectual. Condiciones: "
              "https://www.cepal.org/es/terminos-condiciones-uso-sitio-web-la-cepal-usuario (consultas: cepalstat@cepal.org)."),
    "Ministerio de Minería": ("Open Data Commons Open Database License (ODbL 1.0), según datos.gob.cl: se permite reutilizar con "
                              "atribución; las bases derivadas deben compartirse bajo la misma licencia (https://opendatacommons.org/licenses/odbl/1-0/)."),
}


def apply_licenses():
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "public", "data", "series")
    for f in os.listdir(base):
        if not f.endswith(".json"):
            continue
        p = os.path.join(base, f)
        doc = json.load(open(p, encoding="utf-8"))
        lic = LICENSES.get(doc["meta"].get("source_short") or doc["meta"].get("source"))
        if not lic or doc["meta"].get("license") == lic:
            continue
        doc["meta"]["license"] = lic
        json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        csvp = p[:-5] + ".csv"
        if os.path.exists(csvp):
            lines = open(csvp, encoding="utf-8-sig").read().split("\n")
            lines = [("# licencia: " + lic) if ln.startswith("# licencia:") else ln for ln in lines]
            open(csvp, "w", encoding="utf-8-sig").write("\n".join(lines))


def apply_overrides():
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overrides.json")
    series = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "public", "data", "series")
    for id_, o in json.load(open(path, encoding="utf-8")).items():
        f = os.path.join(series, f"{id_}.json")
        if id_.startswith("_") or not os.path.exists(f):
            continue
        doc = json.load(open(f, encoding="utf-8"))
        m = doc["meta"]
        if o.get("title"):
            m["title"] = o["title"]
        if o.get("note") and o["note"] not in (m.get("notes") or ""):
            m["notes"] = ((m.get("notes") or "") + " " + o["note"]).strip()
        json.dump(doc, open(f, "w", encoding="utf-8"), ensure_ascii=False)


def load_env():
    """Lee credenciales locales desde .env (ignorado por git) sin sobrescribir variables ya definidas."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    load_env()
    only = set(sys.argv[1:])
    for mod in SOURCES:
        if only and mod.__name__.rsplit(".", 1)[-1] not in only:
            continue
        c.log(f"== {mod.NAME}")
        try:
            mod.run()
        except Exception:
            c.record_error(mod.NAME, traceback.format_exc(limit=3))
    apply_overrides()
    apply_licenses()
    c.rebuild_catalog()
    if c.ERRORS:
        c.log(f"\nResumen: {len(c.ERRORS)} error(es)")
        for s, m in c.ERRORS:
            c.log(f"  - {s}: {m.splitlines()[0][:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
