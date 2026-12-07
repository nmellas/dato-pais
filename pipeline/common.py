"""Utilidades comunes: HTTP, escritores del contrato de datos y catálogo."""
import csv
import datetime
import json
import os
import sys
import math
import ssl
import time
import urllib.error
import urllib.request

USER_AGENT = "datos-economicos-chile/0.1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "web", "public", "data")
SERIES_DIR = os.path.join(DATA_DIR, "series")
CATALOG_PATH = os.path.join(DATA_DIR, "catalog.json")

TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

REGIONS = {
    "01": "Tarapacá", "02": "Antofagasta", "03": "Atacama", "04": "Coquimbo",
    "05": "Valparaíso", "06": "Libertador General Bernardo O'Higgins",
    "07": "Maule", "08": "Biobío", "09": "La Araucanía", "10": "Los Lagos",
    "11": "Aysén del General Carlos Ibáñez del Campo",
    "12": "Magallanes y de la Antártica Chilena",
    "13": "Metropolitana de Santiago", "14": "Los Ríos",
    "15": "Arica y Parinacota", "16": "Ñuble",
}

ERRORS = []  # (fuente, mensaje)


_CTX = []


def _ssl_context():
    if not _CTX:
        _CTX.append(_build_ctx())
    return _CTX[0]


def _build_ctx():
    """Contexto TLS verificado. Algunos Python de macOS no traen CA: se usa el bundle del sistema."""
    if sys.platform == "darwin":
        try:
            return _macos_roots_context()
        except Exception:
            pass
    ctx = ssl.create_default_context()
    if not ctx.cert_store_stats().get("x509_ca") and not ctx.cert_store_stats().get("x509"):
        for ca in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
            if os.path.exists(ca):
                return ssl.create_default_context(cafile=ca)
    return ctx


def _macos_roots_context():
    """Solo macOS: carga las raíces del llavero del sistema (el bundle /etc/ssl/cert.pem puede
    ser antiguo). Sigue verificando certificados; no desactiva TLS."""
    import subprocess
    pem = subprocess.run(["security", "export", "-t", "certs", "-f", "pemseq", "-k",
                          "/System/Library/Keychains/SystemRootCertificates.keychain"],
                         capture_output=True, text=True, timeout=30, check=True).stdout
    ctx = ssl.create_default_context()
    ctx.load_verify_locations(cadata=pem)
    return ctx


def log(msg):
    print(msg, file=sys.stderr if msg.startswith(("ERROR", "AVISO")) else sys.stdout, flush=True)


def record_error(source, msg):
    ERRORS.append((source, msg))
    log(f"ERROR [{source}] {msg}")


def http_get(url, headers=None, retries=3, timeout=60, encoding="utf-8", backoff=2.0):
    """GET con reintentos. Devuelve texto decodificado."""
    hdr = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    hdr.update(headers or {})
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as r:
                return r.read().decode(encoding)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404):  # reintentar no sirve
                break
        except Exception as e:  # red, timeout, etc.
            last = e
        if attempt < retries:
            time.sleep(backoff * attempt)
    raise RuntimeError(f"GET falló ({last}) para {safe_url(url)}")


def safe_url(url):
    """Quita credenciales de una URL (user/pass/apikey)."""
    import urllib.parse as up
    p = up.urlsplit(url)
    q = [(k, v) for k, v in up.parse_qsl(p.query) if k.lower() not in ("user", "pass", "apikey", "password")]
    return up.urlunsplit((p.scheme, p.netloc, p.path, up.urlencode(q, safe="+,:"), ""))


def http_json(url, **kw):
    return json.loads(http_get(url, **kw))


def citation(author, title, source_detail, year=None):
    year = year or TODAY[:4]
    return f"{author} ({year}). {title}. {source_detail}. Consultado el {TODAY}."


def make_meta(id, title, description, topic, geo_level, frequency, unit, source,
              source_short, source_url, api_url, license, cite, extra=None):
    meta = {
        "id": id, "title": title, "description": description, "topic": topic,
        "geo_level": geo_level, "frequency": frequency, "unit": unit,
        "source": source, "source_short": source_short,
        "source_url": source_url, "api_url": safe_url(api_url),
        "license": license, "citation": cite,
        "last_observation": None, "updated": TODAY,
        "files": {"json": f"series/{id}.json", "csv": f"series/{id}.csv"},
    }
    if extra:
        meta.update(extra)
    return meta


def _sort_key(r):
    return (r.get("region_code", ""), r["date"])


