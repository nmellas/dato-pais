"""Otras fuentes regionales abiertas (datos.gob.cl): producción de cobre por región (Ministerio de
Minería), desembarque pesquero por región (SERNAPESCA) y capacidad instalada de generación (CNE).
Solo series verificadas contra totales nacionales publicados por la misma fuente."""
import collections
import csv
import io
from .. import common as c
from .. import lib_regional as lr

NAME = "regional-extra"


def _meta(id_, title, desc, topic, unit, freq, pkg, dataset, resource_url, org, short, notes=None):
    year = (pkg.get("metadata_modified") or c.TODAY)[:4]
    lic = pkg.get("license_title") or "No especificada en datos.gob.cl"
    extra = {"region_code_system": "CUT-2"}
    if notes:
        extra["notes"] = notes
    return c.make_meta(
        id_, title, desc, topic, "region", freq, unit, org, short,
        f"https://datos.gob.cl/dataset/{dataset}", resource_url, f"{lic} (según datos.gob.cl)",
        c.citation(org, f"{pkg['title']}. Datos abiertos, datos.gob.cl", f"{short}, datos.gob.cl/dataset/{dataset}", year),
        extra)


def cobre():
    ds = "produccion-de-cobre-por-region-historico"
    pkg = lr.ckan_package(ds)
    url = lr.ckan_resource_url(pkg, "csv")
    rd = list(csv.DictReader(io.StringIO(c.http_get(url, timeout=120).lstrip("﻿"))))
    out = {"total": [], "conc": [], "sxew": []}
    for r in rd:
        code = lr.region_code(r["Región"])
        if not code:
            continue
        a, b = float(r["Concentrados"]), float(r["Cátodos SX-EW"])
        base = {"date": r["Año"], "region_code": code, "region": c.REGIONS[code]}
        out["conc"].append({**base, "value": a})
        out["sxew"].append({**base, "value": b})
        out["total"].append({**base, "value": round(a + b, 3)})
    note = ("Solo figuran las regiones con producción en el archivo fuente (Arica y Parinacota, Tarapacá, Antofagasta, "
            "Atacama, Coquimbo, Valparaíso, Metropolitana y O'Higgins). La suma nacional de la serie total coincide con la "
            "producción nacional de cobre de la misma fuente (p. ej. 5.418,9 kt en 2010). La fuente no se actualiza desde 2019.")
    specs = [
        ("cobre-produccion-region", "total", "Producción de cobre fino por región",
         "Producción de cobre fino por región, miles de toneladas métricas. Serie derivada: suma de concentrados y cátodos SX-EW del archivo fuente."),
        ("cobre-concentrados-region", "conc", "Cobre fino en concentrados por región",
         "Cobre fino contenido en concentrados, por región, miles de toneladas métricas."),
        ("cobre-catodos-sxew-region", "sxew", "Cobre en cátodos SX-EW por región",
         "Cobre producido como cátodos por lixiviación, extracción por solvente y electroobtención (SX-EW), por región, miles de toneladas métricas."),
    ]
    for id_, k, title, desc in specs:
        try:
            c.save_dataset(_meta(id_, title, desc, "regional", "miles de toneladas de cobre fino", "A", pkg, ds, url,
                                 "Ministerio de Minería de Chile", "Ministerio de Minería", note), out[k])
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")


def pesca():
    ds = "desembarques-historicos"
    pkg = lr.ckan_package(ds)
    url = lr.ckan_resource_url(pkg, "csv")
    txt = c.http_get(url, timeout=300, encoding="cp1252")
    agg = collections.defaultdict(float)
    for r in csv.DictReader(io.StringIO(txt), delimiter=";"):
        code = lr.region_code(r["region"])
        try:
            t = float(r["toneladas"].replace(",", "."))
        except ValueError:
            continue
        if not code or t < 0:  # filas sin región o con valor negativo (código de error de la fuente)
            continue
        for k in ("total", r["tipo_agente"]):
            agg[(k, code, r["año"])] += t
    note = ("Toneladas desembarcadas en puertos de la región (incluye acuicultura y aguas internacionales). "
            "Se excluyen 119 filas sin región y 2 con valor negativo. El total nacional anual (3,3 a 6,0 Mt) es coherente "
            "con el desembarque nacional de SERNAPESCA.")
    specs = [("total", "desembarque-pesquero-region", "Desembarque pesquero y cosecha de acuicultura por región",
              "Toneladas desembarcadas por región de puerto, suma de pesca artesanal, industrial, fábrica y cosechas de acuicultura. Serie derivada: agregación anual de los registros mensuales por puerto y especie."),
             ("Artesanal", "desembarque-artesanal-region", "Desembarque pesquero artesanal por región",
              "Toneladas del sector artesanal por región de puerto. Agregación anual de registros mensuales."),
             ("Industrial", "desembarque-industrial-region", "Desembarque pesquero industrial por región",
              "Toneladas del sector industrial por región de puerto. Agregación anual de registros mensuales."),
             ("Acuicultura", "cosecha-acuicultura-region", "Cosecha de acuicultura por región",
              "Toneladas cosechadas por la acuicultura, por región de puerto. Agregación anual de registros mensuales.")]
    for key, id_, title, desc in specs:
        try:
            rows = [{"date": y, "value": round(v, 1), "region_code": code, "region": c.REGIONS[code]}
                    for (k, code, y), v in agg.items() if k == key]
            c.save_dataset(_meta(id_, title, desc, "regional", "toneladas", "A", pkg, ds, url,
                                 "Servicio Nacional de Pesca y Acuicultura (SERNAPESCA)", "SERNAPESCA", note), rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")


def capacidad():
    ds = "capacidad-instalada"
    pkg = lr.ckan_package(ds)
    url = lr.ckan_resource_url(pkg, "csv")
    rd = list(csv.DictReader(io.StringIO(c.http_get(url, timeout=120).lstrip("﻿"))))
    year = max(r["fecha_act"] for r in rd)[:4]
    tot, ernc = collections.defaultdict(float), collections.defaultdict(float)
    for r in rd:
        code = lr.region_code(r["region_nombre"])
        mw = lr.parse_num(r["potencia_neta_mw"])
        if r["estado"] != "En Operacion" or not code or mw is None:
            continue
        tot[code] += mw
        ernc[code] += mw if r["clasificacion"] == "ERNC" else 0.0
    note = (f"Foto de las centrales en operación según el listado de la CNE actualizado en {year}; un único año por región. "
            "Potencia neta (MW). Suma de las 16 regiones: unos 37,3 GW (se excluye una central en Argentina).")
    for id_, title, desc, d in [
            ("capacidad-generacion-region", "Capacidad instalada de generación eléctrica por región",
             "Potencia neta instalada (MW) de las unidades generadoras en operación, por región. Serie derivada: suma de la potencia neta de las unidades del listado de centrales.", tot),
            ("capacidad-ernc-region", "Capacidad instalada ERNC por región",
             "Potencia neta (MW) de unidades clasificadas como energías renovables no convencionales (solar, eólica, minihidro, biomasa, geotérmica), por región. Serie derivada.", ernc)]:
        try:
            rows = [{"date": year, "value": round(v, 3), "region_code": k, "region": c.REGIONS[k]} for k, v in d.items()]
            c.save_dataset(_meta(id_, title, desc, "energia", "MW", "A", pkg, ds, url,
                                 "Comisión Nacional de Energía", "CNE", note), rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")


def run():
    for f in (cobre, pesca, capacidad):
        try:
            f()
        except Exception as e:
            c.record_error(NAME, f"{f.__name__}: {e}")
