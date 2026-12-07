#!/usr/bin/env python3
"""Servidor MCP de Dato País (https://datopais.cl): conecta tu asistente de IA (Claude, etc.) a +400 series
económicas de Chile. Solo usa la biblioteca estándar de Python 3.8+. Lee los archivos públicos del sitio; no requiere clave.

Configuración en Claude Desktop / Claude Code (mcpServers):
  {"datopais": {"command": "python3", "args": ["/ruta/a/datopais_mcp.py"]}}
"""
import json, os, ssl, sys, unicodedata, urllib.request

BASE = "https://datopais.cl/data"
_cache = {}


def _ctx():
    """Contexto TLS verificado. Algunos Python de macOS no traen raíces: usa certifi o el bundle del sistema."""
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats()["x509_ca"]:
        return ctx
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    for ca in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
        if os.path.exists(ca):
            return ssl.create_default_context(cafile=ca)
    return ctx


def _get(path):
    if path not in _cache:
        req = urllib.request.Request(f"{BASE}/{path}", headers={"User-Agent": "datopais-mcp/1.0"})
        with urllib.request.urlopen(req, timeout=60, context=_ctx()) as r:
            _cache[path] = json.loads(r.read().decode("utf-8-sig"))
    return _cache[path]


def _norm(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s or "") if unicodedata.category(ch) != "Mn").lower()


def buscar_series(consulta, nivel=None, limite=20):
    words = _norm(consulta).split()
    out = []
    for d in _get("catalog.json")["datasets"]:
        if nivel and d["geo_level"] != nivel:
            continue
        hay = _norm(" ".join([d["id"], d["title"], d.get("description", ""), d["source"], d["topic"]]))
        score = sum(hay.count(w) for w in words) + sum(5 for w in words if w in _norm(d["title"]))
        if words and all(w in hay for w in words):
            out.append((score, d))
    out.sort(key=lambda x: -x[0])
    return [{k: d.get(k) for k in ("id", "title", "geo_level", "frequency", "unit", "source", "last_observation")} for _, d in out[:limite]]


def describir_serie(id):
    return next((d for d in _get("catalog.json")["datasets"] if d["id"] == id), {"error": f"no existe la serie {id}"})


def obtener_serie(id, desde=None, hasta=None, region=None, comuna=None, max_filas=2000):
    s = _get(f"series/{id}.json")
    rows = s["data"]
    if desde:
        rows = [r for r in rows if str(r["date"]) >= desde]
    if hasta:
        rows = [r for r in rows if str(r["date"]) <= hasta]
    if region:
        rows = [r for r in rows if region in (r.get("region_code"), r.get("region"))]
    if comuna:
        rows = [r for r in rows if comuna in (r.get("comuna_code"), r.get("comuna"))]
    meta = s.get("meta", describir_serie(id))
    res = {"id": id, "title": meta.get("title"), "unit": meta.get("unit"), "citation": meta.get("citation"),
           "license": meta.get("license"), "filas": len(rows), "data": rows[-max_filas:]}
    if len(rows) > max_filas:
        res["aviso"] = f"se devolvieron las últimas {max_filas} filas; usa desde/hasta para acotar"
    return res


TOOLS = {
    "buscar_series": (buscar_series, "Busca series de Dato País por palabras (ej. 'desempleo', 'imacec', 'pobreza comuna'). nivel opcional: pais, region o comuna.",
                      {"consulta": {"type": "string"}, "nivel": {"type": "string", "enum": ["pais", "region", "comuna"]}, "limite": {"type": "integer"}}, ["consulta"]),
    "describir_serie": (describir_serie, "Metadatos completos de una serie: fuente, unidad, notas metodológicas, licencia y cita.",
                        {"id": {"type": "string"}}, ["id"]),
    "obtener_serie": (obtener_serie, "Observaciones de una serie, con filtros opcionales de fecha (desde/hasta en el formato de la serie: AAAA, AAAA-MM, AAAA-Qn o AAAA-MM-DD), región (código 01-16 o nombre) o comuna (código CUT o nombre).",
                      {"id": {"type": "string"}, "desde": {"type": "string"}, "hasta": {"type": "string"}, "region": {"type": "string"},
                       "comuna": {"type": "string"}, "max_filas": {"type": "integer"}}, ["id"]),
}


def handle(msg):
    m, mid = msg.get("method"), msg.get("id")
    if m == "initialize":
        res = {"protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
               "serverInfo": {"name": "datopais", "version": "1.0"},
               "instructions": "Datos de Chile desde fuentes oficiales. Busca con buscar_series, luego obtener_serie. Cita siempre el campo citation."}
    elif m == "tools/list":
        res = {"tools": [{"name": n, "description": t[1], "inputSchema": {"type": "object", "properties": t[2], "required": t[3]}} for n, t in TOOLS.items()]}
    elif m == "tools/call":
        p = msg["params"]
        try:
            out = TOOLS[p["name"]][0](**(p.get("arguments") or {}))
            res = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
        except Exception as e:
            res = {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True}
    elif m == "ping":
        res = {}
    elif mid is None:
        return None  # notificación
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"método no soportado: {m}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            r = handle(json.loads(line))
            if r is not None:
                sys.stdout.write(json.dumps(r, ensure_ascii=False) + "\n")
                sys.stdout.flush()
