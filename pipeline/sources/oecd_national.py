"""OCDE SDMX, series nacionales de Chile (https://sdmx.oecd.org/public/rest/data/...).

Se pide cada flujo con REF_AREA = CHL y el resto de las dimensiones abiertas (wildcards);
luego se filtran en Python las columnas que definen la serie (`FILTROS`) y se exige un
solo valor por período. Así las claves quedan documentadas y verificables.

Flujos y claves usadas (agencia,flujo / dimensiones en orden del DSD):
  salarios medios   OECD.ELS.SAE,DSD_EARNINGS@AV_AN_WAGE
                    REF_AREA.MEASURE.UNIT_MEASURE.PAY_PERIOD.PRICE_BASE.AGGREGATION_OPERATION.SEX
  brecha de género  OECD.ELS.SAE,DSD_EARNINGS@GENDER_WAGE_GAP (mismas dimensiones)
  productividad     OECD.SDD.TPS,DSD_PDB@DF_PDB_LV
                    REF_AREA.FREQ.MEASURE.ACTIVITY.UNIT_MEASURE.PRICE_BASE.TRANSFORMATION.ASSET_CODE.CONVERSION_TYPE
  ingresos tribut.  OECD.CTP.TPS,DSD_REV_COMP_OECD@DF_RSOECD (Revenue Statistics)
                    REF_AREA.MEASURE.SECTOR.STANDARD_REVENUE.CTRY_SPECIFIC_REVENUE.UNIT_MEASURE.FREQ
  gasto social      OECD.ELS.SPD,DSD_SOCX_AGG@DF_SOCX_AGG (SOCX)
                    REF_AREA.FREQ.MEASURE.UNIT_MEASURE.EXPEND_SOURCE.SPENDING_TYPE.PROGRAMME_TYPE.PRICE_BASE
  desigualdad       OECD.WISE.INE,DSD_WISE_IDD@DF_IDD (IDD)
                    REF_AREA.FREQ.MEASURE.STATISTICAL_OPERATION.UNIT_MEASURE.AGE.METHODOLOGY.DEFINITION.POVERTY_LINE
  tasa largo plazo  OECD.SDD.STES,DSD_STES@DF_FINMARK
                    REF_AREA.FREQ.MEASURE.UNIT_MEASURE.ACTIVITY.ADJUSTMENT.TRANSFORMATION.TIME_HORIZ.METHODOLOGY
Los valores exactos de cada filtro están en `SPECS`.

Límite de consultas: la OCDE aplica un límite por IP (y un desafío de Cloudflare si se
excede). Hay una pausa entre consultas y, ante un 429, el conector se detiene y registra
el error sin reintentar."""
import csv
import io
import time
from .. import common as c

NAME = "oecd-national"
BASE = "https://sdmx.oecd.org/public/rest/data/{agency},{flow}/{key}?startPeriod=1990"
HDR = {"Accept": "application/vnd.sdmx.data+csv"}
PAUSE = 12  # segundos entre consultas
LICENSE = "Términos de la OCDE (https://www.oecd.org/en/about/terms-conditions.html), CC BY 4.0 salvo indicación"
SOURCE = "Organización para la Cooperación y el Desarrollo Económicos"

# (agencia, flujo, nº de dimensiones del DSD)
FLOWS = {
    "wage": ("OECD.ELS.SAE", "DSD_EARNINGS@AV_AN_WAGE", 7),
    "gwg": ("OECD.ELS.SAE", "DSD_EARNINGS@GENDER_WAGE_GAP", 7),
    "pdb": ("OECD.SDD.TPS", "DSD_PDB@DF_PDB_LV", 9),
    "rev": ("OECD.CTP.TPS", "DSD_REV_COMP_OECD@DF_RSOECD", 7),
    "socx": ("OECD.ELS.SPD", "DSD_SOCX_AGG@DF_SOCX_AGG", 8),
    "idd": ("OECD.WISE.INE", "DSD_WISE_IDD@DF_IDD", 9),
    "irlt": ("OECD.SDD.STES", "DSD_STES@DF_FINMARK", 9),
}

# (id, flujo, filtros {columna: valor}, título, topic, frecuencia, unidad, descripción, notas)
SPECS = []


def _fetch(flow_key):
    agency, flow, n = FLOWS[flow_key]
    key = "CHL" + "." * (n - 1)
    url = BASE.format(agency=agency, flow=flow, key=key)
    return url, c.http_get(url, headers=HDR, timeout=120, retries=1)


def run():
    cache, blocked = {}, False
    for id_, fk, flt, title, topic, freq, unit, desc, notes in SPECS:
        try:
            if fk not in cache:
                if blocked:
                    raise RuntimeError("consulta omitida: la OCDE bloqueó las consultas (HTTP 429)")
                if cache:
                    time.sleep(PAUSE)
                try:
                    cache[fk] = _fetch(fk)
                except Exception as e:
                    cache[fk] = e
                    blocked = blocked or "429" in str(e)
            if isinstance(cache[fk], Exception):
                raise cache[fk]
            url, text = cache[fk]
            rows = {}
            for r in csv.DictReader(io.StringIO(text)):
                if r.get("REF_AREA") != "CHL" or r["OBS_VALUE"] == "":
                    continue
                if any(r.get(k) not in (v if isinstance(v, tuple) else (v,)) for k, v in flt.items()):
                    continue
                if r["TIME_PERIOD"] in rows:
                    raise ValueError(f"más de un valor en {r['TIME_PERIOD']}; faltan filtros")
                rows[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
            meta = c.make_meta(
                id_, title, desc, topic, "pais", freq, unit, SOURCE, "OCDE",
                "https://data-explorer.oecd.org/", url, LICENSE,
                c.citation("OECD", f"{title}, Chile", f"OECD Data Explorer ({FLOWS[fk][0]}, {FLOWS[fk][1]})"),
                extra={"notes": notes} if notes else None)
            c.save_dataset(meta, [{"date": d, "value": v} for d, v in rows.items()])
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
