"""Cliente SDMX de la OCDE (agencia OECD.CFE.EDS) con espera entre requests y reintento ante 429."""
import csv
import io
import os
import time
import urllib.error
import urllib.request
from . import common as c

BASE = "https://sdmx.oecd.org/public/rest/data/OECD.CFE.EDS,{flow}/{key}?startPeriod=2000"
AREAS = "+".join(f"CL{i:02d}" for i in range(1, 17))
HDR = {"Accept": "application/vnd.sdmx.data+csv"}
PAUSE = 1.6  # segundos entre requests (límite de la OCDE)
_last = [0.0]


def _get(url, tries=6):
    """GET con pausa mínima entre requests; ante 429 (o desafío de Cloudflare) espera y reintenta."""
    last = None
    for attempt in range(1, tries + 1):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": c.USER_AGENT, **HDR})
            with urllib.request.urlopen(req, timeout=180, context=c._ssl_context()) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                time.sleep(min(int(ra), 120) if ra and ra.isdigit() else 30 * attempt)
            elif e.code == 404:
                raise LookupError("sin datos (404)")
            elif e.code in (400, 401, 403):
                break
            else:
                time.sleep(5 * attempt)
        except Exception as e:
            last = e
            time.sleep(5 * attempt)
    raise RuntimeError(f"GET falló ({last}) para {c.safe_url(url)}")


def flow_rows(flow, ndims, cache_dir=None):
    """Descarga un dataflow completo (Chile, TL2, 16 regiones, desde 2000). Devuelve (url, filas CSV).
    ndims = n.º de dimensiones del DSD (clave A.TL2.<áreas> más ndims-3 comodines)."""
    key = "A.TL2." + AREAS + "." * (ndims - 3)
    url = BASE.format(flow=flow, key=key)
    path = os.path.join(cache_dir, flow.replace("@", "_").replace(",", "_")) if cache_dir else None
    if path and os.path.exists(path):
        text = open(path, encoding="utf-8").read()
    else:
        text = _get(url)
        if path:
            os.makedirs(cache_dir, exist_ok=True)
            open(path, "w", encoding="utf-8").write(text)
    return url, list(csv.DictReader(io.StringIO(text)))
