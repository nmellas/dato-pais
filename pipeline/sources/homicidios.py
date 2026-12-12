"""Homicidios en Chile: serie larga desde estadísticas vitales (OMS, 1968-hoy) y cifra oficial reciente (Fiscalía).

1) Estadísticas vitales: muertes por agresión según la Base de Datos de Mortalidad de la OMS, que recibe los datos de
   defunciones del DEIS/INE. Valores en pipeline/manual/homicidios_oms.csv (ver manual/homicidios_oms_extract.py).
   - Tasa bruta: muertes por agresión por 100 mil habitantes.
   - Tasa ajustada (estimación de Dato País): suma a los homicidios una parte de las muertes de intención no determinada,
     proporcional al peso de los homicidios entre las muertes externas de intención conocida (homicidio, suicidio y
     accidentes) de ese año. Es la redistribución proporcional que usan la OMS y el IHME, y corrige el quiebre de 2000,
     cuando Chile dejó de usar masivamente la categoría «intención no determinada».
   Población: Banco Mundial (serie poblacion-total-bm del sitio), la misma para todos los años.
2) Fiscalía (Centro para la Prevención de Homicidios y Delitos Violentos): víctimas de homicidios consumados y tasa,
   nacional y regional, 2018-hoy, en pipeline/manual/homicidios_fiscalia.csv."""
import csv
import json
import os
from .. import common as c
from .. import lib_regional as R

NAME = "homicidios"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OMS = os.path.join(HERE, "manual", "homicidios_oms.csv")
FISC = os.path.join(HERE, "manual", "homicidios_fiscalia.csv")
POP = os.path.join(c.SERIES_DIR, "poblacion-total-bm.json")
WHO_PAGE = "https://www.who.int/data/data-collection-tools/who-mortality-database"
FISC_PAGE = "https://www.fiscaliadechile.cl/persecucion-penal/estadisticas"
FISC_PDF = ("https://www.fiscaliadechile.cl/sites/default/files/2026-03/"
            "Informe%20de%20vi%CC%81ctimas%20de%20homicidios%20consumados%202025_VF.pdf")
GAP_NOTE = ("Las estadísticas vitales registran menos homicidios que la Fiscalía en los años en que ambas existen "
            "(2018: 472 muertes por agresión frente a 845 víctimas de homicidio consumado; 2022: 807 frente a 1.330), porque "
            "parte de las muertes violentas en investigación queda codificada con otras causas. Sirven para ver la tendencia "
            "de largo plazo, no el nivel exacto; para 2018 en adelante, usar la serie de la Fiscalía. ")


