"""Banco Central de Chile (BDE). Requiere BCCH_USER y BCCH_PASS (registro gratuito en
https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/index.htm)."""
import datetime
import json
import os
from .. import common as c

NAME = "bcch"
ENDPOINT = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
FIRST_DATE = "2010-01-01"

# id, código BDE, título, topic, frecuencia, unidad, descripción
SERIES = [
    ("dolar-observado", "F073.TCO.PRE.Z.D", "Dólar observado (diario)", "macro", "D", "pesos chilenos por dólar",
     "Tipo de cambio dólar observado, promedio diario."),
    # TODO: UF            -> confirmar código con function=SearchSeries&frequency=DAILY
    # TODO: TPM           -> confirmar código con function=SearchSeries&frequency=DAILY
    # TODO: IMACEC        -> confirmar código con function=SearchSeries&frequency=MONTHLY
    # TODO: PIB regional  -> confirmar código con function=SearchSeries&frequency=QUARTERLY (series por región)
]

DOC_URL = "https://si3.bcentral.cl/siete"


def _date(s, freq):
    d = datetime.datetime.strptime(s, "%d-%m-%Y")
    return d.strftime("%Y-%m-%d") if freq == "D" else d.strftime("%Y-%m")


def run():
    user, pw = os.environ.get("BCCH_USER"), os.environ.get("BCCH_PASS")
    if not user or not pw:
        c.log("AVISO [bcch] BCCH_USER/BCCH_PASS no definidas: se omite el Banco Central de Chile.")
        return
    last = datetime.date.today().isoformat()
    for id_, code, title, topic, freq, unit, desc in SERIES:
        try:
            url = (f"{ENDPOINT}?user={user}&pass={pw}&function=GetSeries&timeseries={code}"
                   f"&firstdate={FIRST_DATE}&lastdate={last}")
            # La API responde en ISO-8859-1.
            payload = json.loads(c.http_get(url, encoding="iso-8859-1"))
            if payload.get("Codigo") != 0:
                raise RuntimeError(f"respuesta BDE: {payload.get('Descripcion')}")
            rows = []
            for o in payload["Series"]["Obs"]:
                try:
                    rows.append({"date": _date(o["indexDateString"], freq), "value": float(o["value"])})
                except (ValueError, TypeError):
                    continue  # observación vacía (feriado)
            meta = c.make_meta(
                id_, title, desc, topic, "pais", freq, unit,
                "Banco Central de Chile", "BCCh", DOC_URL, ENDPOINT + f"?function=GetSeries&timeseries={code}",
                "Términos de uso del Banco Central de Chile; citar la fuente",
                c.citation("Banco Central de Chile", f"Base de Datos Estadísticos (BDE), serie {code}: {title}",
                           "Banco Central de Chile"))
            c.save_dataset(meta, rows)
        except Exception as e:
            msg = str(e).replace(user, "***").replace(pw, "***")
            c.record_error(NAME, f"{id_}: {msg}")
