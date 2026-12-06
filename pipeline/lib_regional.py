"""Helpers para conectores regionales: normalización de nombres de región, CKAN de datos.gob.cl y números."""
import json
import unicodedata
import urllib.parse
from . import common as c

CKAN = "https://datos.gob.cl/api/3/action/package_show?id="

# (fragmento normalizado, código CUT). El orden importa: "los lagos" antes de "lagos", etc.
_KEYS = [
    ("arica", "15"), ("tarapaca", "01"), ("antofagasta", "02"), ("atacama", "03"), ("coquimbo", "04"),
    ("valparaiso", "05"), ("higgins", "06"), ("maule", "07"), ("nuble", "16"), ("bio", "08"),
    ("araucania", "09"), ("los lagos", "10"), ("los rios", "14"), ("aysen", "11"), ("aisen", "11"),
    ("magallanes", "12"), ("metropolitana", "13"),
]


def _norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower().strip()


def region_code(name):
    """Código CUT de 2 dígitos a partir del nombre (con o sin 'Región de'); None si no es una región."""
    n = _norm(name).replace("’", "'")
    for frag, code in _KEYS:
        if frag in n:
            return code
    return None


def parse_num(s):
    """Número con coma decimal y punto de miles (formato CNE) o con punto decimal. None si vacío."""
    s = (s or "").strip()
    if s in ("", "-", "NA", "s/i"):
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def ckan_package(name):
    """Metadatos CKAN de datos.gob.cl: dict con 'title', 'metadata_modified', 'license_title', 'resources'."""
    return json.loads(c.http_get(CKAN + urllib.parse.quote(name), timeout=60))["result"]


def ckan_resource_url(pkg, fmt, name_contains=""):
    for r in pkg["resources"]:
        if r["format"].lower() == fmt and name_contains.lower() in (r["name"] or "").lower():
            return r["url"]
    raise RuntimeError(f"{pkg['title']}: sin recurso {fmt} '{name_contains}'")
