"""Genera web/src/data/explicaciones.tsv: una línea por serie, «qué mide y por qué importa», en lenguaje simple.

Uso: python3 pipeline/manual/explicaciones_gen.py
Las familias (ENE por sexo, sectores regionales, divisiones del IPC) se escriben con reglas; el resto, una por una.
Si una serie nueva no tiene explicación, validate.py lo avisa; agrégala aquí y vuelve a correr el script.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAT = json.loads((ROOT / 'web/public/data/catalog.json').read_text())
OUT = ROOT / 'web/src/data/explicaciones.tsv'

SECT = {
    'a': 'la agricultura, silvicultura y pesca', 'bte': 'la industria (minería, manufactura, energía y agua)', 'c': 'la manufactura',
    'f': 'la construcción', 'gti': 'el comercio, transporte, alojamiento y comida', 'j': 'información y comunicaciones',
    'k': 'actividades financieras y de seguros', 'l': 'las actividades inmobiliarias', 'mn': 'los servicios profesionales y administrativos',
    'otq': 'la administración pública, defensa, educación y salud', 'rtu': 'otros servicios',
}
OCU = {'': 'los ocupados', 'hombres': 'los hombres ocupados', 'mujeres': 'las mujeres ocupadas'}
POB = {'': 'las personas', 'hombres': 'los hombres', 'mujeres': 'las mujeres'}
ENE = {
    'desocupacion': 'Porcentaje de {p} de la fuerza de trabajo que busca empleo y no lo encuentra; es el principal termómetro del mercado laboral.',
    'informalidad': 'Porcentaje de {o} sin protección de salud y pensiones por su trabajo; mide la precariedad del empleo.',
    'ocupacion': 'Porcentaje de {p} en edad de trabajar que tiene empleo; mide cuánta gente efectivamente trabaja.',
    'participacion': 'Porcentaje de {p} en edad de trabajar que trabaja o busca trabajo; refleja cuánta gente está en el mercado laboral.',
}

E = {
# Banco Central: actividad y cuentas nacionales
'bcch-imacec': 'Indicador mensual de la actividad económica, casi un «PIB mensual»; es lo primero que se mira para saber si la economía crece.',
'bcch-imacec-desest': 'El Imacec sin efectos de calendario ni estacionales; permite comparar un mes con el anterior.',
'bcch-imacec-minero': 'Actividad mensual de la minería; en Chile mueve buena parte del ciclo económico por el cobre.',
'bcch-imacec-no-minero': 'Actividad mensual sin minería; refleja mejor lo que viven el comercio, los servicios y el empleo.',
'bcch-pib-real-desest': 'Producción total del país cada trimestre, sin efecto de precios ni estacionalidad; la medida central del crecimiento.',
'bcch-pib-nominal-trim': 'Valor de todo lo producido en el trimestre a precios de ese momento; sirve para calcular razones como deuda/PIB.',
'bcch-consumo-hogares': 'Lo que gastan los hogares en bienes y servicios, sin efecto de precios; es el mayor componente de la demanda.',
'bcch-consumo-gobierno': 'Gasto del Estado en servicios como salud, educación y administración, sin efecto de precios.',
'bcch-demanda-interna': 'Todo lo que se gasta dentro del país (consumo más inversión); muestra la fuerza del gasto interno.',
'bcch-fbcf': 'Inversión en maquinaria, construcción y obras; anticipa la capacidad de crecer en el futuro.',
'bcch-exportaciones-bys': 'Volumen de bienes y servicios vendidos al exterior, sin efecto de precios.',
'bcch-importaciones-bys': 'Volumen de bienes y servicios comprados al exterior, sin efecto de precios.',
'bcch-pib-adm-publica': 'Producción del sector administración pública, sin efecto de precios.',
'bcch-pib-agro': 'Producción agropecuaria y forestal, sin efecto de precios; clave en el centro-sur del país.',
'bcch-pib-comercio': 'Producción del comercio, sin efecto de precios; sigue de cerca al consumo de los hogares.',
'bcch-pib-construccion': 'Producción de la construcción, sin efecto de precios; muy sensible a tasas de interés e inversión.',
'bcch-pib-egw': 'Producción de electricidad, gas y agua, sin efecto de precios.',
'bcch-pib-industria': 'Producción de la industria manufacturera, sin efecto de precios.',
'bcch-pib-mineria': 'Producción minera, sin efecto de precios; el sector más grande de la economía chilena.',
'bcch-pib-personales': 'Producción de servicios personales (educación, salud y otros), sin efecto de precios.',
'bcch-pib-vivienda': 'Valor de los servicios de vivienda (arriendos efectivos e imputados), sin efecto de precios.',
'bcch-pib-regional-nominal-anual': 'Producción de cada región a precios de cada año; sirve para medir el peso de cada región en el país.',
'bcch-pib-regional-real-anual': 'Producción de cada región sin efecto de precios; permite comparar el crecimiento entre regiones.',
'bcch-pib-regional-real-trimestral': 'Producción trimestral de cada región sin efecto de precios; muestra el ciclo económico regional.',
'bcch-pib-regional-per-capita-usd': 'Producción por habitante de cada región, en dólares; aproxima el nivel de riqueza regional.',
'bcch-exportaciones-regional-nominal-anual': 'Exportaciones de cada región a precios de cada año; muestra qué regiones sostienen las ventas al exterior.',
'bcch-exportaciones-regional-real-anual': 'Exportaciones de cada región sin efecto de precios; permite ver si crecen en volumen.',
'bcch-exportaciones-bienes-regional-real-trimestral': 'Exportaciones de bienes de cada región por trimestre, sin efecto de precios.',
'bcch-exportaciones-regional-participacion': 'Qué parte de las exportaciones del país sale de cada región; muestra la concentración exportadora.',
# Banco Central: precios, tasas y mercados
'bcch-uf': 'Valor diario de la UF, unidad que se reajusta con la inflación; se usa en créditos hipotecarios, arriendos y contratos.',
'bcch-tpm': 'Tasa que fija el Banco Central para controlar la inflación; influye en todas las tasas de créditos.',
'bcch-bcp-10': 'Rendimiento de los bonos del Banco Central a 10 años; refleja el costo del financiamiento de largo plazo.',
'bcch-tasa-consumo': 'Interés promedio que cobran los bancos en créditos de consumo; muestra cuán caro es endeudarse.',
'bcch-tasa-vivienda': 'Interés promedio de los créditos hipotecarios en UF; determina el dividendo de quien compra vivienda.',
'bcch-expectativa-inflacion-11m': 'Inflación que esperan los economistas para dentro de un año; el Banco Central la sigue de cerca.',
'bcch-expectativa-inflacion-23m': 'Inflación que esperan los economistas a dos años; indica si confían en la meta de 3% del Banco Central.',
'bcch-tcr': 'Precio relativo de Chile frente a sus socios comerciales; si sube, Chile está más barato y exporta con más ventaja.',
'bcch-euro-dolar': 'Cuántos euros vale un dólar; referencia del valor del dólar en el mundo.',
'bcch-precio-cobre': 'Precio internacional del cobre, principal exportación de Chile; afecta el dólar, los ingresos fiscales y el crecimiento.',
'bcch-reservas': 'Dólares y otros activos externos del Banco Central; son el colchón del país ante crisis.',
'bcch-balanza-comercial': 'Exportaciones menos importaciones de bienes cada mes; positivo significa que Chile vende más de lo que compra.',
'bcch-exportaciones-cobre': 'Valor mensual de las exportaciones de cobre; la mayor fuente de dólares del país.',
'bcch-exportaciones-industriales': 'Valor mensual de exportaciones de productos industriales (alimentos procesados, celulosa, químicos).',
'bcch-importaciones': 'Valor mensual de las compras de bienes al exterior; sube cuando la demanda interna se fortalece.',
'bcch-cuenta-corriente-pib': 'Saldo de las transacciones con el exterior en 12 meses como % del PIB; un déficit alto implica depender de financiamiento externo.',
'bcch-deuda-externa-pib': 'Lo que el país (Estado, empresas y bancos) debe al exterior, como % del PIB.',
'bcch-deuda-empresas-pib': 'Deuda de las empresas no financieras como % del PIB; indica su vulnerabilidad ante alzas de tasas.',
'bcch-deuda-hogares-ingreso': 'Deuda total de los hogares sobre su ingreso disponible; mide cuán endeudadas están las familias.',
'bcch-deuda-hogares-pib': 'Deuda total de los hogares como % del PIB.',
'bcch-deuda-hogares-consumo': 'Deuda bancaria de consumo de los hogares sobre su ingreso; la parte más cara de su endeudamiento.',
'bcch-deuda-hogares-hipotecaria': 'Deuda hipotecaria de los hogares sobre su ingreso; la mayor parte de la deuda familiar.',
'bcch-deuda-hogares-no-bancaria': 'Deuda de los hogares con casas comerciales, cajas y cooperativas sobre su ingreso.',
'bcch-ahorro-hogares': 'Qué parte de su ingreso disponible ahorran los hogares; cae cuando consumen más de lo que ganan.',
'bcch-ipv': 'Evolución de los precios de las viviendas en Chile; muestra cuánto se encarece comprar casa.',
'bcch-ipv-casas': 'Evolución de los precios de las casas.', 'bcch-ipv-departamentos': 'Evolución de los precios de los departamentos.',
'bcch-ipv-nuevas': 'Evolución de los precios de las viviendas nuevas.', 'bcch-ipv-usadas': 'Evolución de los precios de las viviendas usadas.',
'bcch-ipv-zona-centro': 'Evolución de los precios de vivienda en la zona centro (incluye Santiago).',
'bcch-ipv-zona-norte': 'Evolución de los precios de vivienda en la zona norte.', 'bcch-ipv-zona-sur': 'Evolución de los precios de vivienda en la zona sur.',
'dolar-observado': 'Precio diario del dólar en pesos; afecta precios de importados, combustibles y la inflación.',
# INE
'ipc-general-indice': 'Nivel del índice de precios al consumidor; sirve para pasar montos de un año a pesos de otro.',
'ipc-general-variacion-12m': 'Inflación: cuánto subieron los precios en un año; la meta del Banco Central es 3%.',
'ipc-general-variacion-mensual': 'Cuánto subieron los precios en el último mes; el dato que se publica cada día 8.',
'ipc-arriendo-indice': 'Nivel de precios de los arriendos dentro del IPC.',
'ipc-arriendo-variacion-12m': 'Cuánto subieron los arriendos en un año; pesa mucho en el presupuesto de quienes arriendan.',
'ir-indice': 'Evolución de los sueldos nominales por hora; muestra cómo crecen las remuneraciones antes de la inflación.',
'ir-variacion-12m': 'Cuánto subieron los sueldos nominales en un año.',
'ir-real-indice': 'Evolución de los sueldos descontada la inflación; mide el poder de compra de los salarios.',
'ir-real-variacion-12m': 'Cuánto creció el poder de compra de los sueldos en un año; si es negativo, los precios suben más que los salarios.',
'icl-indice': 'Evolución de lo que cuesta a las empresas cada hora de trabajo (sueldos y otros costos).',
'icl-variacion-12m': 'Cuánto subió en un año el costo por hora de trabajo para las empresas.',
'ine-ipi-industrial': 'Producción física de la industria (minería, manufactura y servicios básicos); se publica antes que el Imacec.',
'ine-ipman-manufacturera': 'Producción física de la manufactura cada mes.',
'ine-ipmin-minera': 'Producción física de la minería cada mes; muy dependiente del cobre.',
'ine-ipega-electricidad-gas-agua': 'Producción física de electricidad, gas y agua cada mes.',
'esi-ingreso-medio-nacional': 'Ingreso mensual promedio del trabajo principal de los ocupados (2010-2021).',
'esi-ingreso-medio-regional': 'Ingreso mensual promedio del trabajo principal en cada región (2010-2021); muestra brechas salariales regionales.',
'ine-poblacion-proyectada-nacional': 'Cuántas personas viven en Chile según el INE, con proyecciones; base para calcular indicadores por habitante.',
'ine-poblacion-proyectada-region-base2024': 'Población de cada región según el INE (base Censo 2024); base para tasas regionales por habitante.',
'ine-poblacion-proyectada-comuna': 'Población de cada comuna por año según el INE (base Censo 2017); permite calcular tasas comunales.',
'ine-pct-0-14-proyectada-comuna': 'Qué parte de la población comunal son niños de 0 a 14 años; indica demanda de colegios y salas cuna.',
'ine-pct-65mas-proyectada-comuna': 'Qué parte de la población comunal tiene 65 años o más; indica el envejecimiento de la comuna.',
'ine-viviendas-autorizadas-comuna': 'Viviendas con permiso de edificación aprobado; anticipa la construcción de nuevas viviendas en la comuna.',
'ine-viviendas-autorizadas-por-mil-comuna': 'Viviendas autorizadas por cada mil habitantes; permite comparar el dinamismo inmobiliario entre comunas.',
# Censo 2024
'censo2024-poblacion-comuna': 'Personas censadas en la comuna en 2024; el conteo más completo de población.',
'censo2024-hombres-comuna': 'Hombres censados en la comuna en 2024.', 'censo2024-mujeres-comuna': 'Mujeres censadas en la comuna en 2024.',
'censo2024-hogares-comuna': 'Número de hogares en la comuna en 2024.', 'censo2024-viviendas-comuna': 'Viviendas censadas en la comuna en 2024.',
'censo2024-viviendas-ocupadas-comuna': 'Viviendas particulares con gente viviendo en ellas en 2024.',
'censo2024-personas-por-hogar-comuna': 'Tamaño promedio de los hogares; baja cuando hay más personas que viven solas.',
'censo2024-razon-hombre-mujer-comuna': 'Hombres por cada 100 mujeres; se aleja de 100 en comunas mineras o muy envejecidas.',
'censo2024-indice-envejecimiento-comuna': 'Personas de 65 años o más por cada 100 menores de 15; sobre 100 hay más mayores que niños.',
'censo2024-poblacion-0-14-comuna': 'Niños de 0 a 14 años en la comuna en 2024.', 'censo2024-poblacion-15-64-comuna': 'Personas en edad de trabajar (15 a 64 años) en la comuna en 2024.',
'censo2024-poblacion-65mas-comuna': 'Personas de 65 años o más en la comuna en 2024.',
'censo2024-pct-0-14-comuna': 'Qué parte de la población comunal son niños de 0 a 14 años.', 'censo2024-pct-15-64-comuna': 'Qué parte de la población comunal está en edad de trabajar.',
'censo2024-pct-65mas-comuna': 'Qué parte de la población comunal tiene 65 años o más; mide el envejecimiento.',
'censo2024-inmigrantes-comuna': 'Personas nacidas en otro país que viven en la comuna.', 'censo2024-pct-inmigrantes-comuna': 'Qué parte de la población comunal nació en otro país.',
'censo2024-pueblos-originarios-comuna': 'Personas que se consideran parte de un pueblo originario.', 'censo2024-pct-pueblos-originarios-comuna': 'Qué parte de la población comunal se considera de un pueblo originario.',
'censo2024-escolaridad-promedio-comuna': 'Años de estudio promedio de la población; resume el nivel educativo de la comuna.',
'censo2024-escolaridad-18mas-comuna': 'Años de estudio promedio de los adultos; indicador clásico de capital humano.',
'censo2024-pct-educacion-superior-comuna': 'Qué parte de la población llegó a la educación superior.', 'censo2024-pct-alfabetismo-comuna': 'Qué parte de la población sabe leer y escribir.',
'censo2024-pct-discapacidad-comuna': 'Qué parte de la población tiene alguna discapacidad; orienta servicios de apoyo.',
'censo2024-pct-hacinamiento-comuna': 'Viviendas donde viven demasiadas personas por dormitorio; señal de déficit habitacional.',
'censo2024-pct-viviendas-desocupadas-comuna': 'Viviendas sin moradores (en venta, arriendo o de temporada); alto en comunas de veraneo.',
'censo2024-paridez-media-comuna': 'Hijos que han tenido en promedio las mujeres de 15 a 49 años.',
'censo2024-asistencia-neta-parvularia-comuna': 'Qué parte de los niños en edad preescolar asiste a educación parvularia.',
'censo2024-asistencia-neta-basica-comuna': 'Qué parte de los niños en edad de básica asiste al nivel que le corresponde.',
'censo2024-asistencia-neta-media-comuna': 'Qué parte de los jóvenes en edad de media asiste al nivel que le corresponde; mide rezago y deserción.',
'censo2024-asistencia-neta-superior-comuna': 'Qué parte de los jóvenes de 18 a 24 años asiste a la educación superior.',
# Encuestas y registros comunales
'casen-pobreza-ingresos-comunal': 'Porcentaje de personas con ingresos bajo la línea de pobreza, estimado por comuna; el dato social más buscado.',
'casen-pobreza-multidimensional-comunal': 'Porcentaje de personas con carencias en educación, salud, trabajo, vivienda o redes, más allá del ingreso.',
'enusc-victimizacion-violenta-comuna': 'Porcentaje de hogares que sufrió un delito violento en el año, estimado por comuna.',
'vitales-nacimientos-comuna': 'Nacidos vivos de madres que viven en la comuna.', 'vitales-defunciones-comuna': 'Muertes de residentes de la comuna en el año.',
'vitales-natalidad-comuna': 'Nacimientos por cada mil habitantes; permite comparar la natalidad entre comunas.',
'vitales-mortalidad-general-comuna': 'Muertes por cada mil habitantes; es más alta en comunas envejecidas.',
'vitales-mortalidad-infantil-comuna': 'Muertes de menores de un año por cada mil nacidos vivos; indicador clásico de salud y desarrollo.',
'mineduc-matricula-total-comuna': 'Estudiantes matriculados en colegios de la comuna.', 'mineduc-matricula-publica-comuna': 'Estudiantes en colegios municipales o de Servicios Locales de Educación.',
'mineduc-pct-matricula-publica-comuna': 'Qué parte de los estudiantes va a la educación pública; muestra el peso de lo público en la comuna.',
'mineduc-establecimientos-comuna': 'Colegios con estudiantes matriculados en la comuna.',
'sii-empresas-comuna': 'Empresas registradas en la comuna; mide la actividad económica local.',
'sii-trabajadores-dependientes-comuna': 'Trabajadores con contrato informados por empresas de la comuna (según domicilio de la empresa).',
'sii-ventas-comuna': 'Ventas totales de las empresas de la comuna en UF; aproxima el tamaño de su economía.',
'sii-ventas-por-empresa-comuna': 'Ventas promedio de cada empresa de la comuna; indica si predominan negocios grandes o pequeños.',
'sii-ventas-por-trabajador-comuna': 'Ventas por cada trabajador dependiente; aproxima la productividad de las empresas de la comuna.',
'sinim-ingresos-municipales': 'Todo lo que recibe el municipio en el año; define cuánto puede gastar en servicios.',
'sinim-ingresos-municipales-per-capita': 'Presupuesto del municipio por habitante; muestra las enormes diferencias de recursos entre comunas.',
'sinim-ingresos-propios-permanentes-per-capita': 'Ingresos que genera el propio municipio (patentes, contribuciones, permisos) por habitante.',
'sinim-participacion-ipp-ingreso-total': 'Qué parte del presupuesto municipal viene de ingresos propios; mide la autonomía financiera.',
'sinim-participacion-fcm-ingreso-total': 'Qué parte del presupuesto municipal viene del Fondo Común Municipal, que redistribuye entre comunas.',
'sinim-dependencia-fcm': 'Cuánto depende el municipio del Fondo Común Municipal frente a sus ingresos propios; alto en comunas pobres.',
'sinim-gastos-municipales': 'Todo lo que gasta el municipio en el año.',
'sinim-gasto-municipal-per-capita': 'Gasto del municipio por habitante; compara cuántos recursos recibe cada vecino en servicios.',
'sinim-gasto-educacion-municipal': 'Gasto del municipio en educación.', 'sinim-gasto-salud-municipal': 'Gasto del municipio en atención primaria de salud.',
'sinim-aporte-municipal-educacion': 'Cuánto del presupuesto municipal se traspasa a educación; muestra el esfuerzo propio por sostener los colegios.',
'sinim-participacion-inversion-gasto-total': 'Qué parte del gasto municipal es inversión (obras, equipamiento) y no gasto corriente.',
# Finanzas públicas
'dipres-gc-ingresos-totales-mmclp': 'Todo lo que recauda el Gobierno Central en el año.', 'dipres-gc-ingresos-totales-pib': 'Ingresos del Gobierno Central como % del PIB; muestra el tamaño del Estado por el lado de los ingresos.',
'dipres-gc-ingresos-totales-trimestral': 'Ingresos del Gobierno Central cada trimestre.',
'dipres-gc-ingresos-tributarios-mmclp': 'Recaudación de impuestos del Gobierno Central.', 'dipres-gc-ingresos-tributarios-pib': 'Impuestos recaudados como % del PIB, la «carga tributaria».',
'dipres-gc-ingresos-tributarios-trimestral': 'Recaudación de impuestos cada trimestre.',
'dipres-gc-gastos-totales-mmclp': 'Todo lo que gasta el Gobierno Central en el año.', 'dipres-gc-gastos-totales-pib': 'Gasto del Gobierno Central como % del PIB; mide el tamaño del Estado.',
'dipres-gc-gastos-totales-trimestral': 'Gasto del Gobierno Central cada trimestre.',
'dipres-gc-balance-mmclp': 'Ingresos menos gastos del Gobierno Central; negativo es déficit.', 'dipres-gc-balance-pib': 'Déficit o superávit fiscal como % del PIB; muestra si el Estado gasta más de lo que recauda.',
'dipres-gc-balance-trimestral': 'Déficit o superávit del Gobierno Central cada trimestre.',
'dipres-deuda-bruta-gc-mmclp': 'Deuda total del Gobierno Central en pesos.', 'dipres-deuda-bruta-gc-pib': 'Deuda total del Gobierno Central como % del PIB; mide la sostenibilidad fiscal.',
'hacienda-deuda-bruta-gc-mmclp': 'Deuda total del Gobierno Central al cierre de cada año, en pesos.', 'hacienda-deuda-bruta-gc-musd': 'Deuda total del Gobierno Central al cierre de cada año, en dólares.',
'hacienda-deuda-bruta-gc-pib': 'Deuda total del Gobierno Central como % del PIB al cierre de cada año.',
'hacienda-deuda-neta-gc-mmclp': 'Deuda del Gobierno Central menos sus activos financieros, en pesos.', 'hacienda-deuda-neta-gc-musd': 'Deuda del Gobierno Central menos sus activos financieros, en dólares.',
'hacienda-deuda-neta-gc-pib': 'Deuda neta de activos como % del PIB; negativa significa que el Estado tiene más ahorros que deudas.',
# Pensiones
'sp-afiliados-nacional': 'Personas afiliadas a una AFP; casi todos los que alguna vez cotizaron.', 'sp-afiliados-regional': 'Personas afiliadas a una AFP en cada región.',
'sp-cotizantes-nacional': 'Afiliados que efectivamente cotizaron en el mes; muestra cuántos ahorran para su pensión.',
'sp-cotizantes-regional': 'Afiliados que cotizaron en el mes, por región.',
'sp-ingreso-imponible-nacional': 'Sueldo promedio sobre el que se cotiza; determina cuánto se ahorra para la pensión.',
'sp-ingreso-imponible-regional': 'Sueldo promedio sobre el que se cotiza, por región.',
'sp-pension-promedio-nacional': 'Monto promedio de las pensiones pagadas por el sistema de AFP en el mes.', 'sp-pension-promedio-regional': 'Monto promedio de las pensiones pagadas, por región.',
'sp-pension-vejez-edad-promedio-nacional': 'Pensión promedio de quienes se jubilaron por edad; la cifra central del debate de pensiones.',
'sp-pension-vejez-edad-promedio-regional': 'Pensión promedio de vejez por edad en cada región.',
'sp-pensiones-pagadas-numero-nacional': 'Número de pensiones pagadas en el mes por el sistema de AFP.', 'sp-pensiones-pagadas-numero-regional': 'Número de pensiones pagadas en el mes, por región.',
# CMF y regionales varias
'cmf-mora90-consumo-regional': 'Créditos de consumo con más de 90 días de atraso en cada región; señal de estrés financiero de los hogares.',
'cmf-mora90-vivienda-regional': 'Créditos hipotecarios con más de 90 días de atraso en cada región.',
'cmf-mora90-comercial-regional': 'Créditos a empresas con más de 90 días de atraso en cada región.',
'cmf-mora-menor90-consumo-regional': 'Créditos de consumo con atraso de menos de 90 días en cada región; anticipa la mora más grave.',
'cmf-mora-menor90-vivienda-regional': 'Créditos hipotecarios con atraso de menos de 90 días en cada región.',
'cmf-mora-menor90-comercial-regional': 'Créditos a empresas con atraso de menos de 90 días en cada región.',
'cobre-produccion-region': 'Toneladas de cobre producidas en cada región; muestra dónde está la minería.',
'cobre-concentrados-region': 'Cobre producido como concentrado (para fundir) en cada región.', 'cobre-catodos-sxew-region': 'Cobre producido como cátodos por electro-obtención en cada región.',
'desembarque-pesquero-region': 'Toneladas de pesca y acuicultura en cada región.', 'desembarque-artesanal-region': 'Toneladas desembarcadas por la pesca artesanal en cada región.',
'desembarque-industrial-region': 'Toneladas desembarcadas por la pesca industrial en cada región.', 'cosecha-acuicultura-region': 'Toneladas cosechadas en centros de cultivo (sobre todo salmón) en cada región.',
'capacidad-generacion-region': 'Potencia eléctrica instalada en cada región.', 'capacidad-ernc-region': 'Potencia instalada de energías renovables no convencionales (solar, eólica, etc.) en cada región.',
'consumo-electricidad-region': 'Electricidad consumida en cada región.', 'consumo-energia-final-region': 'Energía total consumida en cada región (electricidad, combustibles y otras).',
'emisiones-gei-region': 'Gases de efecto invernadero emitidos en cada región.', 'emisiones-gei-per-capita-region': 'Emisiones de gases de efecto invernadero por habitante en cada región.',
'dias-calurosos-region': 'Días al año con temperaturas altas en cada región; indicador de cambio climático.',
'temperatura-media-region': 'Temperatura promedio del año en cada región.', 'precipitacion-anual-region': 'Lluvia caída en el año en cada región; muestra sequía o años lluviosos.',
'poblacion-region': 'Personas que viven en cada región.', 'densidad-poblacional-region': 'Habitantes por kilómetro cuadrado en cada región.',
'poblacion-ylt15-region': 'Qué parte de la población de cada región tiene menos de 15 años.', 'poblacion-y15t64-region': 'Qué parte de la población de cada región está en edad de trabajar.',
'poblacion-yge65-region': 'Qué parte de la población de cada región tiene 65 años o más.',
'dependencia-ylt15-region': 'Niños por cada 100 personas en edad de trabajar en cada región.', 'dependencia-yge65-region': 'Mayores de 64 por cada 100 personas en edad de trabajar; presiona pensiones y salud.',
'dependencia-ylt15ge65-region': 'Niños y mayores por cada 100 personas en edad de trabajar en cada región.',
'migracion-interna-neta-region': 'Personas que llegan desde otras regiones menos las que se van, como % de la población.',
'migracion-internacional-region': 'Inmigrantes llegados desde el extranjero como % de la población de cada región.',
'esperanza-vida-region': 'Años que se espera viva una persona al nacer, por región.', 'esperanza-vida-hombres-region': 'Esperanza de vida al nacer de los hombres, por región.',
'esperanza-vida-mujeres-region': 'Esperanza de vida al nacer de las mujeres, por región.',
'matricula-15-19-region': 'Qué parte de los jóvenes de 15 a 19 años estudia, por región.', 'matricula-20-29-region': 'Qué parte de las personas de 20 a 29 años estudia, por región.',
'nivel-educacional-0t2-region': 'Adultos de 25 a 64 años que solo llegaron a básica, por región.', 'nivel-educacional-3_4-region': 'Adultos de 25 a 64 años cuyo máximo nivel es la educación media, por región.',
'nivel-educacional-5t8-region': 'Adultos de 25 a 64 años con educación terciaria, por región.',
'ocupados-region': 'Personas con empleo en cada región.', 'tasa-empleo-region': 'Ocupados como % de la población en cada región.',
'desocupacion-regional': 'Desempleo de cada región en la medición de la OCDE (15 a 64 años); comparable con regiones de otros países.',
'ingreso-disponible-hogares-region': 'Ingreso que les queda a los hogares por persona tras impuestos y transferencias, por región; comparable con la OCDE.',
'pib-regional-corriente': 'Producción de cada región a precios de cada año (medición OCDE).', 'pib-regional-real': 'Producción de cada región sin efecto de precios (medición OCDE).',
'pib-regional-per-capita': 'Producción por habitante de cada región en dólares PPA; comparable con regiones de otros países.',
'pib-regional-real-per-capita': 'Producción por habitante de cada región sin efecto de precios.', 'pib-regional-usd-ppa': 'Producción de cada región en dólares PPA.',
'productividad-laboral-region': 'Producción por trabajador en cada región; explica gran parte de las diferencias de ingreso.',
'productividad-laboral-real-region': 'Producción por trabajador en cada región, sin efecto de precios.',
'vab-regional-corriente': 'Valor agregado total de cada región a precios de cada año.',
'exportaciones-regionales-usd': 'Exportaciones de bienes de cada región en dólares.', 'exportaciones-regionales-per-capita': 'Exportaciones por habitante de cada región; muestra cuán abierta al exterior es su economía.',
}

# Internacionales: texto + nota de comparabilidad
INT = {
'acceso-electricidad-bm': 'Qué parte de la población tiene electricidad.', 'agua-potable-basica-bm': 'Qué parte de la población tiene agua potable básica.',
'ahorro-bruto-pib-bm': 'Ahorro del país como % del PIB; financia la inversión sin depender del exterior.',
'areas-protegidas-bm': 'Qué parte del territorio terrestre y marino está protegida.',
'balance-ajustado-ciclo-fmi': 'Balance fiscal descontando el efecto del ciclo económico; muestra la postura fiscal de fondo.',
'balance-gobierno-central-pib-bm': 'Superávit o déficit del gobierno central como % del PIB.', 'balance-gobierno-general-fmi': 'Superávit o déficit del gobierno general como % del PIB.',
'balance-primario-ajustado-ciclo-fmi': 'Balance fiscal sin intereses de la deuda y sin efecto del ciclo.', 'balance-primario-gobierno-general-fmi': 'Balance fiscal sin contar el pago de intereses de la deuda.',
'banda-ancha-fija-bm': 'Conexiones de internet fijo por cada 100 habitantes.', 'camas-hospitalarias-bm': 'Camas de hospital por cada mil habitantes; mide capacidad del sistema de salud.',
'capitalizacion-bursatil-pib-bm': 'Valor de las empresas en bolsa como % del PIB; mide el tamaño del mercado de capitales.',
'cartera-vencida-bancos-bm': 'Préstamos bancarios impagos sobre el total; mide la salud de la banca.',
'consumo-electrico-per-capita-bm': 'Electricidad consumida por habitante.', 'consumo-gobierno-pib-bm': 'Consumo del Estado como % del PIB.', 'consumo-hogares-pib-bm': 'Consumo de los hogares como % del PIB.',
'credito-privado-pib-bm': 'Crédito a empresas y hogares como % del PIB; mide la profundidad financiera.',
'cuenta-corriente-pib-bm': 'Saldo de las transacciones con el exterior como % del PIB.', 'cuenta-corriente-pib-fmi': 'Saldo de las transacciones con el exterior como % del PIB, con proyecciones.',
'cuenta-corriente-usd-fmi': 'Saldo de las transacciones con el exterior en dólares.',
'desempleo': 'Tasa de desempleo estimada por la OIT.', 'desempleo-fmi': 'Tasa de desempleo anual, con proyecciones.',
'desempleo-juvenil-bm': 'Desempleo de jóvenes de 15 a 24 años; suele duplicar la tasa general.', 'desempleo-mujeres-bm': 'Desempleo de las mujeres.',
'desocupacion-cepal': 'Tasa de desocupación anual.', 'desocupacion-mujeres-cepal': 'Tasa de desocupación anual de las mujeres.',
'deuda-bruta-gobierno-general-fmi': 'Deuda total del gobierno general como % del PIB.', 'deuda-neta-gobierno-general-fmi': 'Deuda del gobierno general menos sus activos financieros, como % del PIB.',
'deuda-empresas-no-financieras-pib-fmi': 'Deuda de las empresas no financieras como % del PIB.', 'deuda-hogares-pib-fmi': 'Deuda de los hogares como % del PIB.',
'deuda-privada-pib-fmi': 'Deuda de hogares y empresas como % del PIB.', 'deuda-externa-pib-cepal': 'Deuda externa del país como % del PIB.',
'deuda-publica-gobierno-central-pib-cepal': 'Deuda pública del gobierno central como % del PIB.',
'electricidad-fosil-bm': 'Qué parte de la electricidad se genera con petróleo, gas o carbón.', 'electricidad-renovable-bm': 'Qué parte de la electricidad se genera con fuentes renovables.',
'emisiones-co2-per-capita-bm': 'Emisiones de gases de efecto invernadero por habitante.', 'emisiones-gei-total-bm': 'Emisiones totales de gases de efecto invernadero del país.',
'empleo-informal-cepal': 'Qué parte del empleo es informal.', 'empleo-poblacion-bm': 'Qué parte de la población de 15 años o más tiene empleo.',
'empleo-vulnerable-bm': 'Trabajadores por cuenta propia y familiares no remunerados; empleo con menos protección.',
'energia-renovable-consumo-bm': 'Qué parte de la energía consumida es renovable.',
'esperanza-vida-bm': 'Años que se espera viva una persona al nacer.', 'esperanza-vida-hombres-bm': 'Esperanza de vida al nacer de los hombres.', 'esperanza-vida-mujeres-bm': 'Esperanza de vida al nacer de las mujeres.',
'exportaciones-minerales-metales-bm': 'Qué parte de las exportaciones de bienes son minerales y metales; mide la dependencia del cobre.',
'exportaciones-pib': 'Exportaciones como % del PIB; mide la apertura comercial.', 'importaciones-pib-bm': 'Importaciones como % del PIB.',
'factor-conversion-ppa-fmi': 'Pesos que compran lo mismo que un dólar en EE.UU.; sirve para comparar niveles de vida.',
'fecundidad-bm': 'Hijos que tendría en promedio una mujer; bajo 2,1 la población deja de reemplazarse.',
'gasto-educacion-pib-bm': 'Gasto público en educación como % del PIB.', 'gasto-educacion-publico-pib-cepal': 'Gasto del gobierno central en educación como % del PIB.',
'gasto-gobierno-central-pib-bm': 'Gasto del gobierno central como % del PIB.', 'gasto-gobierno-general-fmi': 'Gasto del gobierno general como % del PIB.',
'gasto-id-pib-bm': 'Gasto en investigación y desarrollo como % del PIB; Chile está muy por debajo de la OCDE.',
'gasto-proteccion-social-pib-cepal': 'Gasto del gobierno central en protección social (pensiones, subsidios) como % del PIB.',
'gasto-salud-bolsillo-bm': 'Qué parte del gasto en salud pagan directamente las personas; alto significa menos protección financiera.',
'gasto-salud-pib-bm': 'Gasto total en salud como % del PIB.', 'gasto-salud-publico-pib-cepal': 'Gasto del gobierno central en salud como % del PIB.',
'gasto-social-pib-cepal': 'Gasto social del gobierno central como % del PIB.',
'gini': 'Desigualdad de ingresos de 0 (todos iguales) a 100 (uno lo tiene todo).', 'gini-cepal': 'Desigualdad de ingresos de 0 (todos iguales) a 1 (uno lo tiene todo).',
'indice-desempeno-logistico-bm': 'Calidad de puertos, aduanas y transporte de carga, de 1 a 5.',
'inflacion-fin-de-periodo-fmi': 'Inflación de diciembre a diciembre, con proyecciones.', 'inflacion-fmi': 'Inflación promedio del año, con proyecciones.', 'inflacion-ipc': 'Inflación anual del IPC.',
'ingreso-nacional-per-capita-atlas-bm': 'Ingreso nacional por habitante en dólares; el Banco Mundial lo usa para clasificar países por nivel de ingreso.',
'ingreso-quintil-1-bm': 'Qué parte del ingreso total recibe el 20% más pobre.', 'ingreso-quintil-1-cepal': 'Qué parte del ingreso total recibe el 20% más pobre.',
'ingreso-quintil-5-bm': 'Qué parte del ingreso total recibe el 20% más rico.', 'ingreso-quintil-5-cepal': 'Qué parte del ingreso total recibe el 20% más rico.',
'ingresos-gobierno-central-pib-bm': 'Ingresos del gobierno central como % del PIB.', 'ingresos-gobierno-general-fmi': 'Ingresos del gobierno general como % del PIB.',
'ingresos-recursos-naturales-pib-cepal': 'Ingresos fiscales que vienen de la minería; muestra cuánto depende el fisco del cobre.',
'ingresos-tributarios-gobierno-central-pib-bm': 'Impuestos recaudados como % del PIB.', 'ingresos-tributarios-pib-cepal': 'Carga tributaria: impuestos recaudados como % del PIB.',
'inversion-extranjera-directa-pib-bm': 'Inversión de empresas extranjeras que llega al país, como % del PIB.', 'inversion-fija-pib-bm': 'Inversión en capital fijo como % del PIB.',
'investigadores-id-bm': 'Investigadores dedicados a I+D por millón de habitantes.',
'jovenes-ni-estudian-ni-trabajan-bm': 'Jóvenes que no estudian, no trabajan ni se capacitan (los «nini»).',
'material-particulado-pm25-bm': 'Contaminación por partículas finas en el aire; dañina para la salud respiratoria.',
'matricula-secundaria-bm': 'Matriculados en educación secundaria sobre la población en edad de cursarla.', 'matricula-terciaria-bm': 'Matriculados en educación superior sobre la población en edad de cursarla.',
'medicos-bm': 'Médicos por cada mil habitantes.', 'mortalidad-infantil-bm': 'Muertes de menores de un año por cada mil nacidos vivos.',
'mortalidad-materna-bm': 'Muertes de mujeres por causas del embarazo o parto por cada 100 mil nacidos vivos.', 'mortalidad-menores-5-bm': 'Muertes de menores de 5 años por cada mil nacidos vivos.',
'mortalidad-suicidio-bm': 'Muertes por suicidio por cada 100 mil habitantes; indicador de salud mental.',
'mujeres-parlamento-bm': 'Qué parte de los escaños del Congreso ocupan mujeres.', 'natalidad-bm': 'Nacimientos por cada mil habitantes.',
'migracion-neta-bm': 'Inmigrantes menos emigrantes en cinco años.',
'participacion-50-inferior-ingreso-nacional-cepal': 'Qué parte del ingreso nacional recibe la mitad más pobre de la población.',
'participacion-top1-ingreso-nacional-cepal': 'Qué parte del ingreso nacional recibe el 1% más rico; mide la concentración en la cima.',
'participacion-laboral-bm': 'Qué parte de la población de 15 años o más trabaja o busca trabajo.', 'participacion-laboral-cepal': 'Qué parte de la población en edad de trabajar trabaja o busca trabajo.',
'participacion-laboral-mujeres-bm': 'Qué parte de las mujeres de 15 años o más trabaja o busca trabajo.', 'participacion-laboral-mujeres-cepal': 'Qué parte de las mujeres en edad de trabajar trabaja o busca trabajo.',
'participacion-trabajo-pib-cepal': 'Qué parte del PIB va a remunerar el trabajo (el resto va al capital).',
'pib-crecimiento-bm': 'Crecimiento anual de la economía.', 'pib-crecimiento-real': 'Crecimiento anual de la economía, con proyecciones.',
'importaciones-energia-netas-bm': 'Qué parte de la energía que usa el país se importa; mide la dependencia energética.',
'pib-per-capita-ppa-fmi': 'Producción por habitante ajustada por costo de vida, con proyecciones; mide el nivel de vida.',
'pib-per-capita-ppa': 'Producción por habitante ajustada por costo de vida; la medida estándar para comparar niveles de vida.',
'pib-per-capita-usd-bm': 'Producción por habitante en dólares a tipo de cambio de mercado.', 'pib-per-capita-usd-fmi': 'Producción por habitante en dólares, con proyecciones.',
'pib-por-habitante-cepal': 'Producción por habitante sin efecto de precios.', 'pib-ppa-fmi': 'Tamaño de la economía ajustado por costo de vida.',
'pib-usd-corrientes-bm': 'Tamaño de la economía en dólares.', 'pib-usd-fmi': 'Tamaño de la economía en dólares, con proyecciones.',
'poblacion-65-mas-bm': 'Qué parte de la población tiene 65 años o más.', 'poblacion-crecimiento-bm': 'Cuánto crece la población cada año.',
'poblacion-fmi': 'Población del país, con proyecciones.', 'poblacion-total-bm': 'Población del país.', 'poblacion-urbana-bm': 'Qué parte de la población vive en ciudades.',
'pobreza-3-00-usd-bm': 'Pobreza extrema internacional: vivir con menos de US$ 3 diarios.', 'pobreza-cepal': 'Porcentaje de personas en pobreza con la medición de CEPAL.',
'pobreza-extrema-cepal': 'Porcentaje de personas en pobreza extrema con la medición de CEPAL.', 'pobreza-linea-nacional-bm': 'Porcentaje de personas bajo la línea de pobreza oficial de Chile.',
'pobreza-multidimensional-cepal': 'Porcentaje de personas con carencias en varias dimensiones, no solo de ingreso.',
'productividad-por-ocupado-bm': 'Producción por trabajador; explica la mayor parte de las diferencias de ingreso entre países.',
'razon-ingreso-q5-q1-cepal': 'Cuántas veces gana el 20% más rico respecto del 20% más pobre.',
'rentas-recursos-naturales-pib-bm': 'Ganancias por explotar recursos naturales como % del PIB.',
'reservas-internacionales-bm': 'Reservas internacionales del país en dólares.', 'reservas-sobre-deuda-corto-plazo-fmi': 'Reservas sobre la deuda externa que vence en un año; sobre 1 es cómodo.',
'reservas-sobre-dinero-amplio-fmi': 'Reservas sobre el dinero en la economía; mide la protección ante salidas de capital.',
'reservas-sobre-importaciones-fmi': 'Cuántos meses de importaciones se podrían pagar con las reservas.', 'reservas-sobre-metrica-ara-fmi': 'Reservas sobre el nivel adecuado que recomienda el FMI; entre 1 y 1,5 se considera suficiente.',
'salario-medio-real-cepal': 'Evolución del poder de compra del salario promedio.', 'salario-minimo-real-cepal': 'Evolución del poder de compra del salario mínimo.',
'secundaria-completa-poblacion-bm': 'Adultos de 25 años o más con al menos educación secundaria completa.', 'universitaria-completa-poblacion-bm': 'Adultos de 25 años o más con al menos un título universitario.',
'superficie-forestal-bm': 'Qué parte del territorio está cubierta por bosques.',
'terminos-de-intercambio-bm': 'Precio de lo que Chile exporta frente a lo que importa; sube con el precio del cobre.',
'tipo-de-cambio-real-efectivo-bm': 'Valor real del peso frente a los socios comerciales.', 'usuarios-internet-bm': 'Qué parte de la población usa internet.',
'valor-agregado-agricultura-pib-bm': 'Peso de la agricultura, silvicultura y pesca en el PIB.', 'valor-agregado-industria-pib-bm': 'Peso de la industria (con minería y construcción) en el PIB.',
'valor-agregado-manufactura-pib-bm': 'Peso de la manufactura en el PIB.',
'wgi-calidad-regulatoria-bm': 'Percepción de que el Estado regula bien y favorece al sector privado.', 'wgi-control-corrupcion-bm': 'Percepción de cuánto se controla la corrupción.',
'wgi-efectividad-gobierno-bm': 'Percepción de la calidad de los servicios públicos y de las políticas.', 'wgi-estabilidad-politica-bm': 'Percepción de riesgo de inestabilidad política o violencia.',
'wgi-estado-derecho-bm': 'Percepción de respeto a las leyes, contratos y tribunales.', 'wgi-voz-rendicion-cuentas-bm': 'Percepción de libertad de expresión, prensa y elecciones.',
}
SRC_ID = {'desempleo': 'bm', 'gini': 'bm', 'exportaciones-pib': 'bm', 'inflacion-ipc': 'bm', 'pib-per-capita-ppa': 'bm', 'pib-crecimiento-real': 'fmi'}
SUF = {'bm': ' Comparable entre países (Banco Mundial).', 'fmi': ' Comparable entre países (FMI).', 'cepal': ' Comparable en América Latina (CEPAL).'}


def explain(d):
    i, t = d['id'], d['title']
    if i in E: return E[i]
    if i in INT:
        s = SRC_ID.get(i) or i.rsplit('-', 1)[-1]
        return INT[i] + SUF.get(s, ' Comparable entre países.')
    if m := re.match(r'ipc-division-\d+-', i):
        name = re.sub(r'^IPC división \d+: | \(variación 12 meses\)$', '', t)
        return f'Cuánto subieron en un año los precios de {name[0].lower() + name[1:]}; muestra qué parte de la canasta empuja la inflación.'
    if m := re.match(r'ene-(desocupacion|informalidad|ocupacion|participacion)(?:-(hombres|mujeres))?-(nacional|regional)$', i):
        txt = ENE[m[1]].format(p=POB[m[2] or ''], o=OCU[m[2] or ''])
        return txt if m[3] == 'nacional' else txt.replace('; ', ' en cada región; ', 1)
    ene = {'ene-brecha-participacion': 'Diferencia en puntos entre la participación laboral de hombres y mujeres; mide la desigualdad de género en el trabajo.',
           'ene-fuerza-trabajo': 'Personas que trabajan o buscan trabajo; es el tamaño de la oferta laboral.',
           'ene-ocupados-informales': 'Número de personas con empleo informal; complementa la tasa mostrando cuántas son.',
           'ene-ocupados': 'Número de personas con empleo; muestra cuánto empleo se crea o se pierde.'}
    for k, v in ene.items():
        if i in (k + '-nacional', k + '-regional'):
            return v if i.endswith('nacional') else v.replace('; ', ' en cada región; ', 1)
    if m := re.match(r'vab-participacion-(\w+)-region$', i):
        return f'Qué parte de la economía de cada región aporta {SECT[m[1]]}; muestra en qué se especializa cada región.'
    if m := re.match(r'vab-(\w+)-region$', i):
        return f'Valor que produce {SECT[m[1]]} en cada región, a precios de cada año; mide el tamaño del sector.'
    if m := re.match(r'ocupados-(\w+)-region$', i):
        return f'Personas que trabajan en {SECT[m[1]]} en cada región; muestra de qué vive el empleo regional.'
    if m := re.match(r'productividad-(\w+)-region$', i):
        return f'Producción por trabajador en {SECT[m[1]]} en cada región; compara la eficiencia del sector entre regiones.'
    return None


rows, missing = [], []
for d in sorted(CAT['datasets'], key=lambda d: d['id']):
    e = explain(d)
    (rows.append(f"{d['id']}\t{e}") if e else missing.append(d['id']))
OUT.write_text('\n'.join(rows) + '\n')
print(f'{len(rows)} explicaciones → {OUT.relative_to(ROOT)}')
if missing: print('SIN EXPLICACIÓN:', ', '.join(missing))
