"""Calendario de publicaciones: agenda oficial del INE (mes en curso, desde su página) y fechas del Banco Central
calculadas con su regla publicada (Imacec: primer día hábil del mes; Cuentas Nacionales trimestrales: 18 de marzo,
mayo, agosto y noviembre o el día hábil siguiente). Escribe web/public/data/calendario.json; no crea series."""
import datetime
import html
import json
import os
import re

from .. import common as c

NAME = "calendario"
INE_URL = "https://www.ine.gob.cl/inicio/agendaestadistica"
BCCH_URL = "https://www.bcentral.cl/calendario-estadistico"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
# Feriados fijos de Chile (los móviles —Semana Santa, San Pedro y San Pablo, etc.— no se incluyen: por eso las fechas del BCCh son estimadas)
FERIADOS = {(1, 1), (5, 1), (5, 21), (6, 20), (7, 16), (8, 15), (9, 18), (9, 19), (10, 12), (10, 31), (11, 1), (12, 8), (12, 25)}
# Publicación → serie de Dato País relacionada
LINKS = [
    (r"Precios al Consumidor", "ipc-general-variacion-12m"),
    (r"Empleo Nacional", "ene-desocupacion-nacional"),
    (r"Estad[íi]sticas Vitales", "vitales-nacimientos-comuna"),
    (r"Producci[óo]n Industrial", None),
    (r"Imacec", "bcch-imacec"),
    (r"Cuentas Nacionales", "bcch-pib-real-desest"),
]


def _habil(d):
    return d.weekday() < 5 and (d.month, d.day) not in FERIADOS


def _siguiente_habil(d):
    while not _habil(d):
        d += datetime.timedelta(days=1)
    return d


def _ine(today):
    h = c.http_get(INE_URL)
    out = []
    for blk in re.findall(r'<div class="cuadroMes">(.*?)(?=<div class="cuadroMes">|<div class="sfContentBlock|$)', h, re.S):
        m = re.search(r'tituloMesEaV2">\s*([^<]+?)\s*<', blk)
        if not m or m.group(1).strip().lower() not in MESES:
            continue
        mes = MESES.index(m.group(1).strip().lower()) + 1
        for dia, hora, tit in re.findall(r'diaea2">.*?(\d{1,2})\s*</span>.*?horaea2">.*?(\d{1,2}:\d{2})\s*</span>.*?tituloea2">(.*?)</span>', blk, re.S):
            tit = html.unescape(re.sub(r"<[^>]+>", "", tit)).strip()
            y = re.search(r"(20\d\d)\s*$", tit)
            year = today.year if not y or int(y.group(1)) <= today.year else int(y.group(1))
            if mes == 1 and today.month == 12:  # agenda de enero vista en diciembre
                year = today.year + 1
            out.append({"fecha": f"{year}-{mes:02d}-{int(dia):02d}", "hora": hora, "titulo": tit, "fuente": "INE", "url": INE_URL, "estimada": False})
    if not out:
        raise RuntimeError("la agenda del INE no trajo publicaciones (¿cambió la página?)")
    return out


def _bcch(today, meses=4):
    out = []
    for k in range(meses + 1):
        y, m = today.year + (today.month - 1 + k) // 12, (today.month - 1 + k) % 12 + 1
        d = _siguiente_habil(datetime.date(y, m, 1))
        pm, py = (m - 3) % 12 + 1, y - (1 if m <= 2 else 0)  # rezago de ~31 días: en el mes m se publica m-2
        out.append({"fecha": d.isoformat(), "hora": "08:30", "titulo": f"Imacec, período {MESES[pm - 1]} {py}", "fuente": "Banco Central", "url": BCCH_URL, "estimada": True})
        if m in (3, 5, 8, 11):
            q = {3: 4, 5: 1, 8: 2, 11: 3}[m]
            out.append({"fecha": _siguiente_habil(datetime.date(y, m, 18)).isoformat(), "hora": "08:30",
                        "titulo": f"Cuentas Nacionales trimestrales, {q}.º trimestre {y - 1 if q == 4 else y}", "fuente": "Banco Central", "url": BCCH_URL, "estimada": True})
    return out


def run():
    today = datetime.date.today()
    items = []
    try:
        items += _ine(today)
    except Exception as e:
        c.record_error(NAME, f"INE: {e}")
    items += _bcch(today)
    for it in items:
        it["serie"] = next((sid for pat, sid in LINKS if re.search(pat, it["titulo"], re.I) and sid), None)
    items = sorted({(i["fecha"], i["titulo"]): i for i in items if i["fecha"] >= (today - datetime.timedelta(days=7)).isoformat()}.values(),
                   key=lambda i: (i["fecha"], i["hora"]))
    path = os.path.join(c.DATA_DIR, "calendario.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"generado": today.isoformat(), "fuentes": {"INE": INE_URL, "Banco Central": BCCH_URL}, "publicaciones": items}, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    c.log(f"calendario: {len(items)} publicaciones")
