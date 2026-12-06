"""Lectura de cuadros públicos de la BDE del Banco Central (si3.bcentral.cl) sin credenciales.
Cada cuadro se sirve como página HTML con la grilla completa (tabla #grilla); se lee esa tabla.
No usa la API SieteRestWS (que exige usuario y clave)."""
import html
import re

from . import lib_http as h

BASE = "https://si3.bcentral.cl/Siete/ES/Siete/Cuadro/"


def cuadro_url(path, cuadro):
    return f"{BASE}{path}/{cuadro}/{cuadro}"


def _cells(tr):
    return [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", x))).strip()
            for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]


def fetch_grid(url):
    """Devuelve (filas, unidad) con filas = lista de celdas (primera fila: encabezados)."""
    page = h.fetch_text(url, ua=h.BROWSER_UA, timeout=120)
    i = page.find('id="grilla"')
    if i < 0:
        raise RuntimeError("la página de la BDE no trae la grilla de datos")
    t = page[i:]
    t = t[:t.find("</table>")]
    rows = [_cells(tr) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S | re.I)]
    units = re.findall(r'unidad:\s*"([^"]*)"', page)
    return rows, (units[0] if units else "")
