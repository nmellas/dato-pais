"""Extrae de la Base de Datos de Mortalidad de la OMS (WHO Mortality Database, archivos «raw data») las muertes de
Chile por causa externa y escribe pipeline/manual/homicidios_oms.csv, que lee sources/homicidios.py.

Uso (cuando la OMS publique años nuevos; ~90 MB):
    1. Descargar y descomprimir los archivos Morticd08, Morticd9 y Morticd10_part* desde
       https://www.who.int/data/data-collection-tools/who-mortality-database
    2. python3 pipeline/manual/homicidios_oms_extract.py <carpeta con los archivos descomprimidos>

Grupos por revisión de la CIE (lista con que Chile reporta a la OMS):
                     homicidio (H)      intención no determinada (U)  suicidio (S)   accidentes (A)
  CIE-8 (08A)        A148 E960-E978     A149 E980-E989                A147           A138-A146
  CIE-9 (09A)        B55  E960-E969     B560 E980-E989                B54            B47-B53
  CIE-10 (104)       X85-Y09            Y10-Y34                       X60-X84        V01-X59
Se omite 1955-1967 (CIE-7): la lista 07A no separa la intención no determinada y sus cifras saltan de un año a otro.
"""
import csv
import glob
import os
import re
import sys
from collections import defaultdict

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "homicidios_oms.csv")
CHILE = "2120"
ACC08 = {f"A{i}" for i in range(138, 147)}
ACC09 = {f"B{i}" for i in range(47, 54)}


def group(lst, cause):
    if lst == "08A":
        return {"A148": "H", "A149": "U", "A147": "S"}.get(cause) or ("A" if cause in ACC08 else None)
    if lst == "09A":
        return {"B55": "H", "B560": "U", "B54": "S"}.get(cause) or ("A" if cause in ACC09 else None)
    if lst in ("103", "104"):
        k = cause[:3]
        if re.match(r"X8[5-9]|X9\d|Y0\d", k):
            return "H"
        if re.match(r"Y[12]\d|Y3[0-4]", k):
            return "U"
        if re.match(r"X[67]\d|X8[0-4]", k):
            return "S"
        if re.match(r"V\d\d|W\d\d|X[0-5]\d", k):
            return "A"
    return None


def main(folder):
    t = defaultdict(lambda: defaultdict(int))
    for f in glob.glob(os.path.join(folder, "Morticd*")):
        with open(f, encoding="latin-1", newline="") as fh:
            for r in csv.DictReader(fh):
                if r["Country"] != CHILE or r["Admin1"] or r["SubDiv"] or r["Sex"] not in ("1", "2", "9"):
                    continue
                g = group(r["List"], r["Cause"])
                if g:
                    t[int(r["Year"])][g] += int(r["Deaths1"] or 0)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write("# Muertes de Chile por causa externa, WHO Mortality Database (todas las edades, ambos sexos). "
                 "Generado por homicidios_oms_extract.py.\n")
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["year", "homicidio", "indeterminada", "suicidio", "accidentes"])
        for y in sorted(t):
            if y >= 1968:
                d = t[y]
                w.writerow([y, d["H"], d["U"], d["S"], d["A"]])
    print(f"{OUT}: {len([y for y in t if y >= 1968])} años ({min(t)}-{max(t)})")


if __name__ == "__main__":
    main(sys.argv[1])
