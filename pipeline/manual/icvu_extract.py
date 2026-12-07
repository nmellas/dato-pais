"""Extrae el ICVU (Índice de Calidad de Vida Urbana, CChC + Instituto de Estudios Urbanos UC) de los informes PDF
y escribe pipeline/manual/icvu_comunal.csv, que lee sources/icvu.py.

Uso (una vez por informe nuevo; los PDF no se versionan):
    pdftotext -layout <informe>.pdf <año>.txt        # para cada informe
    python3 pipeline/manual/icvu_extract.py <carpeta con los .txt>

Informes usados (estudiosurbanos.uc.cl): ver SOURCES en sources/icvu.py.
- 2018, 2019 y 2021 publican el puntaje (0-100) por comuna.
- Desde 2022 solo se publica el nivel (Alto, Medio alto, Medio bajo, Bajo). El informe 2022 trae también el nivel
  2021 recalculado en cuatro niveles; el informe 2025 compara 2015 con 2025.
Cada año tiene una tabla distinta, por eso hay un lector por año. Al agregar un informe, añadir su lector y revisar
que reconozca las ~99 comunas (el script avisa las que no encuentra).
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pipeline import lib_comunas as L  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icvu_comunal.csv")
LEV = r"(Alto|Medio[ -][Aa]lto|Medio[ -][Bb]ajo|Bajo)"
NUM = {"bajo": 1, "medio bajo": 2, "medio alto": 3, "alto": 4}
ABBR = {"s. pedro de la paz": "San Pedro de la Paz", "p. aguirre cerda": "Pedro Aguirre Cerda",
        "pta arenas": "Punta Arenas", "pta. arenas": "Punta Arenas", "s. p. de la paz": "San Pedro de la Paz",
        "est. central": "Estación Central", "p. a. cerda": "Pedro Aguirre Cerda",
        # nombres partidos en dos líneas en la tabla 2018
        "cerda": "Pedro Aguirre Cerda", "viejo": "Chillán Viejo"}


def cut(name):
    name = re.sub(r"\s+", " ", name).strip()
    c = L.cut_from_name(ABBR.get(name.lower(), name))
    if not c:  # etiqueta de grupo pegada al nombre («Mejoran Rengo», «ALTO Coyhaique»)
        name = re.sub(r"^(mejoran|mantienen|disminuyen|alto|medio|bajo|nivel)\s+", "", name, flags=re.I)
        c = L.cut_from_name(ABBR.get(name.lower(), name))
    return c


def lev(s):
    return NUM[s.lower().replace("-", " ")]


def lines(d, y):
    grp = r"^(\s*)(MEJORAN|MANTIENEN|DISMINUYEN|\(\*\))(\s{2,})"
    return [re.sub(grp, lambda m: " " * len(m.group(0)), l)
            for l in open(os.path.join(d, f"{y}.txt"), encoding="utf-8").read().splitlines()]


def num(s):
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)


def name_in(text):
    """Nombre de comuna al inicio de «Comuna Región…» aunque los separe un solo espacio (prefijo más largo que calce)."""
    w = re.sub(r"^(ALTO|MEDIO|BAJO|NIVEL)\s+", "", text.strip()).split()
    for k in range(len(w), 0, -1):
        if cut(" ".join(w[:k])):
            return " ".join(w[:k])


def scores(y, pat):
    out = {}
    for l in lines(d_, y):
        m = re.match(pat, l)
        if m and (n := name_in(m.group(1))):
            out[n] = num(m.group(2).split()[-1])
    return out


NUMS = r"((?:\s+\d{1,3}(?:,\d{1,2})?){7})\s*$"


def p2018(d):  # RK  Comuna  POB2017  Región  6 dimensiones  ICVU
    return scores(2018, r"^\s*\d{1,2}\s+(\D+?)\s+\d{1,3}\.\d{3}\s.*?" + NUMS)


def p2019(d):  # RK  Comuna  Región  6 dimensiones  ICVU
    return scores(2019, r"^\s*\d{1,2}\s+(\D+?)" + NUMS)


def p2021(d):  # Comuna  Región  Población  6 dimensiones  ICVU
    return scores(2021, r"^\s*(\D+?)\s\d{1,3}\.\d{3}" + NUMS)


def p2022(d):  # Comuna  Región  Población  Nivel 2021  Nivel 2022
    a, b = {}, {}
    for l in lines(d, 2022):
        m = re.match(rf"^.*?\s{{2,}}([A-ZÁÉÍÓÚÑ][^\d]+?)\s{{2,}}\S.*?\s\d{{1,3}}\.\d{{3}}\s+{LEV}\s+{LEV}\s*$", " " * 5 + l)
        if m:
            a[m.group(1)], b[m.group(1)] = lev(m.group(2)), lev(m.group(3))
    return a, b


def p2023(d):  # tabla por nivel (etiqueta a la izquierda en la primera fila del grupo) y 6 dimensiones
    out, cur = {}, None
    for l in lines(d, 2023):
        m = re.match(rf"^\s+(?:{LEV}\s{{2,}})?([A-ZÁÉÍÓÚÑ][^\d]+?)\s{{2,}}\S+.*?\s\d{{1,3}}\.\d{{3}}((?:\s+{LEV}){{6}})\s*$", l)
        if m:
            if m.group(1):
                cur = lev(m.group(1))
            if cur:
                out[m.group(2)] = cur
    return out


def p2024(d):  # dos listas lado a lado: «Comuna  Región  Tipología» bajo encabezados «Nivel X   Nivel Y»
    out, heads = {}, None
    for l in lines(d, 2024):
        h = [(m.start(), lev(m.group(1))) for m in re.finditer(r"Nivel (Alto|Medio[ -]Alto|Medio[ -]Bajo|Bajo)\b", l)]
        if len(h) == 2:
            heads = h
            continue
        if not heads:
            continue
        segs = [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", l)]
        for j, (_, t) in enumerate(segs):
            if j >= 2 and t in ("Región Metropolitana", "Área metropolitana", "Ciudad intermedia"):
                pos, name = segs[j - 2]
                if cut(name):
                    out.setdefault(name, min(heads, key=lambda x: abs(x[0] - pos))[1])
    return out


def p2025(d):  # Comuna  6 flechas  ICVU 2015  ICVU 2025
    a, b = {}, {}
    for l in lines(d, 2025):
        m = re.match(rf"^.*?\s{{2,}}([A-ZÁÉÍÓÚÑ][^↑↓=\d]+?)\s{{2,}}(?:[↑↓=]\s+){{6}}{LEV}\s+{LEV}\s*$", " " * 5 + l)
        if m:
            a[m.group(1)], b[m.group(1)] = lev(m.group(2)), lev(m.group(3))
    return a, b


# Filas con el nombre partido en varias líneas, leídas a mano del PDF (pdftotext -raw)
FIX = {("puntaje", 2019): {"Independencia": 49.51, "Padre Las Casas": 47.46, "Quinta Normal": 45.93, "Vallenar": 41.06},
       ("puntaje", 2021): {"San Pedro de la Paz": 53.59, "Padre Las Casas": 45.85, "San Fernando": 45.23,
                           "Punta Arenas": 55.09}}
DROP = {("puntaje", 2021): {"O'Higgins", "O´Higgins"}}  # es la región de San Fernando (nombre partido), no la comuna


def main(d):
    global d_
    d_ = d
    rows, n22 = [], p2022(d)
    n25 = p2025(d)
    data = [("puntaje", 2018, p2018(d)), ("puntaje", 2019, p2019(d)), ("puntaje", 2021, p2021(d)),
            ("nivel", 2015, n25[0]), ("nivel", 2021, n22[0]), ("nivel", 2022, n22[1]),
            ("nivel", 2023, p2023(d)), ("nivel", 2024, p2024(d)), ("nivel", 2025, n25[1])]
    for kind, year, vals in data:
        ok = {}
        vals = {k: v for k, v in vals.items() if k not in DROP.get((kind, year), ())} | FIX.get((kind, year), {})
        for name, v in vals.items():
            c = cut(name)
            if c:
                ok[c] = v
            else:
                print(f"  {kind} {year}: no reconozco «{name}»")
        print(f"{kind} {year}: {len(ok)} comunas")
        rows += [(kind, year, c, v) for c, v in sorted(ok.items())]
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        f.write("# ICVU por comuna. puntaje: 0-100. nivel: 1=Bajo, 2=Medio bajo, 3=Medio alto, 4=Alto. "
                "Generado por icvu_extract.py; correcciones a mano se anotan aquí.\n")
        w = csv.writer(f)
        w.writerow(["indicador", "year", "comuna_code", "value"])
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
