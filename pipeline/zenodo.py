"""Archiva la base de datos de Dato País en Zenodo (un DOI por versión y un DOI general que apunta siempre a la última).

Uso:  ZENODO_TOKEN=... python3 pipeline/zenodo.py            (publica en zenodo.org)
      ZENODO_TOKEN=... ZENODO_SANDBOX=1 python3 pipeline/zenodo.py   (prueba en sandbox.zenodo.org)
      python3 pipeline/zenodo.py --solo-zip                    (solo arma el ZIP, sin subir nada)

Solo se suben los datos (CSV de cada serie, catálogo y comparaciones internacionales), nunca el código del sitio.
La primera vez crea el registro; después agrega una versión nueva al mismo registro (lo busca por su título).
El token es personal: se guarda como secret de GitHub (ZENODO_TOKEN), nunca en el repositorio."""
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "web", "public", "data")
TITLE = "Dato País: base de datos de indicadores económicos y sociales de Chile"
API = "https://sandbox.zenodo.org/api" if os.environ.get("ZENODO_SANDBOX") else "https://zenodo.org/api"
VERSION = date.today().strftime("%Y.%m")


def build_zip(path):
    cat = json.load(open(os.path.join(DATA, "catalog.json"), encoding="utf-8"))
    ds = cat["datasets"] if isinstance(cat, dict) else cat
    lic = io.StringIO()
    w = csv.writer(lic)
    w.writerow(["id", "titulo", "nivel", "frecuencia", "unidad", "fuente", "licencia", "cita", "ultima_observacion"])
    for d in sorted(ds, key=lambda x: x["id"]):
        w.writerow([d["id"], d["title"], d.get("geo_level"), d.get("frequency"), d.get("unit"), d.get("source"),
                    d.get("license"), d.get("citation"), d.get("last_observation")])
    leeme = f"""# {TITLE}

Versión {VERSION}. {len(ds)} series. Sitio: https://datopais.cl · Contacto: nmellas@fen.uchile.cl

## Contenido
- `series/<id>.csv`: una serie por archivo. Las primeras líneas, que empiezan con `#`, traen el título, la fuente,
  la licencia y la cita; después vienen las columnas `date,value` y, según el nivel, `region_code,region` o
  `comuna_code,comuna,region_code` (códigos CUT del INE).
- `catalog.json`: metadatos de todas las series (título, descripción, unidad, frecuencia, fuente, licencia, notas).
- `fuentes-y-licencias.csv`: tabla con la fuente, la licencia y la cita de cada serie.
- `compare/<id>.json`: series de otros países y agregados (OCDE, América Latina, mundo) para las series internacionales.

## Licencias
Cada serie conserva la licencia de la institución que la produjo (INE, Banco Central de Chile, Banco Mundial, FMI,
SINIM, etc.), indicada en `fuentes-y-licencias.csv` y en la cabecera de cada CSV. Al usar una serie, cita a la
fuente original y a esta base. Las series calculadas por Dato País (tasas por habitante, agregaciones) lo indican
en sus notas metodológicas.
"""
    n = 0
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("LEEME.md", leeme)
        z.writestr("fuentes-y-licencias.csv", "﻿" + lic.getvalue())
        z.write(os.path.join(DATA, "catalog.json"), "catalog.json")
        for sub, ext in (("series", ".csv"), ("compare", ".json")):
            folder = os.path.join(DATA, sub)
            for f in sorted(os.listdir(folder)):
                if f.endswith(ext) and " 2." not in f:  # ignora copias de conflicto de iCloud
                    z.write(os.path.join(folder, f), f"{sub}/{f}"); n += 1
    return len(ds), n


def metadata(n_series):
    return {"metadata": {
        "upload_type": "dataset",
        "title": TITLE,
        "version": VERSION,
        "publication_date": date.today().isoformat(),
        "creators": [{"name": "Mella, Nicolás"}],
        "description": (f"<p>Base de datos abierta y ordenada de {n_series} series económicas y sociales de Chile (nacionales, "
                        "regionales y comunales), recopiladas desde fuentes oficiales (INE, Banco Central de Chile, Banco Mundial, "
                        "FMI, SINIM, Ministerio de Desarrollo Social, entre otras) y publicadas en "
                        "<a href=\"https://datopais.cl\">datopais.cl</a>.</p><p>Cada serie viene en CSV con su fuente, licencia y "
                        "cita. Cada serie conserva la licencia de la institución que la produjo (ver fuentes-y-licencias.csv). "
                        "Se publica una versión nueva cada mes.</p>"),
        "access_right": "open",
        "license": "other-at",
        "keywords": ["Chile", "economía", "estadísticas", "datos abiertos", "series de tiempo", "regiones", "comunas"],
        "related_identifiers": [{"identifier": "https://datopais.cl", "relation": "isDocumentedBy", "resource_type": "other"}],
        "language": "spa",
    }}


def call(method, url, token, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            txt = r.read().decode()
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Zenodo respondió {e.code} en {method} {url.split('?')[0]}: {e.read().decode()[:800]}")


def main():
    zpath = os.path.join(ROOT, "datopais-datos.zip")
    n_series, n_files = build_zip(zpath)
    print(f"ZIP listo: {n_files} archivos, {os.path.getsize(zpath) / 1e6:.1f} MB")
    if "--solo-zip" in sys.argv:
        return
    token = os.environ.get("ZENODO_TOKEN")
    if not token:
        raise SystemExit("Falta ZENODO_TOKEN")
    mine = call("GET", f"{API}/deposit/depositions?size=100&sort=mostrecent", token)
    prev = [d for d in mine if d.get("title") == TITLE]
    draft = next((d for d in prev if not d.get("submitted")), None)
    published = next((d for d in prev if d.get("submitted")), None)
    if draft:
        dep = draft  # quedó un borrador de una corrida anterior: se reutiliza
    elif published:
        r = call("POST", f"{API}/deposit/depositions/{published['id']}/actions/newversion", token)
        dep = call("GET", r["links"]["latest_draft"], token)
    else:
        dep = call("POST", f"{API}/deposit/depositions", token, {})
    for f in dep.get("files", []):  # la versión nueva hereda los archivos anteriores
        call("DELETE", f"{API}/deposit/depositions/{dep['id']}/files/{f['id']}", token)
    with open(zpath, "rb") as fh:
        call("PUT", f"{dep['links']['bucket']}/datopais-datos-{VERSION}.zip", token, raw=fh.read(), ctype="application/octet-stream")
    call("PUT", f"{API}/deposit/depositions/{dep['id']}", token, metadata(n_series))
    out = call("POST", f"{API}/deposit/depositions/{dep['id']}/actions/publish", token)
    print(f"Publicado: DOI de esta versión {out.get('doi')} · DOI general {out.get('conceptdoi')} · {out['links'].get('html')}")


if __name__ == "__main__":
    main()
