"""HTTP binario/POST reutilizando el contexto TLS verificado de common (no modifica common)."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import common as c

BROWSER_UA = "Mozilla/5.0 (compatible; datos-economicos-chile/0.1)"


def fetch(url, data=None, headers=None, retries=3, timeout=120, ua=None):
    """GET (o POST si data es dict/bytes). Devuelve bytes."""
    hdr = {"User-Agent": ua or c.USER_AGENT, "Accept": "*/*"}
    hdr.update(headers or {})
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    url = urllib.parse.quote(url, safe=":/?&=%#+,;@()[]!$*~'")
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout, context=c._ssl_context()) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:
            last = e
        if attempt < retries:
            time.sleep(2.0 * attempt)
    raise RuntimeError(f"fetch falló ({last}) para {c.safe_url(url)}")


def fetch_text(url, encoding="utf-8", **kw):
    return fetch(url, **kw).decode(encoding, errors="replace")


def fetch_json(url, **kw):
    return json.loads(fetch(url, **kw))
