"""Banco Mundial API v2 (sin clave). Chile, anual.

Cada indicador se pidió a mano contra la API para Chile y solo quedan los que tienen
observaciones en los últimos 10 años. Los ids nuevos terminan en `-bm` para evitar
choques con otras fuentes. Las descargas se hacen en paralelo (máx. 6 hilos) y la
escritura de archivos es secuencial."""
import datetime
import json
import os
from concurrent.futures import ThreadPoolExecutor
from .. import common as c

NAME = "worldbank"
BASE = "https://api.worldbank.org/v2/country/CHL/indicator/{code}?format=json&per_page=200"
MAX_THREADS = 6
# Comparación internacional: misma consulta con agregados del Banco Mundial
MULTI = "https://api.worldbank.org/v2/country/CHL;OED;LCN;WLD;" + ";".join(c.COMPARE_COUNTRIES) + "/indicator/{code}?format=json&per_page=20000"
AGG = {"OED": "OCDE (miembros)", "LCN": "América Latina y el Caribe", "WLD": "Mundo"}

# Indicadores originales (id sin sufijo): (id, código, título, topic, unidad, descripción)
BASE_INDICATORS = [
    ("pib-per-capita-ppa", "NY.GDP.PCAP.PP.KD", "PIB per cápita, PPA", "macro", "US$ PPA constantes de 2021",
     "PIB per cápita en paridad de poder adquisitivo, dólares internacionales constantes."),
    ("gini", "SI.POV.GINI", "Índice de Gini", "desigualdad", "índice (0-100)",
     "Índice de Gini del ingreso (0 = igualdad perfecta, 100 = desigualdad máxima)."),
    ("inflacion-ipc", "FP.CPI.TOTL.ZG", "Inflación (IPC, variación anual)", "precios", "% anual",
     "Variación anual del índice de precios al consumidor."),
    ("desempleo", "SL.UEM.TOTL.ZS", "Desempleo total", "empleo", "% de la fuerza laboral",
     "Desempleo total como porcentaje de la fuerza laboral (estimación modelada OIT)."),
    ("exportaciones-pib", "NE.EXP.GNFS.ZS", "Exportaciones de bienes y servicios", "externo", "% del PIB",
     "Exportaciones de bienes y servicios como porcentaje del PIB."),
]

