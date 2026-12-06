#!/usr/bin/env python3
"""Ejecuta todos los conectores y regenera catalog.json. Un conector que falla no detiene al resto."""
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
    c.rebuild_catalog()
    if c.ERRORS:
        c.log(f"\nResumen: {len(c.ERRORS)} error(es)")
        for s, m in c.ERRORS:
            c.log(f"  - {s}: {m.splitlines()[0][:200]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
