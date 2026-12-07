"""FMI DataMapper (WEO y otras bases del DataMapper), Chile, con proyecciones.

Los códigos se verificaron con la API (`/api/v1/indicators` y `/api/v1/<código>/CHL`).
Bases usadas: WEO (Perspectivas de la Economía Mundial), FPP (Fiscal Policy Papers,
histórico), FM (Fiscal Monitor), GDD (Global Debt Database) y ARA (reservas)."""
import datetime
import json
import os
from .. import common as c

NAME = "imf"
BASE = "https://www.imf.org/external/datamapper/api/v1/{code}"  # todos los países (para comparar)
IMF_AGG = {"WEOWORLD": "Mundo", "ADVEC": "Economías avanzadas", "OEMDC": "Emergentes y en desarrollo"}

# (id, código, título, topic, descripción, unidad, base)
INDICATORS = [
    ("pib-crecimiento-real", "NGDP_RPCH", "Crecimiento real del PIB", "macro",
     "Variación anual del PIB real, incluye proyecciones del FMI.", "% anual", "WEO"),
    ("inflacion-fmi", "PCPIPCH", "Inflación (promedio anual del IPC)", "precios",
     "Variación anual del IPC promedio, incluye proyecciones del FMI.", "% anual", "WEO"),
    ("inflacion-fin-de-periodo-fmi", "PCPIEPCH", "Inflación (IPC, fin de período)", "precios",
     "Variación del IPC entre diciembre y diciembre, incluye proyecciones del FMI.", "% anual", "WEO"),
    ("pib-usd-fmi", "NGDPD", "PIB a precios corrientes, en dólares", "macro",
     "PIB nominal en miles de millones de dólares, incluye proyecciones del FMI.", "miles de millones de US$", "WEO"),
    ("pib-per-capita-usd-fmi", "NGDPDPC", "PIB per cápita a precios corrientes, en dólares", "macro",
     "PIB per cápita nominal en dólares, incluye proyecciones del FMI.", "US$ por habitante", "WEO"),
    ("pib-ppa-fmi", "PPPGDP", "PIB en paridad de poder adquisitivo (PPA)", "macro",
     "PIB a precios corrientes en dólares internacionales PPA, incluye proyecciones.", "miles de millones de US$ PPA", "WEO"),
    ("pib-per-capita-ppa-fmi", "PPPPC", "PIB per cápita, PPA", "macro",
     "PIB per cápita en dólares internacionales PPA a precios corrientes, incluye proyecciones.", "US$ PPA por habitante", "WEO"),
    ("factor-conversion-ppa-fmi", "PPPEX", "Tipo de cambio implícito de paridad de poder adquisitivo", "macro",
     "Pesos chilenos por dólar internacional implícito en la PPA del FMI.", "$ por US$ internacional", "WEO"),
    ("poblacion-fmi", "LP", "Población", "demografia",
     "Población en millones de personas, incluye proyecciones del FMI.", "millones de personas", "WEO"),
    ("cuenta-corriente-usd-fmi", "BCA", "Saldo de la cuenta corriente", "externo",
     "Balance de la cuenta corriente en miles de millones de dólares, incluye proyecciones.", "miles de millones de US$", "WEO"),
    ("cuenta-corriente-pib-fmi", "BCA_NGDPD", "Saldo de la cuenta corriente (% del PIB)", "externo",
     "Balance de la cuenta corriente como porcentaje del PIB, incluye proyecciones.", "% del PIB", "WEO"),
    ("desempleo-fmi", "LUR", "Tasa de desempleo (WEO)", "empleo",
     "Tasa de desempleo según el WEO, incluye proyecciones.", "% de la fuerza laboral", "WEO"),
    ("balance-gobierno-general-fmi", "GGXCNL_NGDP", "Préstamo neto o endeudamiento neto del gobierno general", "fiscal",
     "Balance fiscal del gobierno general como porcentaje del PIB (positivo = superávit), incluye proyecciones.", "% del PIB", "WEO"),
    ("deuda-bruta-gobierno-general-fmi", "GGXWDG_NGDP", "Deuda bruta del gobierno general", "fiscal",
     "Deuda bruta del gobierno general como porcentaje del PIB, incluye proyecciones.", "% del PIB", "WEO"),
    ("ingresos-gobierno-general-fmi", "GGR_G01_GDP_PT", "Ingresos del gobierno general", "fiscal",
     "Ingresos totales del gobierno general como porcentaje del PIB (Fiscal Monitor), incluye proyecciones.", "% del PIB", "FM"),
    ("gasto-gobierno-general-fmi", "G_X_G01_GDP_PT", "Gasto total del gobierno general", "fiscal",
     "Gasto total del gobierno general como porcentaje del PIB (Fiscal Monitor), incluye proyecciones.", "% del PIB", "FM"),
    ("balance-primario-gobierno-general-fmi", "GGXONLB_G01_GDP_PT", "Balance primario del gobierno general", "fiscal",
     "Balance primario (sin intereses) como porcentaje del PIB (Fiscal Monitor), incluye proyecciones.", "% del PIB", "FM"),
    ("balance-ajustado-ciclo-fmi", "GGCB_G01_PGDP_PT", "Balance ajustado por el ciclo del gobierno general", "fiscal",
     "Balance ajustado cíclicamente como porcentaje del PIB potencial (Fiscal Monitor). Metodología del FMI, distinta del balance estructural del Ministerio de Hacienda.", "% del PIB potencial", "FM"),
    ("balance-primario-ajustado-ciclo-fmi", "GGCBP_G01_PGDP_PT", "Balance primario ajustado por el ciclo", "fiscal",
     "Balance primario ajustado cíclicamente como porcentaje del PIB potencial (Fiscal Monitor).", "% del PIB potencial", "FM"),
    ("deuda-neta-gobierno-general-fmi", "GGXWDN_G01_GDP_PT", "Deuda neta del gobierno general", "fiscal",
     "Deuda neta del gobierno general como porcentaje del PIB (Fiscal Monitor), incluye proyecciones.", "% del PIB", "FM"),
    ("deuda-hogares-pib-fmi", "HH_ALL", "Deuda de los hogares", "finanzas",
     "Deuda de los hogares, todos los instrumentos, como porcentaje del PIB (Global Debt Database).", "% del PIB", "GDD"),
    ("deuda-empresas-no-financieras-pib-fmi", "NFC_ALL", "Deuda de las empresas no financieras", "finanzas",
     "Deuda de las empresas no financieras, todos los instrumentos, como porcentaje del PIB (Global Debt Database).", "% del PIB", "GDD"),
    ("deuda-privada-pib-fmi", "Privatedebt_all", "Deuda del sector privado", "finanzas",
     "Deuda privada (hogares y empresas no financieras), todos los instrumentos, como porcentaje del PIB (Global Debt Database).", "% del PIB", "GDD"),
    ("reservas-sobre-importaciones-fmi", "Reserves_M", "Reservas internacionales sobre importaciones mensuales", "externo",
     "Reservas en meses de importaciones (métrica ARA del FMI), incluye proyecciones.", "meses de importaciones", "ARA"),
    ("reservas-sobre-deuda-corto-plazo-fmi", "Reserves_STD", "Reservas internacionales sobre deuda externa de corto plazo", "externo",
     "Razón entre reservas y deuda de corto plazo (métrica ARA del FMI), incluye proyecciones.", "razón", "ARA"),
    ("reservas-sobre-dinero-amplio-fmi", "Reserves_M2", "Reservas internacionales sobre dinero amplio", "externo",
     "Razón entre reservas y dinero amplio (métrica ARA del FMI), incluye proyecciones.", "razón", "ARA"),
    ("reservas-sobre-metrica-ara-fmi", "Reserves_ARA", "Reservas internacionales sobre la métrica ARA", "externo",
     "Razón entre reservas y la métrica de adecuación de reservas del FMI (ARA), incluye proyecciones.", "razón", "ARA"),
]