# Ampliación: "slug|código|título|topic|unidad". La descripción se arma con el nombre oficial del indicador.
_EXTRA = """
pib-usd-corrientes-bm|NY.GDP.MKTP.CD|PIB a precios corrientes|macro|US$ corrientes
pib-crecimiento-bm|NY.GDP.MKTP.KD.ZG|Crecimiento anual del PIB real|macro|% anual
pib-per-capita-usd-bm|NY.GDP.PCAP.CD|PIB per cápita a precios corrientes|macro|US$ corrientes
ingreso-nacional-per-capita-atlas-bm|NY.GNP.PCAP.CD|INB per cápita, método Atlas|macro|US$ corrientes
consumo-hogares-pib-bm|NE.CON.PRVT.ZS|Consumo final de los hogares|macro|% del PIB
consumo-gobierno-pib-bm|NE.CON.GOVT.ZS|Consumo final del gobierno general|macro|% del PIB
inversion-fija-pib-bm|NE.GDI.FTOT.ZS|Formación bruta de capital fijo|macro|% del PIB
ahorro-bruto-pib-bm|NY.GNS.ICTR.ZS|Ahorro bruto|macro|% del PIB
valor-agregado-industria-pib-bm|NV.IND.TOTL.ZS|Valor agregado de la industria (incluye minería y construcción)|macro|% del PIB
valor-agregado-manufactura-pib-bm|NV.IND.MANF.ZS|Valor agregado de la manufactura|macro|% del PIB
valor-agregado-agricultura-pib-bm|NV.AGR.TOTL.ZS|Valor agregado de agricultura, silvicultura y pesca|macro|% del PIB
rentas-recursos-naturales-pib-bm|NY.GDP.TOTL.RT.ZS|Rentas totales de recursos naturales|macro|% del PIB
productividad-por-ocupado-bm|SL.GDP.PCAP.EM.KD|PIB por persona ocupada (productividad laboral)|empleo|US$ PPA constantes de 2021
importaciones-pib-bm|NE.IMP.GNFS.ZS|Importaciones de bienes y servicios|externo|% del PIB
cuenta-corriente-pib-bm|BN.CAB.XOKA.GD.ZS|Saldo de la cuenta corriente|externo|% del PIB
inversion-extranjera-directa-pib-bm|BX.KLT.DINV.WD.GD.ZS|Inversión extranjera directa, entradas netas|externo|% del PIB
terminos-de-intercambio-bm|TT.PRI.MRCH.XD.WD|Términos de intercambio netos del comercio de bienes (2015 = 100)|externo|índice (2015 = 100)
exportaciones-minerales-metales-bm|TX.VAL.MMTL.ZS.UN|Exportaciones de minerales y metales|externo|% de las exportaciones de bienes
reservas-internacionales-bm|FI.RES.TOTL.CD|Reservas internacionales totales (incluye oro)|externo|US$ corrientes
tipo-de-cambio-real-efectivo-bm|PX.REX.REER|Tipo de cambio real efectivo (2010 = 100)|externo|índice (2010 = 100)
ingresos-tributarios-gobierno-central-pib-bm|GC.TAX.TOTL.GD.ZS|Ingresos tributarios del gobierno central|fiscal|% del PIB
ingresos-gobierno-central-pib-bm|GC.REV.XGRT.GD.ZS|Ingresos del gobierno central (sin donaciones)|fiscal|% del PIB
gasto-gobierno-central-pib-bm|GC.XPN.TOTL.GD.ZS|Gasto del gobierno central|fiscal|% del PIB
balance-gobierno-central-pib-bm|GC.NLD.TOTL.GD.ZS|Préstamo neto (+) o endeudamiento neto (-) del gobierno central|fiscal|% del PIB
credito-privado-pib-bm|FS.AST.PRVT.GD.ZS|Crédito interno al sector privado|finanzas|% del PIB
capitalizacion-bursatil-pib-bm|CM.MKT.LCAP.GD.ZS|Capitalización bursátil de empresas nacionales listadas|finanzas|% del PIB
cartera-vencida-bancos-bm|FB.AST.NPER.ZS|Préstamos bancarios morosos sobre cartera total|finanzas|%
ingreso-quintil-1-bm|SI.DST.FRST.20|Participación en el ingreso del 20% más pobre|desigualdad|% del ingreso
ingreso-quintil-5-bm|SI.DST.05TH.20|Participación en el ingreso del 20% más rico|desigualdad|% del ingreso
pobreza-3-00-usd-bm|SI.POV.DDAY|Pobreza: población bajo US$ 3,00 al día (PPA 2021)|desigualdad|% de la población
pobreza-linea-nacional-bm|SI.POV.NAHC|Pobreza según líneas nacionales|desigualdad|% de la población
participacion-laboral-bm|SL.TLF.CACT.ZS|Participación laboral total (15 años o más)|empleo|% de la población de 15+
participacion-laboral-mujeres-bm|SL.TLF.CACT.FE.ZS|Participación laboral femenina (15 años o más)|empleo|% de las mujeres de 15+
desempleo-mujeres-bm|SL.UEM.TOTL.FE.ZS|Desempleo femenino|empleo|% de la fuerza laboral femenina
desempleo-juvenil-bm|SL.UEM.1524.ZS|Desempleo juvenil (15 a 24 años)|empleo|% de la fuerza laboral de 15-24
empleo-poblacion-bm|SL.EMP.TOTL.SP.ZS|Razón empleo/población (15 años o más)|empleo|% de la población de 15+
empleo-vulnerable-bm|SL.EMP.VULN.ZS|Empleo vulnerable|empleo|% del empleo total
jovenes-ni-estudian-ni-trabajan-bm|SL.UEM.NEET.ZS|Jóvenes que no estudian, no trabajan ni se capacitan (NEET)|empleo|% de los jóvenes
poblacion-total-bm|SP.POP.TOTL|Población total|demografia|personas
poblacion-crecimiento-bm|SP.POP.GROW|Crecimiento de la población|demografia|% anual
fecundidad-bm|SP.DYN.TFRT.IN|Tasa global de fecundidad|demografia|hijos por mujer
natalidad-bm|SP.DYN.CBRT.IN|Tasa bruta de natalidad|demografia|por 1.000 habitantes
poblacion-65-mas-bm|SP.POP.65UP.TO.ZS|Población de 65 años o más|demografia|% de la población
poblacion-urbana-bm|SP.URB.TOTL.IN.ZS|Población urbana|demografia|% de la población
migracion-neta-bm|SM.POP.NETM|Migración neta|demografia|personas (acumulado de 5 años)
esperanza-vida-bm|SP.DYN.LE00.IN|Esperanza de vida al nacer|salud|años
esperanza-vida-mujeres-bm|SP.DYN.LE00.FE.IN|Esperanza de vida al nacer, mujeres|salud|años
esperanza-vida-hombres-bm|SP.DYN.LE00.MA.IN|Esperanza de vida al nacer, hombres|salud|años
gasto-salud-pib-bm|SH.XPD.CHEX.GD.ZS|Gasto corriente en salud|salud|% del PIB
gasto-salud-bolsillo-bm|SH.XPD.OOPC.CH.ZS|Gasto de bolsillo en salud|salud|% del gasto corriente en salud
mortalidad-infantil-bm|SP.DYN.IMRT.IN|Mortalidad infantil|salud|por 1.000 nacidos vivos
mortalidad-menores-5-bm|SH.DYN.MORT|Mortalidad de menores de 5 años|salud|por 1.000 nacidos vivos
mortalidad-materna-bm|SH.STA.MMRT|Razón de mortalidad materna (estimación modelada)|salud|por 100.000 nacidos vivos
medicos-bm|SH.MED.PHYS.ZS|Médicos|salud|por 1.000 habitantes
camas-hospitalarias-bm|SH.MED.BEDS.ZS|Camas hospitalarias|salud|por 1.000 habitantes
mortalidad-suicidio-bm|SH.STA.SUIC.P5|Tasa de mortalidad por suicidio|salud|por 100.000 habitantes
gasto-educacion-pib-bm|SE.XPD.TOTL.GD.ZS|Gasto público en educación|educacion|% del PIB
matricula-secundaria-bm|SE.SEC.ENRR|Matrícula secundaria (tasa bruta)|educacion|% bruto
matricula-terciaria-bm|SE.TER.ENRR|Matrícula terciaria (tasa bruta)|educacion|% bruto
secundaria-completa-poblacion-bm|SE.SEC.CUAT.UP.ZS|Población con al menos secundaria completa (25 años o más)|educacion|% de la población de 25+
universitaria-completa-poblacion-bm|SE.TER.CUAT.BA.ZS|Población con al menos licenciatura o equivalente (25 años o más)|educacion|% de la población de 25+
gasto-id-pib-bm|GB.XPD.RSDV.GD.ZS|Gasto en investigación y desarrollo|empresas|% del PIB
investigadores-id-bm|SP.POP.SCIE.RD.P6|Investigadores en I+D|empresas|por millón de habitantes
consumo-electrico-per-capita-bm|EG.USE.ELEC.KH.PC|Consumo de electricidad per cápita|energia|kWh por habitante
acceso-electricidad-bm|EG.ELC.ACCS.ZS|Acceso a electricidad|energia|% de la población
energia-renovable-consumo-bm|EG.FEC.RNEW.ZS|Consumo de energía renovable|energia|% del consumo final de energía
electricidad-renovable-bm|EG.ELC.RNEW.ZS|Producción de electricidad renovable|energia|% de la electricidad
electricidad-fosil-bm|EG.ELC.FOSL.ZS|Electricidad de petróleo, gas y carbón|energia|% de la electricidad
importaciones-energia-netas-bm|EG.IMP.CONS.ZS|Importaciones netas de energía|energia|% del uso de energía
emisiones-co2-per-capita-bm|EN.GHG.CO2.PC.CE.AR5|Emisiones de CO2 per cápita (sin UTCUTS)|medioambiente|t CO2e por habitante
emisiones-gei-total-bm|EN.GHG.ALL.MT.CE.AR5|Emisiones totales de gases de efecto invernadero (sin UTCUTS)|medioambiente|Mt CO2e
material-particulado-pm25-bm|EN.ATM.PM25.MC.M3|Exposición media anual a PM2,5|medioambiente|microgramos por m3
superficie-forestal-bm|AG.LND.FRST.ZS|Superficie forestal|medioambiente|% de la superficie terrestre
areas-protegidas-bm|ER.PTD.TOTL.ZS|Áreas protegidas terrestres y marinas|medioambiente|% del territorio
wgi-control-corrupcion-bm|GOV_WGI_CC.EST|Control de la corrupción (WGI)|gobernanza|índice (-2,5 a +2,5)
wgi-efectividad-gobierno-bm|GOV_WGI_GE.EST|Efectividad del gobierno (WGI)|gobernanza|índice (-2,5 a +2,5)
wgi-estabilidad-politica-bm|GOV_WGI_PV.EST|Estabilidad política y ausencia de violencia (WGI)|gobernanza|índice (-2,5 a +2,5)
wgi-estado-derecho-bm|GOV_WGI_RL.EST|Estado de derecho (WGI)|gobernanza|índice (-2,5 a +2,5)
wgi-calidad-regulatoria-bm|GOV_WGI_RQ.EST|Calidad regulatoria (WGI)|gobernanza|índice (-2,5 a +2,5)
wgi-voz-rendicion-cuentas-bm|GOV_WGI_VA.EST|Voz y rendición de cuentas (WGI)|gobernanza|índice (-2,5 a +2,5)
mujeres-parlamento-bm|SG.GEN.PARL.ZS|Escaños ocupados por mujeres en el parlamento nacional|gobernanza|% de los escaños
agua-potable-basica-bm|SH.H2O.BASW.ZS|Población con servicios básicos de agua potable|vivienda|% de la población
usuarios-internet-bm|IT.NET.USER.ZS|Personas que usan internet|vivienda|% de la población
banda-ancha-fija-bm|IT.NET.BBND.P2|Suscripciones de banda ancha fija|vivienda|por 100 habitantes
indice-desempeno-logistico-bm|LP.LPI.OVRL.XQ|Índice de desempeño logístico, general|vivienda|índice (1 = bajo a 5 = alto)
"""