def _rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def run():
    pop = {r["date"]: r["value"] for r in json.load(open(POP, encoding="utf-8"))["data"]}
    raw, adj, und = [], [], []
    for r in _rows(OMS):
        p = pop.get(r["year"])
        if not p:
            continue
        H, U, S, A = (int(r[k]) for k in ("homicidio", "indeterminada", "suicidio", "accidentes"))
        raw.append({"date": r["year"], "value": round(H / p * 1e5, 2)})
        adj.append({"date": r["year"], "value": round((H + U * H / (H + S + A)) / p * 1e5, 2)})
        und.append({"date": r["year"], "value": round(U / p * 1e5, 2)})
    who_lic = "WHO Mortality Database: uso no comercial citando la fuente (términos de la OMS)"
    who_cite = c.citation("Organización Mundial de la Salud", "WHO Mortality Database, archivos de datos brutos", WHO_PAGE)
    icd = ("Códigos: CIE-8 A148 (1968-1979, incluye intervención legal), CIE-9 B55/E960-E969 (1980-1996) y CIE-10 X85-Y09 "
           "(1997 en adelante). Se omite 1955-1967 (CIE-7) porque no separa la intención no determinada y sus cifras saltan "
           "entre años. Las cifras de 1973 incluyen muertes asociadas al golpe de Estado registradas como agresión. ")
    defs = [
        ("homicidios-tasa-oms", "Tasa de homicidios según estadísticas vitales (OMS)", raw,
         "Muertes por agresión (homicidios) por cada 100 mil habitantes, según los certificados de defunción que Chile "
         "reporta a la Organización Mundial de la Salud.",
         icd + "Antes de 2000 miles de muertes violentas se clasificaban como de intención no determinada, lo que produce un "
         "quiebre en 2000: para comparar entre décadas usar la tasa ajustada. " + GAP_NOTE),
        ("homicidios-tasa-ajustada", "Tasa de homicidios ajustada por muertes de intención no determinada (estimación Dato País)", adj,
         "Tasa de homicidios por 100 mil habitantes que reparte las muertes de intención no determinada entre homicidios, "
         "suicidios y accidentes según el peso de cada uno ese año. Serie comparable desde 1968.",
         "Estimación de Dato País con datos de la OMS: homicidios + indeterminadas × homicidios / (homicidios + suicidios + "
         "accidentes). Es la redistribución proporcional usada por la OMS (Global Health Estimates) y el IHME. Supone que "
         "las muertes no determinadas se reparten como las de intención conocida, lo que probablemente subestima los "
         "homicidios. Desde 2002 casi no hay muertes no determinadas y la serie coincide con la bruta. " + icd + GAP_NOTE),
        ("muertes-intencion-indeterminada-tasa", "Muertes de intención no determinada (OMS)", und,
         "Muertes por causas externas sin determinar si fueron accidentales, suicidios u homicidios, por 100 mil habitantes. "
         "Muestra el cambio de criterio de codificación que afecta a la serie de homicidios.",
         "CIE-8 A149, CIE-9 B560 (E980-E989), CIE-10 Y10-Y34. Chile dejó de usar esta categoría en 2000-2001. " + icd),
    ]
    for id_, title, rows, desc, notes in defs:
        try:
            meta = c.make_meta(id_, title, desc, "seguridad", "pais", "A", "por 100 mil habitantes",
                               "Organización Mundial de la Salud (OMS), con datos de defunciones de Chile", "OMS", WHO_PAGE,
                               WHO_PAGE, who_lic, who_cite, {"notes": notes})
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")

    fis = _rows(FISC)
    nat = [{"date": r["year"], "value": float(r["tasa"])} for r in fis if r["region"] == "Total nacional"]
    try:
        _empalme(_rows(OMS), pop, nat, who_cite)
    except Exception as e:
        c.record_error(NAME, f"homicidios-tasa-serie-larga: {e}")
    reg_t, reg_v = [], []
    for r in fis:
        code = R.region_code(r["region"])
        if code:
            reg_t.append({"date": r["year"], "value": float(r["tasa"]), "region_code": code, "region": c.REGIONS[code]})
            reg_v.append({"date": r["year"], "value": int(r["victimas"]), "region_code": code, "region": c.REGIONS[code]})
    f_src = "Fiscalía de Chile, Centro para la Prevención de Homicidios y Delitos Violentos"
    f_lic = "Publicación pública de la Fiscalía de Chile; sin licencia explícita: citar la fuente"
    f_cite = c.citation(f_src, "Informe de víctimas de homicidios consumados 2025 (Observatorio de Homicidios)", FISC_PDF)
    f_notes = ("Cifra oficial de homicidios consumados (Observatorio de Homicidios: Fiscalía, policías, Servicio Médico Legal "
               "y Subsecretaría de Prevención del Delito), que concilia las fuentes. Transcrita de las tablas 1 y 2 del "
               "informe 2025. La tasa nacional 2018-2024 usa la proyección de población INE base 2024; las tasas regionales, "
               "la proyección anterior (el informe anuncia ajustarlas). Incluye homicidios, femicidios y parricidios consumados.")
    fdefs = [
        ("homicidios-consumados-tasa-nacional", "Tasa de víctimas de homicidios consumados (Fiscalía)", "pais", nat,
         "Víctimas de homicidios consumados por cada 100 mil habitantes, total país. Cifra oficial.", "por 100 mil habitantes"),
        ("homicidios-consumados-tasa-regional", "Tasa de víctimas de homicidios consumados por región (Fiscalía)", "region", reg_t,
         "Víctimas de homicidios consumados por cada 100 mil habitantes en cada región. Cifra oficial.", "por 100 mil habitantes"),
        ("homicidios-consumados-victimas-regional", "Víctimas de homicidios consumados por región (Fiscalía)", "region", reg_v,
         "Número de víctimas de homicidios consumados en cada región. Cifra oficial.", "víctimas"),
    ]
    for id_, title, geo, rows, desc, unit in fdefs:
        try:
            ex = {"notes": f_notes}
            if geo == "region":
                ex["region_code_system"] = "CUT-2"
            meta = c.make_meta(id_, title, desc, "seguridad", geo, "A", unit, f_src, "Fiscalía", FISC_PAGE, FISC_PDF,
                               f_lic, f_cite, ex)
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")


PRE, POST, CUT = (1997, 1998, 1999), (2002, 2003, 2004), 2016