def run():
    proj = str(datetime.date.today().year)
    for id_, code, title, topic, desc, unit, base in INDICATORS:
        try:
            url = BASE.format(code=code)
            payload = c.http_json(url)
            allv = payload["values"][code]
            vals = allv["CHL"]
            rows = [{"date": str(y), "value": v} for y, v in vals.items() if v is not None]
            # DataMapper no marca qué años son proyección. Por convención del WEO,
            # el año en curso y los siguientes son estimaciones o proyecciones del FMI.
            extra = {"projection_from": proj} if any(r["date"] >= proj for r in rows) else {}
            if base in ("FM", "WEO"):
                extra["notes"] = ("Los años desde projection_from son estimaciones o proyecciones del FMI; "
                                  "el FMI puede revisar toda la serie en cada edición del WEO/Fiscal Monitor.")
            if base == "GDD":
                extra["notes"] = "Global Debt Database del FMI; cobertura y definición pueden diferir de las estadísticas del Banco Central de Chile."
            meta = c.make_meta(
                id_, title, desc, topic, "pais", "A", unit,
                "Fondo Monetario Internacional", "FMI",
                f"https://www.imf.org/external/datamapper/{code}@{base}/CHL", url,
                "Términos de uso del FMI (https://www.imf.org/en/About/copyright-and-terms)",
                c.citation("International Monetary Fund", f"{'World Economic Outlook Database' if base == 'WEO' else 'IMF DataMapper (' + base + ')'}, Chile, {code}",
                           "IMF DataMapper"),
                extra=extra or None)
            comp = {name: sorted(({"date": str(y), "value": v} for y, v in allv.get(k, {}).items() if v is not None), key=lambda r: r["date"]) for k, name in IMF_AGG.items()}
            comp = {k: v for k, v in comp.items() if v}
            paises = c.compare_paises({iso: list(allv.get(iso, {}).items()) for iso in c.COMPARE_COUNTRIES})
            if comp or paises:
                meta["compare"] = f"compare/{id_}.json"
                os.makedirs(os.path.join(c.DATA_DIR, "compare"), exist_ok=True)
                with open(os.path.join(c.DATA_DIR, "compare", f"{id_}.json"), "w", encoding="utf-8") as f:
                    json.dump({"id": id_, "fuente": "FMI, DataMapper", "series": comp, "paises": paises}, f, ensure_ascii=False, separators=(",", ":"))
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