def save_dataset(meta, rows):
    """Escribe series/<id>.json y .csv según el contrato. Lanza error si no hay datos."""
    rows = [r for r in rows if r.get("value") is not None and not (isinstance(r["value"], float) and not math.isfinite(r["value"]))]
    if not rows:
        raise ValueError(f"{meta['id']}: sin observaciones")
    rows.sort(key=_sort_key)
    regional = meta["geo_level"] != "pais"
    meta = dict(meta)
    meta["last_observation"] = max(r["date"] for r in rows)
    os.makedirs(SERIES_DIR, exist_ok=True)
    cols = ["date", "value"] + (["region_code", "region"] if regional else [])
    out = []
    for r in rows:
        o = {"date": r["date"], "value": r["value"]}
        if regional:
            o["region_code"] = r["region_code"]
            o["region"] = r.get("region") or REGIONS.get(r["region_code"], "")
        out.append(o)
    base = os.path.join(DATA_DIR, meta["files"]["json"])
    _atomic_write(base, json.dumps({"meta": meta, "data": out}, ensure_ascii=False, indent=1, allow_nan=False) + "\n")
    with open(os.path.join(DATA_DIR, meta["files"]["csv"]) + ".tmp", "w", encoding="utf-8-sig", newline="") as f:
        f.write(f"# fuente: {meta['source']} ({meta['source_url']})\n")
        f.write(f"# cita: {meta['citation']}\n")
        f.write(f"# licencia: {meta['license']}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for o in out:
            w.writerow([o[c] for c in cols])
    os.replace(os.path.join(DATA_DIR, meta["files"]["csv"]) + ".tmp", os.path.join(DATA_DIR, meta["files"]["csv"]))
    log(f"OK {meta['id']}: {len(out)} obs, última {meta['last_observation']}")
    return meta


def _atomic_write(path, text):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def rebuild_catalog():
    """Regenera catalog.json a partir de las metas de todos los series/*.json."""
    datasets = []
    for fn in sorted(os.listdir(SERIES_DIR)) if os.path.isdir(SERIES_DIR) else []:
        if not fn.endswith(".json") or " " in fn:  # " 2.json": copias de conflicto de iCloud/macOS
            continue
        try:
            with open(os.path.join(SERIES_DIR, fn), encoding="utf-8") as f:
                datasets.append(json.load(f)["meta"])
        except Exception as e:
            record_error("catalogo", f"{fn} ilegible: {e}")
    gen = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _atomic_write(CATALOG_PATH, json.dumps({"generated": gen, "datasets": datasets}, ensure_ascii=False, indent=1) + "\n")
    log(f"catalog.json: {len(datasets)} datasets")
    return datasets


# Países para comparar con Chile (Banco Mundial y FMI). g = grupo: latam u ocde.
COMPARE_COUNTRIES = {
    "ARG": ("Argentina", "latam"), "BOL": ("Bolivia", "latam"), "BRA": ("Brasil", "latam"), "COL": ("Colombia", "latam"),
    "CRI": ("Costa Rica", "latam"), "ECU": ("Ecuador", "latam"), "MEX": ("México", "latam"), "PAN": ("Panamá", "latam"),
    "PER": ("Perú", "latam"), "PRY": ("Paraguay", "latam"), "URY": ("Uruguay", "latam"), "DOM": ("República Dominicana", "latam"),
    "USA": ("Estados Unidos", "ocde"), "CAN": ("Canadá", "ocde"), "ESP": ("España", "ocde"), "PRT": ("Portugal", "ocde"),
    "FRA": ("Francia", "ocde"), "DEU": ("Alemania", "ocde"), "ITA": ("Italia", "ocde"), "GBR": ("Reino Unido", "ocde"),
    "NOR": ("Noruega", "ocde"), "SWE": ("Suecia", "ocde"), "NLD": ("Países Bajos", "ocde"), "AUS": ("Australia", "ocde"),
    "NZL": ("Nueva Zelanda", "ocde"), "JPN": ("Japón", "ocde"), "KOR": ("Corea del Sur", "ocde"), "POL": ("Polonia", "ocde"),
}


def compare_paises(obs_by_iso):
    """{iso3: [(fecha, valor)]} -> {iso3: {"n": nombre, "g": grupo, "s": [{date, value}]}} solo con países con datos."""
    out = {}
    for iso, (name, grp) in COMPARE_COUNTRIES.items():
        rows = sorted(({"date": str(d), "value": v} for d, v in obs_by_iso.get(iso, []) if v is not None), key=lambda r: r["date"])
        if rows:
            out[iso] = {"n": name, "g": grp, "s": rows}
    return out