INDICATORS = [tuple(l.split("|")) for l in _EXTRA.strip().splitlines()]

# Advertencias metodológicas por familia de código
def _notes(code):
    if code.startswith(("SI.POV", "SI.DST")):
        return ("Estimaciones del Banco Mundial a partir de encuestas de hogares (CASEN). Hay observaciones solo en los años "
                "de encuesta, no todos los años; no son directamente comparables con las cifras oficiales del Ministerio de Desarrollo Social.")
    if code.startswith("SL.") and code not in ("SL.TLF.TOTL.IN", "SL.UEM.NEET.ZS"):
        return ("Estimación modelada de la OIT armonizada para comparar países; puede diferir de las cifras de la ENE del INE.")
    if code.startswith("GOV_WGI"):
        return ("Worldwide Governance Indicators: indicadores de percepción agregados; el puntaje va de aproximadamente -2,5 (débil) a +2,5 (fuerte).")
    if code in ("SP.POP.TOTL",) or code.startswith(("SM.", "SP.POP", "SP.DYN", "SP.URB")):
        return "Estimación y proyección de la División de Población de la ONU y otras fuentes; los últimos años pueden ser estimaciones."
    if code.startswith(("EN.GHG",)):
        return "Datos de emisiones de Climate Watch/EDGAR; excluyen uso de la tierra, cambio de uso y silvicultura (UTCUTS)."
    if code.startswith("GC."):
        return "Cobertura: gobierno central; no equivale al gobierno general ni al balance estructural."
    return None


