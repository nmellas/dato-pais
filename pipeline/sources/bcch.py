"""Banco Central de Chile (BDE). Requiere BCCH_USER y BCCH_PASS (registro gratuito en
https://si3.bcentral.cl/estadisticas/Principal1/Web_Services/index.htm)."""
import datetime
import json
import os
from .. import common as c

NAME = "bcch"
ENDPOINT = "https://si3.bcentral.cl/SieteRestWS/SieteRestWS.ashx"
FIRST_DATE = "1986-01-01"  # la API devuelve desde donde exista cada serie

# id, código BDE, título, topic, frecuencia, unidad, descripción
SERIES = [
    # Precios, tipo de cambio y tasas (diarias)
    ("dolar-observado", "F073.TCO.PRE.Z.D", "Dólar observado (diario)", "macro", "D", "pesos chilenos por dólar",
     "Tipo de cambio dólar observado, promedio diario."),
    ("bcch-uf", "F073.UFF.PRE.Z.D", "Unidad de fomento (UF), diaria", "precios", "D", "pesos por UF",
     "Valor diario de la unidad de fomento."),
    ("bcch-tpm", "F022.TPM.TIN.D001.NO.Z.D", "Tasa de política monetaria (TPM), diaria", "finanzas", "D", "% anual",
     "Tasa de política monetaria fijada por el Consejo del Banco Central."),
    ("bcch-euro-dolar", "F072.EUR.USD.N.O.D", "Euro por dólar de EE.UU. (diario)", "externo", "D", "euros por dólar",
     "Paridad euro por dólar estadounidense."),
    ("bcch-precio-cobre", "F019.PPB.PRE.100.D", "Precio del cobre refinado BML (diario)", "externo", "D", "dólares por libra",
     "Precio del cobre refinado en la Bolsa de Metales de Londres."),
    ("bcch-bcp-10", "F022.BCLP.TIS.AN10.NO.Z.D", "Tasa de bonos BCP a 10 años, mercado secundario (diaria)", "finanzas", "D", "% anual",
     "Tasa de interés de mercado secundario de los bonos en pesos del Banco Central a 10 años."),
    # Actividad (mensual)
    ("bcch-imacec", "F032.IMC.IND.Z.Z.EP18.Z.Z.0.M", "Imacec, serie original (índice 2018=100)", "macro", "M", "índice 2018=100",
     "Indicador mensual de actividad económica, serie empalmada, original."),
    ("bcch-imacec-desest", "F032.IMC.IND.Z.Z.EP18.Z.Z.1.M", "Imacec desestacionalizado (índice 2018=100)", "macro", "M", "índice 2018=100",
     "Indicador mensual de actividad económica, serie empalmada, desestacionalizada."),
    ("bcch-imacec-minero", "F032.IMC.IND.Z.Z.EP18.03.Z.0.M", "Imacec minero (índice 2018=100)", "macro", "M", "índice 2018=100",
     "Imacec de la minería, serie empalmada, original."),
    ("bcch-imacec-no-minero", "F032.IMC.IND.Z.Z.EP18.N03.Z.0.M", "Imacec no minero (índice 2018=100)", "macro", "M", "índice 2018=100",
     "Imacec sin minería, serie empalmada, original."),
    # Externo y financiero (mensual)
    ("bcch-tcr", "F073.TCR.IND.199101.M", "Índice de tipo de cambio real (1986=100)", "externo", "M", "índice 1986=100",
     "Tipo de cambio real multilateral calculado por el Banco Central."),
    ("bcch-balanza-comercial", "F068.B1.VAR.T0.0.S.N.Z.Z.Z.Z.6.0.M", "Saldo de la balanza comercial (mensual)", "externo", "M", "millones de dólares",
     "Exportaciones menos importaciones de bienes."),
    ("bcch-exportaciones-cobre", "F068.B1.FLU.A1.0.C.N.Z.Z.Z.Z.6.0.M", "Exportaciones de cobre, FOB (mensual)", "externo", "M", "millones de dólares",
     "Valor FOB de las exportaciones de cobre."),
    ("bcch-exportaciones-industriales", "F068.B1.FLU.C.0.C.N.Z.Z.Z.Z.6.0.M", "Exportaciones industriales, FOB (mensual)", "externo", "M", "millones de dólares",
     "Valor FOB de las exportaciones industriales."),
    ("bcch-importaciones", "F068.B1.FLU.Z.0.D.N.0.T.Z.Z.6.0.M", "Importaciones de bienes, FOB (mensual)", "externo", "M", "millones de dólares",
     "Valor FOB de las importaciones de bienes."),
    ("bcch-reservas", "F062.A5.STO.PF.USD.M", "Reservas internacionales del Banco Central", "externo", "M", "millones de dólares",
     "Activos de reserva del Banco Central de Chile, saldo a fin de mes."),
    ("bcch-tasa-consumo", "F022.CON.TIP.Z.NO.Z.M", "Tasa de interés promedio de créditos de consumo", "finanzas", "M", "% anual",
     "Tasa de interés promedio de los créditos de consumo en pesos, total."),
    ("bcch-tasa-vivienda", "F022.VIV.TIP.MA03.UF.Z.M", "Tasa de interés promedio de créditos de vivienda (UF, más de 3 años)", "vivienda", "M", "% anual sobre UF",
     "Tasa de interés promedio de los créditos para la vivienda en UF a más de 3 años."),
    ("bcch-expectativa-inflacion-11m", "F089.IPC.V12.14.M", "Expectativa de inflación a 11 meses (Encuesta de Expectativas Económicas)", "precios", "M", "% variación en 12 meses",
     "Mediana de la inflación esperada en 11 meses, según la Encuesta de Expectativas Económicas."),
    ("bcch-expectativa-inflacion-23m", "F089.IPC.V12.15.M", "Expectativa de inflación a 23 meses (Encuesta de Expectativas Económicas)", "precios", "M", "% variación en 12 meses",
     "Mediana de la inflación esperada en 23 meses, según la Encuesta de Expectativas Económicas."),
    # Cuentas nacionales y externas (trimestral)
    ("bcch-pib-real-desest", "F032.PIB.FLU.R.CLP.EP18.Z.Z.1.T", "PIB trimestral real, desestacionalizado", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB a precios del año anterior encadenado, referencia 2018, desestacionalizado."),
    ("bcch-pib-nominal-trim", "F032.PIB.FLU.N.CLP.EP18.Z.Z.0.T", "PIB trimestral a precios corrientes", "macro", "Q", "miles de millones de pesos",
     "PIB nominal trimestral, series empalmadas, referencia 2018."),
    ("bcch-cuenta-corriente-pib", "F068.A.PFA18.Z.0.S.N.Z.Z.Z.Z.6.0.T", "Cuenta corriente, % del PIB (últimos 12 meses)", "externo", "Q", "% del PIB",
     "Saldo en cuenta corriente de la balanza de pagos acumulado en 12 meses, como porcentaje del PIB."),
    ("bcch-deuda-externa-pib", "F065.DEB.PP.10.PPIB18.TP.10.USD.T", "Deuda externa total, % del PIB (últimos 12 meses)", "externo", "Q", "% del PIB",
     "Deuda externa bruta total de Chile como porcentaje del PIB."),
    # Hogares, empresas y gobierno: cuentas nacionales por sector institucional (trimestral)
    ("bcch-deuda-hogares-ingreso", "F038.DEUD.PIND.10.53.N.2018.CLP.T", "Deuda de los hogares, % del ingreso disponible", "finanzas", "Q", "% del ingreso disponible",
     "Deuda total de los hogares e IPSFL como porcentaje de su ingreso disponible (promedio móvil anual)."),
    ("bcch-deuda-hogares-pib", "F038.DEUD.PPB2.53.10.N.2018.CLP.T", "Deuda de los hogares, % del PIB", "finanzas", "Q", "% del PIB",
     "Deuda total de los hogares e IPSFL como porcentaje del PIB (promedio móvil anual)."),
    ("bcch-deuda-hogares-consumo", "F038.DEUBC.PIND.53.10.N.2018.CLP.T", "Deuda bancaria de consumo de los hogares, % del ingreso disponible", "finanzas", "Q", "% del ingreso disponible",
     "Deuda bancaria de consumo de los hogares e IPSFL como porcentaje de su ingreso disponible."),
    ("bcch-deuda-hogares-hipotecaria", "F038.DEUBH.PIND.53.10.N.2018.CLP.T", "Deuda hipotecaria de los hogares, % del ingreso disponible", "finanzas", "Q", "% del ingreso disponible",
     "Deuda bancaria hipotecaria de los hogares e IPSFL como porcentaje de su ingreso disponible."),
    ("bcch-deuda-hogares-no-bancaria", "F038.DEUNB.PIND.53.10.N.2018.CLP.T", "Deuda no bancaria de los hogares, % del ingreso disponible", "finanzas", "Q", "% del ingreso disponible",
     "Deuda no bancaria (casas comerciales, cajas, cooperativas, etc.) de los hogares como porcentaje de su ingreso disponible."),
    ("bcch-ahorro-hogares", "F038.AHO.PIND.53.10.N.2018.CLP.T", "Ahorro bruto de los hogares, % del ingreso disponible", "finanzas", "Q", "% del ingreso disponible",
     "Ahorro bruto de los hogares e IPSFL como porcentaje de su ingreso disponible (promedio móvil anual)."),
    ("bcch-deuda-empresas-pib", "F038.DEUD.PPB2.10.52.N.2018.CLP.T", "Deuda de las empresas no financieras, % del PIB", "finanzas", "Q", "% del PIB",
     "Deuda de las empresas no financieras como porcentaje del PIB (promedio móvil anual)."),
    ("bcch-pib-agro", "F032.PIB.FLU.R.CLP.EP18.01.Z.0.T", "PIB agropecuario-silvícola, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad agropecuario-silvícola, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-mineria", "F032.PIB.FLU.R.CLP.EP18.03.Z.0.T", "PIB minería, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad minería, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-industria", "F032.PIB.FLU.R.CLP.EP18.04.Z.0.T", "PIB industria manufacturera, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad industria manufacturera, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-egw", "F032.PIB.FLU.R.CLP.EP18.05.Z.0.T", "PIB electricidad, gas y agua, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad electricidad, gas y agua, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-construccion", "F032.PIB.FLU.R.CLP.EP18.06.Z.0.T", "PIB construcción, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad construcción, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-comercio", "F032.PIB.FLU.R.CLP.EP18.07.Z.0.T", "PIB comercio, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad comercio, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-vivienda", "F032.PIB.FLU.R.CLP.EP18.10.Z.0.T", "PIB servicios de vivienda, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad servicios de vivienda, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-personales", "F032.PIB.FLU.R.CLP.EP18.11.Z.0.T", "PIB servicios personales, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad servicios personales, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-pib-adm-publica", "F032.PIB.FLU.R.CLP.EP18.12.Z.0.T", "PIB administración pública, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "PIB de la actividad administración pública, volumen a precios del año anterior encadenado, series empalmadas, referencia 2018 (serie original)."),
    ("bcch-consumo-hogares", "F033.CPR.FLU.R.CLP.EP18.0.T", "Consumo privado (hogares e IPSFL), trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Consumo privado (hogares e IPSFL) (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-consumo-gobierno", "F033.COG.FLU.R.CLP.EP18.0.T", "Consumo de gobierno, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Consumo de gobierno (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-fbcf", "F033.FKF.FLU.R.CLP.EP18.0.T", "Formación bruta de capital fijo (inversión), trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Formación bruta de capital fijo (inversión) (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-demanda-interna", "F033.DDI.FLU.R.CLP.EP18.0.T", "Demanda interna, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Demanda interna (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-exportaciones-bys", "F033.XBS.FLU.R.CLP.EP18.0.T", "Exportaciones de bienes y servicios, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Exportaciones de bienes y servicios (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-importaciones-bys", "F033.IBS.FLU.R.CLP.EP18.0.T", "Importaciones de bienes y servicios, trimestral real", "macro", "Q", "miles de millones de pesos encadenados",
     "Importaciones de bienes y servicios (PIB por el lado del gasto), volumen a precios del año anterior encadenado, series empalmadas, referencia 2018."),
    ("bcch-ipv", "F034.IPV.FLU.BCCH.2008.0.T", "Índice de precios de vivienda (IPV), total país", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda (IPV), total país, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-casas", "F034.IPVC.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: casas", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: casas, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-departamentos", "F034.IPVD.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: departamentos", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: departamentos, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-nuevas", "F034.IPVNEW.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: nuevas", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: nuevas, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-usadas", "F034.IPVUSED.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: usadas", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: usadas, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-zona-norte", "F034.IVPZ1.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: zona norte", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: zona norte, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-zona-centro", "F034.IPVZ2.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: zona centro", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: zona centro, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
    ("bcch-ipv-zona-sur", "F034.IPVZ3.FLU.BCCH.2008.0.T", "Índice de precios de vivienda: zona sur", "vivienda", "Q", "índice 2008=100",
     "Índice de precios de vivienda: zona sur, trimestral. El IPV del Banco Central mide la variación de precios de viviendas transadas a partir de registros administrativos de transacciones (SII); base 2008 = 100. Ver la metodología en bcentral.cl."),
]

DOC_URL = "https://si3.bcentral.cl/siete"


def _date(s, freq):
    d = datetime.datetime.strptime(s, "%d-%m-%Y")
    if freq == "D":
        return d.strftime("%Y-%m-%d")
    if freq == "Q":
        return f"{d.year}-Q{(d.month - 1) // 3 + 1}"
    return d.strftime("%Y-%m")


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