def _empalme(oms, pop, nat, who_cite):
    """Serie larga 1968-hoy con dos correcciones metodológicas:
    a) Reclasificación de 2000-2001: calibra qué parte de las muertes de intención no determinada eran homicidios con el
       propio quiebre. Entre 1997-99 y 2002-04 las indeterminadas cayeron en dU y los homicidios subieron en dH; las
       indeterminadas resultan m veces más probables de ser homicidio que una muerte externa de intención conocida.
       H* = H + m · H/(H+S+A) · U.
    b) Desde 2017 las estadísticas vitales registran cada vez menos homicidios (parte queda con otras causas mientras se
       investigan), mientras policías, Fiscalía y UNODC muestran un alza: se usa la estadística vital hasta 2016, la cifra
       oficial de la Fiscalía desde 2018 y 2017 se interpola."""
    R_ = {int(r["year"]): {k: int(v) for k, v in r.items() if k != "year"} for r in oms}
    share = lambda r: r["homicidio"] / (r["homicidio"] + r["suicidio"] + r["accidentes"])
    avg = lambda ys, k: sum(R_[y][k] for y in ys) / len(ys)
    dH = avg(POST, "homicidio") - avg(PRE, "homicidio")
    dU = avg(PRE, "indeterminada") - avg(POST, "indeterminada")
    m = (dH / dU) / (sum(share(R_[y]) for y in PRE) / len(PRE))
    out = {}
    for y, r in sorted(R_.items()):
        if y > CUT or not pop.get(str(y)):
            continue
        out[y] = round((r["homicidio"] + m * share(r) * r["indeterminada"]) / pop[str(y)] * 1e5, 2)
    fis = {int(r["date"]): r["value"] for r in nat}
    out[CUT + 1] = round((out[CUT] + fis[CUT + 2]) / 2, 2)
    out.update(fis)
    rows = [{"date": str(y), "value": v} for y, v in sorted(out.items())]
    notes = (f"Estimación de Dato País. 1968-{CUT}: muertes por agresión de las estadísticas vitales (OMS) más una parte de "
             f"las muertes de intención no determinada. Esa parte se calibra con el cambio de codificación de 2000-2001: entre "
             f"1997-99 y 2002-04 las muertes indeterminadas bajaron en {dU:,.0f} al año y los homicidios subieron en {dH:,.0f}, "
             f"lo que implica que una muerte indeterminada era {m:.2f} veces más probable de ser homicidio que una muerte externa "
             f"de intención conocida. Fórmula: homicidios + {m:.2f} × indeterminadas × homicidios / (homicidios + suicidios + "
             f"accidentes). Con eso la serie no salta en 2000. {CUT + 1}: promedio de {CUT} y {CUT + 2} (UNODC registra 4,2). "
             f"{CUT + 2} en adelante: cifra oficial de la Fiscalía (Observatorio de Homicidios). Desde 2017 las estadísticas "
             f"vitales dejan de servir: registran cada vez menos homicidios (2018: 472 frente a 845 de la Fiscalía) mientras "
             f"todas las demás fuentes suben. Límites: supone que la composición de las muertes indeterminadas fue estable; en "
             f"los años 70 y 80, con miles de indeterminadas al año, la corrección pesa mucho y el nivel es incierto (la "
             f"redistribución proporcional estándar, serie homicidios-tasa-ajustada, da un piso más bajo). CIE-8 (1968-1979) "
             f"incluye muertes por intervención legal; 1973 incluye muertes asociadas al golpe de Estado. Poblaciones: Banco "
             f"Mundial hasta {CUT}, INE desde {CUT + 2}.")
    meta = c.make_meta("homicidios-tasa-serie-larga",
                       "Tasa de homicidios 1968-hoy, serie larga corregida (estimación Dato País)",
                       "Homicidios por cada 100 mil habitantes desde 1968, corregida por los cambios de codificación de las "
                       "estadísticas vitales y empalmada con la cifra oficial de la Fiscalía desde 2018. Es la serie para "
                       "comparar décadas.",
                       "seguridad", "pais", "A", "por 100 mil habitantes",
                       "Dato País con datos de la OMS (estadísticas vitales de Chile) y la Fiscalía de Chile", "Dato País",
                       WHO_PAGE, WHO_PAGE, "Datos derivados: citar a Dato País y a las fuentes (OMS y Fiscalía de Chile)",
                       c.citation("Dato País", "Tasa de homicidios 1968-hoy, serie larga corregida, con datos de la OMS y la "
                                  "Fiscalía de Chile", "https://datopais.cl/datos/homicidios-tasa-serie-larga/"),
                       {"notes": notes, "parametro_m": round(m, 4)})
    c.save_dataset(meta, rows)