def _fetch(code):
    try:
        return c.http_json(MULTI.format(code=code)), None
    except Exception as e:  # se registra después, en el hilo principal
        return None, e


def run():
    c._ssl_context()  # inicializa el contexto TLS antes de lanzar hilos
    specs = [(i, code, t, tp, u, None) for (i, code, t, tp, u, _d) in BASE_INDICATORS] \
        + [(i, code, t, tp, u, None) for (i, code, t, tp, u) in INDICATORS]
    descs = {i: d for (i, _c, _t, _tp, _u, d) in BASE_INDICATORS}
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as ex:
        results = list(ex.map(lambda s: _fetch(s[1]), specs))
    min_year = datetime.date.today().year - 10
    ok = 0
    for (id_, code, title, topic, unit, _), (payload, err) in zip(specs, results):
        try:
            if err:
                raise err
            if len(payload) < 2 or not payload[1]:
                c.record_error(NAME, f"{id_} ({code}): sin datos para Chile")
                continue
            obs = [o for o in payload[1] if o["value"] is not None]
            rows = [{"date": o["date"], "value": o["value"]} for o in obs if o.get("countryiso3code") == "CHL"]
            comp = {AGG[k]: sorted(({"date": o["date"], "value": o["value"]} for o in obs if o.get("countryiso3code") == k), key=lambda r: r["date"]) for k in AGG}
            comp = {k: v for k, v in comp.items() if v}
            byiso = {}
            for o in obs:
                byiso.setdefault(o.get("countryiso3code"), []).append((o["date"], o["value"]))
            paises = c.compare_paises(byiso)
            if not rows or max(r["date"] for r in rows) < str(min_year):
                c.log(f"AVISO [{NAME}] {code} sin datos recientes; se omite")
                continue
            ind = payload[1][0]["indicator"]["value"]
            upd = payload[0].get("lastupdated", "")
            desc = descs.get(id_) or (f"{title}. Serie anual del Banco Mundial (indicador {code}: {ind}).")
            note = _notes(code)
            url = BASE.format(code=code)
            meta = c.make_meta(
                id_, title, desc, topic, "pais", "A", unit,
                "Banco Mundial", "Banco Mundial",
                f"https://data.worldbank.org/indicator/{code}?locations=CL", url,
                "Creative Commons Attribution 4.0 (CC BY 4.0)",
                c.citation("World Bank", f"{ind}, Chile",
                           f"World Development Indicators, indicador {code}, última actualización {upd}. World Bank Group"),
                extra={**({"notes": note} if note else {}), **({"compare": f"compare/{id_}.json"} if comp else {})})
            c.save_dataset(meta, rows)
            if comp:
                os.makedirs(os.path.join(c.DATA_DIR, "compare"), exist_ok=True)
                with open(os.path.join(c.DATA_DIR, "compare", f"{id_}.json"), "w", encoding="utf-8") as f:
                    json.dump({"id": id_, "fuente": "Banco Mundial, World Development Indicators", "series": comp, "paises": paises},
                              f, ensure_ascii=False, separators=(",", ":"))
            ok += 1
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
    c.log(f"[{NAME}] {ok}/{len(specs)} datasets escritos")
