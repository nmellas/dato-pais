"""Utilidades para el sitio del INE (Sitefinity): listado de archivos descargables por página.

Cada página de estadística tiene un widget que consulta, por POST,
<página>/hijosCarpeta/ y <página>/getArchivos/ con el id de carpeta (GUID).
Se descubre así la URL de cada planilla (estable por nombre, pero se raspa por si cambia)."""
import re
from . import lib_http as h

BASE = "https://www.ine.gob.cl"


def page_url(path):
    return path if path.startswith("http") else f"{BASE}/estadisticas-por-tema/{path.strip('/')}"


def top_folders(page):
    """{titulo: id} de las carpetas raíz del widget (CUADROS ESTADÍSTICOS, etc.)."""
    html = h.fetch_text(page_url(page), ua=h.BROWSER_UA)
    out = {}
    for m in re.finditer(r'data-folder="([0-9a-f-]{36})"[^>]*>(.*?)</div>', html, re.S):
        out[re.sub(r"<[^>]+>", "", m.group(2)).strip()] = m.group(1)
    return out


def children(page, folder_id):
    d = h.fetch_json(page_url(page) + "/hijosCarpeta/", data={"idFolder": folder_id}, ua=h.BROWSER_UA)
    return d.get("folder") or []


def files(page, folder_id):
    d = h.fetch_json(page_url(page) + "/getArchivos/", data={"idFolder": folder_id}, ua=h.BROWSER_UA)
    return d.get("documento") or []


def walk(page, folder_id, path=()):
    """Recorre carpetas; entrega (ruta_de_titulos, documento)."""
    kids = children(page, folder_id)
    if not kids:
        for d in files(page, folder_id):
            yield path, d
        return
    for k in kids:
        yield from walk(page, k["Id"], path + (k["Titulo"],))


def find_files(page, root_title_re, folder_re=None, file_re=None):
    """Busca documentos bajo la carpeta raíz cuyo título calce root_title_re; filtra por
    regex sobre el título de la subcarpeta final y sobre el nombre/URL del archivo."""
    roots = top_folders(page)
    res = []
    for title, fid in roots.items():
        if not re.search(root_title_re, title, re.I):
            continue
        for path, d in walk(page, fid):
            if folder_re and not re.search(folder_re, " / ".join(path), re.I):
                continue
            if file_re and not re.search(file_re, d["Url"] + " " + (d.get("Titulo") or ""), re.I):
                continue
            res.append((path, d))
    return res


def clean_url(u):
    u = u.replace("http://", "https://")
    return u.split("?")[0]


def download(url):
    return h.fetch(clean_url(url), ua=h.BROWSER_UA, timeout=180)
